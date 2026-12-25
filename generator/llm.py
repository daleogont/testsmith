"""Calls the LLM. Every answer is cached on disk, so repeating a run costs nothing."""
import hashlib
import json
import os
import tempfile
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

import anthropic

DEFAULT_MODEL = "claude-opus-5-6"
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


class ClaudeClient:
    def __init__(
        self,
        model: str | None = None,
        effort: str = "medium",
        max_tokens: int = 16000,
        token_budget: int = 200_000,
        cache_dir: Path = DEFAULT_CACHE_DIR,
        client: anthropic.Anthropic | None = None,
    ):
        self.model = model or os.environ.get("LLM_MODEL") or DEFAULT_MODEL
        self.effort = effort
        self.max_tokens = max_tokens
        self.token_budget = token_budget
        self.tokens_used = 0  # new tokens only, cached answers are free
        self.cache_dir = Path(cache_dir)
        self._client = client

    def ask(self, system: str, user: str, schema: dict, sample: int = 0) -> LLMAnswer:
        """Return the model's answer. Use a different `sample` to get a fresh one."""
        # There is no temperature or seed here: current Claude models reject them.
        # Reproducibility comes from the cache instead.
        request = {
            "model": self.model,
            "max_tokens": self.max_tokens,
            "system": system,
            "messages": [{"role": "user", "content": user}],
            "output_config": {
                "effort": self.effort,
                "format": {"type": "json_schema", "schema": schema},
            },
        }
        path = self._cache_path(request, sample)
        if path.exists():
            saved = json.loads(path.read_text(encoding="utf-8"))
            return LLMAnswer(**{**saved["answer"], "cached": True})

        if self.tokens_used >= self.token_budget:
            raise BudgetExceeded(f"used {self.tokens_used} of {self.token_budget} tokens")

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

        answer = LLMAnswer(
            text=texts[-1],
            model=response.model,
            input_tokens=usage.input_tokens,
            output_tokens=usage.output_tokens,
            created_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        )
        self._save(path, {"request": request, "sample": sample, "answer": asdict(answer)})
        return answer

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
