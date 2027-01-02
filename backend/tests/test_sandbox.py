import importlib.util
import time
from pathlib import Path

import pytest

docker = pytest.importorskip("docker")

from app.sandbox import IMAGE, run_tests  # noqa: E402

HOSTILE_DIR = Path(__file__).resolve().parents[2] / "sandbox" / "hostile"
TIMEOUT_S = 10
SLACK_S = 15  # container start-up and clean-up


@pytest.fixture(scope="module", autouse=True)
def require_docker():
    try:
        client = docker.from_env()
        client.ping()
        client.images.get(IMAGE)
    except Exception as error:  # noqa: BLE001
        pytest.skip(f"sandbox not available: {error}")


def hostile(name):
    spec = importlib.util.spec_from_file_location(name, HOSTILE_DIR / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.SOLUTION, module.TESTS


def timed(solution, tests):
    start = time.monotonic()
    result = run_tests(solution, tests, timeout_s=TIMEOUT_S)
    assert time.monotonic() - start < TIMEOUT_S + SLACK_S, "sandbox did not stop in time"
    return result


SOLUTION = '''
def first_repeated_char(s):
    seen = set()
    for c in s:
        if c in seen:
            return c
        seen.add(c)
    return None
'''


def test_correct_tests_pass():
    tests = '''
from solution import first_repeated_char

def test_repeat():
    assert first_repeated_char("abcabc") == "a"

def test_no_repeat():
    assert first_repeated_char("abc") is None
'''
    result = timed(SOLUTION, tests)
    assert result.status == "ok"
    assert len(result.tests) == 2
    assert result.all_passed


def test_wrong_assertion_is_reported_as_failed():
    tests = '''
from solution import first_repeated_char

def test_wrong():
    assert first_repeated_char("abcabc") == "b"
'''
    result = timed(SOLUTION, tests)
    assert result.status == "ok"
    assert result.tests[0]["passed"] is False
    assert "AssertionError" in result.tests[0]["error"] or "assert" in result.tests[0]["error"]


def test_syntax_error_in_tests_is_reported():
    result = timed(SOLUTION, "def test_broken(:\n    pass\n")
    assert result.status in ("ok", "crashed")
    assert not result.all_passed


def test_infinite_loop_times_out():
    assert timed(*hostile("infinite_loop")).status == "timeout"


def test_memory_bomb_is_killed():
    result = timed(*hostile("memory_bomb"))
    assert result.status in ("oom", "crashed") or (
        result.status == "ok" and not result.all_passed  # MemoryError caught by pytest
    )
    assert not result.all_passed


def test_network_is_blocked():
    result = timed(*hostile("network_call"))
    assert result.status == "ok"
    assert result.tests[0]["passed"] is False


def test_system_files_cannot_be_changed():
    result = timed(*hostile("file_delete"))
    assert result.status == "ok"
    assert result.tests[0]["passed"] is False
    assert any(word in result.tests[0]["error"] for word in ("Permission", "Read-only", "denied"))


def test_fork_bomb_is_contained():
    result = timed(*hostile("fork_bomb"))
    assert not result.all_passed


def test_no_containers_left_behind():
    client = docker.from_env()
    leftovers = client.containers.list(all=True, filters={"ancestor": IMAGE})
    assert leftovers == []
