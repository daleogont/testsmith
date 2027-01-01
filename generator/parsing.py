"""Turns the LLM's JSON answer into one runnable pytest file.

Only the shape of each test is checked here. Nothing is executed: generated code
runs in the sandbox only.
"""
import ast
import json
import re
from dataclasses import dataclass

from .prompts import CATEGORIES


class AnswerFormatError(ValueError):
    """The whole answer is unusable, as opposed to one bad test in it."""


@dataclass(frozen=True)
class GeneratedTest:
    name: str
    category: str
    explanation: str
    code: str
    imports: tuple[str, ...] = ()


@dataclass(frozen=True)
class RejectedTest:
    reason: str
    code: str


def parse_answer(text: str, function_name: str) -> tuple[list[GeneratedTest], list[RejectedTest]]:
    """Split the answer into usable tests and rejected ones, each with a reason."""
    accepted: list[GeneratedTest] = []
    rejected: list[RejectedTest] = []
    used_names: set[str] = set()
    for item in _load_items(text):
        code = item.get("code") if isinstance(item, dict) else None
        if not isinstance(code, str):
            rejected.append(RejectedTest("no code", repr(item)))
            continue
        try:
            tests = _parse_tests(item, code, function_name, used_names)
        except SyntaxError as error:
            rejected.append(RejectedTest(f"syntax error: {error.msg} (line {error.lineno})", code))
        except ValueError as error:
            rejected.append(RejectedTest(str(error), code))
        else:
            used_names.update(test.name for test in tests)
            accepted.extend(tests)
    return accepted, rejected


def render_test_file(tests: list[GeneratedTest], function_name: str, module: str = "solution") -> str:
    """Build the .py file. The function under test is imported from `module`."""
    imports = sorted({line for test in tests for line in test.imports} - {"import pytest"})
    header = ["import pytest", *imports, "", f"from {module} import {function_name}"]
    blocks = ["\n".join(header)]
    for test in tests:
        explanation = " ".join(test.explanation.split())
        blocks.append(f"# [{test.category}] {explanation}\n{test.code}")
    return "\n\n\n".join(blocks) + "\n"


def _load_items(text: str) -> list:
    # Claude returns plain JSON. Local models often wrap it in a ```json fence.
    fenced = re.fullmatch(r"\s*```(?:json)?\s*\n(.*)\n\s*```\s*", text, re.DOTALL)
    try:
        data = json.loads(fenced.group(1) if fenced else text)
    except json.JSONDecodeError as error:
        raise AnswerFormatError(f"answer is not valid JSON: {error}") from error
    if not isinstance(data, dict) or not isinstance(data.get("tests"), list):
        raise AnswerFormatError('answer has no "tests" list')
    return data["tests"]


def _parse_tests(
    item: dict, code: str, function_name: str, used_names: set[str]
) -> list[GeneratedTest]:
    """Usually gives one test. Small local models sometimes put several in one item."""
    category = item.get("category")
    if category not in CATEGORIES:
        raise ValueError(f"unknown category: {category!r}")

    try:
        body = ast.parse(code).body
    except ValueError as error:  # e.g. null bytes, on some Python versions
        raise ValueError(f"cannot be parsed: {error}") from error
    import_nodes = [n for n in body if isinstance(n, (ast.Import, ast.ImportFrom))]
    functions = [n for n in body if n not in import_nodes]
    if not functions or not all(isinstance(n, ast.FunctionDef) for n in functions):
        raise ValueError("expected only test functions")
    taken = set(used_names)
    for function in functions:
        if not function.name.startswith("test_"):
            raise ValueError(f"function name must start with test_: {function.name}")
        # pytest silently keeps only the last of two functions with the same name.
        base, number = function.name, 2
        while function.name in taken:
            function.name = f"{base}_{number}"
            number += 1
        taken.add(function.name)

    # The file header already imports the function under test from the right module.
    imports = tuple(
        ast.unparse(node)
        for node in import_nodes
        if function_name not in [alias.name for alias in node.names]
    )
    # ast.unparse drops comments and gives every test the same formatting.
    explanation = str(item.get("explanation", ""))
    return [
        GeneratedTest(function.name, category, explanation, ast.unparse(function), imports)
        for function in functions
    ]
