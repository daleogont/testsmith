"""Tests for the generator. No network and no API key needed: the API client is faked."""
import json
import subprocess
import sys
from types import SimpleNamespace

import pytest

from generator.llm import BudgetExceeded, ClaudeClient, LLMError
from generator.parsing import AnswerFormatError, parse_answer, render_test_file
from generator.pipeline import generate_tests
from generator.problem import load_mbpp_problem, problem_from_code
from generator.prompts import build_user_prompt

CODE = "def clamp(x, low, high):\n    return max(low, min(x, high))\n"
PROBLEM = problem_from_code("demo", "Limit x to the range from low to high.", CODE)


def item(code, category="normal", explanation="Checks something."):
    return {"category": category, "explanation": explanation, "code": code}


def answer(*items):
    return json.dumps({"tests": list(items)})


GOOD_ANSWER = answer(
    item("def test_inside():\n    assert clamp(5, 0, 10) == 5"),
    item("def test_edges():\n    assert clamp(10, 0, 10) == 10\n    assert clamp(11, 0, 10) == 10", "boundary"),
    item("def test_none():\n    with pytest.raises(TypeError):\n        clamp(None, 0, 10)", "invalid_input"),
)


class FakeAnthropic:
    def __init__(self, text=GOOD_ANSWER, stop_reason="end_turn"):
        self.text, self.stop_reason, self.requests = text, stop_reason, []
        self.messages = SimpleNamespace(create=self.create)

    def create(self, **request):
        self.requests.append(request)
        return SimpleNamespace(
            stop_reason=self.stop_reason,
            model=request["model"],
            usage=SimpleNamespace(input_tokens=100, output_tokens=200),
            content=[SimpleNamespace(type="thinking"), SimpleNamespace(type="text", text=self.text)],
        )


# --- problem and prompt ---

def test_signature_keeps_defaults_and_annotations():
    problem = problem_from_code("p", "d", "def f(a: int, *b, c=1) -> int:\n    return a\n")
    assert problem.signature == "def f(a: int, *b, c=1) -> int:"


def test_code_with_two_functions_is_refused():
    with pytest.raises(ValueError, match="found 2"):
        problem_from_code("p", "d", "def f(): pass\ndef g(): pass\n")


def test_prompt_never_contains_mbpp_assertions_or_reference_code(tmp_path):
    row = {"task_id": 7, "prompt": "Limit x.", "code": CODE, "test_list": ["assert clamp(99, 0, 42) == 42"]}
    path = tmp_path / "mbpp.json"
    path.write_text(json.dumps([row]))
    prompt = build_user_prompt(load_mbpp_problem(path, 7))
    assert "Limit x." in prompt and "def clamp(x, low, high):" in prompt
    assert "assert" not in prompt and "42" not in prompt
    assert "max(low" not in prompt


def test_code_is_included_only_on_request():
    assert "max(low" in build_user_prompt(PROBLEM, include_code=True)


# --- LLM client ---

def test_second_identical_call_comes_from_the_cache(tmp_path):
    fake = FakeAnthropic()
    first = ClaudeClient(cache_dir=tmp_path, client=fake).ask("s", "u", {})
    second = ClaudeClient(cache_dir=tmp_path, client=fake).ask("s", "u", {})
    assert len(fake.requests) == 1
    assert (first.cached, second.cached) == (False, True)
    assert first.text == second.text


def test_changed_prompt_model_or_sample_misses_the_cache(tmp_path):
    fake = FakeAnthropic()
    client = ClaudeClient(cache_dir=tmp_path, client=fake)
    client.ask("s", "u", {})
    client.ask("s", "other", {})
    client.ask("s", "u", {}, sample=1)
    ClaudeClient(model="other-model", cache_dir=tmp_path, client=fake).ask("s", "u", {})
    assert len(fake.requests) == 4


