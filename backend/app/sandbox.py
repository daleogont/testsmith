import base64
import json
import time
from dataclasses import dataclass, field

import docker
from docker.errors import DockerException
from requests.exceptions import ConnectionError as RequestsConnectionError
from requests.exceptions import ReadTimeout

IMAGE = "testsmith-sandbox"
RESULT_PREFIX = "TESTSMITH_RESULT "
MAX_LOG_CHARS = 10_000

LIMITS = {
    "network_mode": "none",
    "read_only": True,
    "tmpfs": {"/work": "size=16m,uid=10001"},
    "mem_limit": "256m",
    "memswap_limit": "256m",
    "nano_cpus": 1_000_000_000,
    "pids_limit": 64,
    "cap_drop": ["ALL"],
    "security_opt": ["no-new-privileges"],
}


@dataclass
class SandboxResult:
    status: str  # ok | timeout | oom | crashed
    tests: list = field(default_factory=list)
    exit_code: int | None = None
    logs: str = ""
    runtime_ms: int = 0

    @property
    def all_passed(self) -> bool:
        return self.status == "ok" and bool(self.tests) and all(t["passed"] for t in self.tests)


def _b64(text: str) -> str:
    return base64.b64encode(text.encode("utf-8")).decode("ascii")


def _parse(logs: str) -> dict | None:
    for line in reversed(logs.splitlines()):
        if line.startswith(RESULT_PREFIX):
            try:
                return json.loads(line[len(RESULT_PREFIX):])
            except json.JSONDecodeError:
                return None
    return None


def run_tests(function_code: str, test_code: str, timeout_s: int = 10) -> SandboxResult:
    """Run `test_code` against `function_code` (saved as solution.py) in the sandbox."""
    client = docker.from_env()
    container = None
    start = time.monotonic()
    try:
        container = client.containers.run(
            IMAGE,
            detach=True,
            environment={"SOLUTION_B64": _b64(function_code), "TESTS_B64": _b64(test_code)},
            **LIMITS,
        )
        try:
            exit_code = container.wait(timeout=timeout_s)["StatusCode"]
        except (ReadTimeout, RequestsConnectionError):
            container.kill()
            return SandboxResult("timeout", logs=_logs(container), runtime_ms=_ms(start))

        container.reload()
        logs = _logs(container)
        if container.attrs["State"].get("OOMKilled"):
            return SandboxResult("oom", exit_code=exit_code, logs=logs, runtime_ms=_ms(start))

        parsed = _parse(logs)
        if parsed is None:
            return SandboxResult("crashed", exit_code=exit_code, logs=logs, runtime_ms=_ms(start))
        return SandboxResult("ok", parsed["tests"], parsed["exit_code"], logs, _ms(start))
    finally:
        if container is not None:
            try:
                container.remove(force=True)
            except DockerException:
                pass


def _logs(container) -> str:
    try:
        return container.logs().decode("utf-8", errors="replace")[-MAX_LOG_CHARS:]
    except DockerException:
        return ""


def _ms(start: float) -> int:
    return int((time.monotonic() - start) * 1000)
