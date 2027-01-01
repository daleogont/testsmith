# Test generator

Takes a function description and signature, asks an LLM for tests, and writes one runnable
pytest file. Covers Phase 1 of the generator work: LLM, caching, prompt and parsing.

## Setup

Run everything from the repo root.

1. `pip install -r generator/requirements.txt`
2. Copy `.env.example` to `.env` and set `LLM_API_KEY` to a Claude API key.
   `LLM_MODEL` is optional, the default is `claude-opus-5-6`.
   Without a key in `.env`, a sign-in also works: `ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart`
   To use a free model on your own computer instead, install [Ollama](https://ollama.com), run
   `ollama pull qwen2.5-coder:3b` and set `LLM_MODEL=ollama/qwen2.5-coder:3b`. No key needed.
3. `python data/prepare_mbpp.py` downloads the MBPP problems.

## Use

```bash
# show the prompt without calling the API (9 is a dev-set problem)
python -m generator --task-id 9 --dry-run

# generate tests into generator/output/mbpp_9/
python -m generator --task-id 9

# tests for the generator itself, no API key needed
python -m pytest generator/tests
```

Use only dev-set ids from `data/mbpp_selection.json` while working on the prompt. The test set
is for the final evaluation.

From code:

```python
from generator.llm import ClaudeClient
from generator.pipeline import generate_tests
from generator.problem import problem_from_code

problem = problem_from_code("demo", "Limit x to the range low to high.", source_code)
result = generate_tests(problem, ClaudeClient())
result.test_file   # text of the pytest file
result.tests       # accepted tests: name, category, explanation, code
result.rejected    # rejected tests, each with a reason
```

## How it works

| File | Job |
|---|---|
| `problem.py` | Reads the function with `ast` and takes its name and signature |
| `prompts.py` | System prompt, user prompt and the JSON schema for the answer |
| `llm.py` | Calls Claude or a local Ollama model, caches answers, enforces a token budget |
| `parsing.py` | Checks each test and builds the pytest file |
| `pipeline.py` | Connects the steps: one prompt, one answer, one file |

## Decisions to know for the presentation

- **Structured output.** The API is given a JSON schema, so each test arrives with its category,
  explanation and code as separate fields. We do not search free text for code blocks.
- **One bad test does not cost us the rest.** Each test is parsed alone. A test with a syntax
  error is rejected with a reason and the others are kept.
- **What the prompt contains.** Only the description and the signature. The reference solution is
  off by default (`include_code`) until the professor answers. `Problem` has no field for MBPP
  assertions, mutants or hold-out bugs.
- **Reproducibility.** Current Claude models reject `temperature` and have no seed. We store the
  full request and answer in `.cache/`, keyed by a SHA-256 of the request. Any change to the
  prompt, model or settings gives a new key. `--sample 1` asks for a second, independent answer.
  Local models do accept both, so for Ollama we send a temperature of 0.2 and use the sample
  number as the seed. Both are stored with the request.
- **No fallback model.** The API can hand a refused request to another model. We leave that off,
  because every answer in the evaluation must come from the model we report.
- **Generated code is never executed here.** That is the sandbox's job.

## What the sandbox needs to provide

The generated file starts with `from solution import <function>`. The sandbox should save the
reference or mutant as `solution.py` next to the test file, then run pytest.