@pytest.mark.parametrize("reason", ["max_tokens", "refusal", "schema_enforcement_failed"])
def test_unusable_answer_raises_and_is_not_cached(tmp_path, reason):
    client = ClaudeClient(cache_dir=tmp_path, client=FakeAnthropic(stop_reason=reason))
    with pytest.raises(LLMError, match=reason):
        client.ask("s", "u", {})
    assert list(tmp_path.iterdir()) == []


def test_budget_stops_new_calls_but_not_cached_ones(tmp_path):
    client = ClaudeClient(cache_dir=tmp_path, client=FakeAnthropic(), token_budget=300)
    client.ask("s", "u", {})
    with pytest.raises(BudgetExceeded):
        client.ask("s", "other", {})
    assert client.ask("s", "u", {}).cached


# --- parsing ---

def test_bad_tests_are_rejected_with_a_reason_and_good_ones_kept():
    tests, rejected = parse_answer(
        answer(
            item("def test_ok():\n    assert clamp(1, 0, 2) == 1"),
            item("def test_broken(:\n    pass"),
            item("def helper():\n    pass"),
            item("x = 1\ndef test_two_things():\n    pass"),
            item("def test_x():\n    pass", category="weird"),
            {"category": "normal", "explanation": "no code"},
        ),
        "clamp",
    )
    assert [t.name for t in tests] == ["test_ok"]
    reasons = [r.reason for r in rejected]
    assert len(reasons) == 5
    assert reasons[0].startswith("syntax error")
    assert "must start with test_" in reasons[1]
    assert "exactly one" in reasons[2]
    assert "unknown category" in reasons[3]
    assert reasons[4] == "no code"


def test_duplicate_names_are_made_unique():
    same = item("def test_a():\n    assert clamp(1, 0, 2) == 1")
    tests, _ = parse_answer(answer(same, same, same), "clamp")
    assert [t.name for t in tests] == ["test_a", "test_a_2", "test_a_3"]


def test_imports_move_to_the_header_and_wrong_module_is_dropped():
    code = "import math\nfrom my_module import clamp\ndef test_a():\n    assert clamp(math.pi, 0, 1) == 1"
    tests, _ = parse_answer(answer(item(code)), "clamp")
    text = render_test_file(tests, "clamp")
    assert text.startswith("import pytest\nimport math\n\nfrom solution import clamp\n")
    assert "my_module" not in text


def test_multiline_explanation_stays_a_comment():
    tests, _ = parse_answer(answer(item("def test_a():\n    pass", explanation="one\nimport os")), "clamp")
    assert "# [normal] one import os\n" in render_test_file(tests, "clamp")


def test_fenced_json_is_accepted():
    tests, _ = parse_answer(f"```json\n{GOOD_ANSWER}\n```", "clamp")
    assert len(tests) == 3


@pytest.mark.parametrize("text", ["sorry", "[]", '{"tests": 3}'])
def test_unusable_answer_format_raises(text):
    with pytest.raises(AnswerFormatError):
        parse_answer(text, "clamp")


# --- end to end ---

def run_pytest(folder, code, test_file):
    # Safe outside the sandbox because this file, not an LLM, wrote the code.
    folder.mkdir()
    (folder / "solution.py").write_text(code)
    (folder / "test_clamp.py").write_text(test_file)
    return subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "test_clamp.py"],
        cwd=folder, capture_output=True, text=True, timeout=60,
    )


def test_generated_file_passes_on_correct_code_and_fails_on_a_bug(tmp_path):
    llm = ClaudeClient(cache_dir=tmp_path / "cache", client=FakeAnthropic())
    result = generate_tests(PROBLEM, llm)
    assert len(result.tests) == 3 and result.rejected == []
    good = run_pytest(tmp_path / "good", CODE, result.test_file)
    assert good.returncode == 0, good.stdout
    bad = run_pytest(tmp_path / "bad", CODE.replace("min(x, high)", "x"), result.test_file)
    assert bad.returncode == 1 and "1 failed, 2 passed" in bad.stdout
