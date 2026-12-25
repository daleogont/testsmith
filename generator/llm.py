"""Calls the LLM. Every answer is cached on disk, so repeating a run costs nothing."""
import hashlib
import json
import os
import tempfile
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

import anthropic

DEFAULT_MODEL = "claude-opus-5-6"
OLLAMA_PREFIX = "ollama/"  # e.g. ollama/qwen2.5-coder:3b
DEFAULT_CACHE_DIR = Path(__file__).parent / ".cache"


class LLMError(RuntimeError):
    """The model gave no usable answer (refused, cut off, or broke the schema)."""


class BudgetExceeded(RuntimeError):
    """The token budget for this run is used up."""


@dataclass(frozen=True)
class LLMAnswer:
    text: str
    model: str
    input_tokens: int
    output_tokens: int
    created_at: str
    cached: bool = False


class CachedClient:
    """Caching and token budget, shared by all models. Subclasses build and send the request."""

    def __init__(self, model: str, token_budget: int, cache_dir: Path):
        self.model = model
        self.token_budget = token_budget
        self.tokens_used = 0  # new tokens only, cached answers are free
        self.cache_dir = Path(cache_dir)

    def ask(self, system: str, user: str, schema: dict, sample: int = 0) -> LLMAnswer:
        """Return the model's answer. Use a different `sample` to get a fresh one."""
        request = self._build_request(system, user, schema, sample)
        path = self._cache_path(request, sample)
        if path.exists():
            saved = json.loads(path.read_text(encoding="utf-8"))
            return LLMAnswer(**{**saved["answer"], "cached": True})

        if self.tokens_used >= self.token_budget:
            raise BudgetExceeded(f"used {self.tokens_used} of {self.token_budget} tokens")
        answer = self._send(request)
        self._save(path, {"request": request, "sample": sample, "answer": asdict(answer)})
        return answer

    def _build_request(self, system: str, user: str, schema: dict, sample: int) -> dict:
        raise NotImplementedError

    def _send(self, request: dict) -> LLMAnswer:
        raise NotImplementedError

    def _answer(self, text: str, model: str, input_tokens: int, output_tokens: int) -> LLMAnswer:
        created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        return LLMAnswer(text, model, input_tokens, output_tokens, created_at)

    def _cache_path(self, request: dict, sample: int) -> Path:
        # The key covers the full request, so a new prompt or model never hits an old answer.
        key = json.dumps({"request": request, "sample": sample}, sort_keys=True)
        return self.cache_dir / f"{hashlib.sha256(key.encode()).hexdigest()}.json"

    def _save(self, path: Path, data: dict) -> None:
        # Write to a temp file and rename, so a crash cannot leave half a cache entry.
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(
            "w", dir=self.cache_dir, suffix=".tmp", delete=False, encoding="utf-8"
        ) as tmp:
            json.dump(data, tmp, indent=2, ensure_ascii=False)
        os.replace(tmp.name, path)


class ClaudeClient(CachedClient):
    def __init__(
        self,
        model: str | None = None,
        effort: str = "medium",
        max_tokens: int = 16000,
        token_budget: int = 200_000,
        cache_dir: Path = DEFAULT_CACHE_DIR,
        client: anthropic.Anthropic | None = None,
    ):
        super().__init__(
            model or os.environ.get("LLM_MODEL") or DEFAULT_MODEL, token_budget, cache_dir
        )
        self.effort = effort
        self.max_tokens = max_tokens
        self._client = client

    def _build_request(self, system: str, user: str, schema: dict, sample: int) -> dict:
        # There is no temperature or seed here: current Claude models reject them.
        # Reproducibility comes from the cache instead.
        return {
            "model": self.model,
            "max_tokens": self.max_tokens,
            "system": system,
            "messages": [{"role": "user", "content": user}],
            "output_config": {
                "effort": self.effort,
                "format": {"type": "json_schema", "schema": schema},
            },
        }

    def _send(self, request: dict) -> LLMAnswer:
        # Created late, so cached runs work without an API key.
        # We do not use the API's fallback models: every answer in the evaluation
        # has to come from the model we report.
        if self._client is None:
            # With no LLM_API_KEY the SDK looks for its own credentials.
            self._client = anthropic.Anthropic(api_key=os.environ.get("LLM_API_KEY") or None)
        try:
            response = self._client.messages.create(**request)
        except TypeError as error:  # what the SDK raises when it finds no API key at all
            if "authentication" in str(error):
                raise LLMError("no API key found, set LLM_API_KEY in .env") from error
            raise
        usage = response.usage
        self.tokens_used += usage.input_tokens + usage.output_tokens

        if response.stop_reason != "end_turn":
            raise LLMError(f"{self.model} stopped with: {response.stop_reason}")
        texts = [block.text for block in response.content if block.type == "text"]
        if not texts:
            raise LLMError(f"{self.model} returned no text")
        return self._answer(texts[-1], response.model, usage.input_tokens, usage.output_tokens)


class OllamaClient(CachedClient):
    """A free model that runs on this computer through Ollama. No API key needed."""

    def __init__(
        self,
        model: str,
        temperature: float = 0.2,
        max_tokens: int = 4096,
        context_tokens: int = 8192,
        timeout_seconds: int = 1800,  # a laptop without a graphics card is slow
        token_budget: int = 200_000,
        cache_dir: Path = DEFAULT_CACHE_DIR,
        url: str = "http://localhost:11434/api/chat",
    ):
        super().__init__(model.removeprefix(OLLAMA_PREFIX), token_budget, cache_dir)
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.context_tokens = context_tokens
        self.timeout_seconds = timeout_seconds
        self.url = url

    def _build_request(self, system: str, user: str, schema: dict, sample: int) -> dict:
        return {
            "model": self.model,
            "stream": False,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "format": schema,
            "options": {
                "temperature": self.temperature,
                "seed": sample,
                "num_ctx": self.context_tokens,
                "num_predict": self.max_tokens,
            },
        }

    def _send(self, request: dict) -> LLMAnswer:
        http_request = urllib.request.Request(
            self.url, json.dumps(request).encode(), {"Content-Type": "application/json"}
        )
        try:
            with urllib.request.urlopen(http_request, timeout=self.timeout_seconds) as response:
                data = json.load(response)
        except urllib.error.HTTPError as error:
            detail = error.read().decode(errors="replace").strip()
            raise LLMError(f"Ollama answered {error.code}: {detail}") from error
        except TimeoutError as error:
            raise LLMError(f"{self.model} took over {self.timeout_seconds} seconds") from error
        except urllib.error.URLError as error:
            raise LLMError(f"cannot reach Ollama, is it running? ({error.reason})") from error

        input_tokens, output_tokens = data.get("prompt_eval_count", 0), data.get("eval_count", 0)
        self.tokens_used += input_tokens + output_tokens
        if data.get("done_reason") != "stop":
            raise LLMError(f"{self.model} stopped with: {data.get('done_reason')}")
        return self._answer(data["message"]["content"], data["model"], input_tokens, output_tokens)


def make_client(model: str | None = None) -> CachedClient:
    """Pick the client from the model name: ollama/<name> is local, anything else is Claude."""
    model = model or os.environ.get("LLM_MODEL") or DEFAULT_MODEL
    return OllamaClient(model) if model.startswith(OLLAMA_PREFIX) else ClaudeClient(model)
