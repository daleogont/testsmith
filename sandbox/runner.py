import base64
import json
import os
import subprocess
import sys
import xml.etree.ElementTree as ET

WORK = "/work"
REPORT = os.path.join(WORK, "report.xml")
MAX_MESSAGE = 2000


def write(name, env_var):
    code = base64.b64decode(os.environ.get(env_var, "")).decode("utf-8")
    with open(os.path.join(WORK, name), "w", encoding="utf-8") as f:
        f.write(code)


def parse_report():
    if not os.path.exists(REPORT):
        return []
    tests = []
    for case in ET.parse(REPORT).getroot().iter("testcase"):
        problem = case.find("failure")
        if problem is None:
            problem = case.find("error")
        skipped = case.find("skipped") is not None
        message = ""
        if problem is not None:
            message = (problem.get("message") or problem.text or "")[:MAX_MESSAGE]
        tests.append({
            "name": case.get("name"),
            "passed": problem is None and not skipped,
            "skipped": skipped,
            "error": message,
        })
    return tests


def main():
    write("solution.py", "SOLUTION_B64")
    write("test_solution.py", "TESTS_B64")
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "test_solution.py", "-q",
         "-p", "no:cacheprovider", f"--junitxml={REPORT}"],
        cwd=WORK, capture_output=True, text=True,
    )
    result = {
        "exit_code": proc.returncode,
        "tests": parse_report(),
        "pytest_output": proc.stdout[-MAX_MESSAGE:],
    }
    print("TESTSMITH_RESULT " + json.dumps(result), flush=True)


if __name__ == "__main__":
    main()
