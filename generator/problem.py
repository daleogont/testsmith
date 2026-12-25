"""The function we want tests for, and where it comes from."""
import ast
import json
import warnings
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Problem:
    """Everything the prompt builder is allowed to see.

    There are no fields for MBPP's own assertions, mutants or hold-out bugs,
    so they cannot end up in a prompt by accident.
    """

    problem_id: str
    description: str
    function_name: str
    signature: str
    code: str


def problem_from_code(problem_id: str, description: str, code: str) -> Problem:
    """Build a Problem from source code that has exactly one top-level function."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", SyntaxWarning)  # old string escapes in MBPP
        tree = ast.parse(code)
    functions = [n for n in tree.body if isinstance(n, ast.FunctionDef)]
    if len(functions) != 1:
        raise ValueError(f"{problem_id}: expected 1 top-level function, found {len(functions)}")
    function = functions[0]
    returns = f" -> {ast.unparse(function.returns)}" if function.returns else ""
    signature = f"def {function.name}({ast.unparse(function.args)}){returns}:"
    return Problem(problem_id, description.strip(), function.name, signature, code)


def load_mbpp_problem(path: Path, task_id: int) -> Problem:
    """Read one problem from sanitized-mbpp.json (its test_list is ignored on purpose)."""
    for row in json.loads(path.read_text(encoding="utf-8")):
        if row["task_id"] == task_id:
            return problem_from_code(f"mbpp_{task_id}", row["prompt"], row["code"])
    raise ValueError(f"task_id {task_id} is not in {path}")
