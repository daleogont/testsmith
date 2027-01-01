"""Prompt text and the JSON shape we ask the LLM to answer in."""
from .problem import Problem

# Change this whenever the wording below changes, so results can be traced to a prompt.
PROMPT_VERSION = "v1"

CATEGORIES = ("normal", "boundary", "invalid_input")

ANSWER_SCHEMA = {
    "type": "object",
    "properties": {
        "tests": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "category": {"type": "string", "enum": list(CATEGORIES)},
                    "explanation": {"type": "string"},
                    "code": {"type": "string"},
                },
                "required": ["category", "explanation", "code"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["tests"],
    "additionalProperties": False,
}

SYSTEM_PROMPT = """\
You write pytest unit tests for one Python function. A good test suite passes on every
correct implementation of the description and fails on implementations with small bugs,
such as an off-by-one error, a flipped comparison, a wrong operator or a wrong constant.

Write 8 to 12 tests across three categories:
- normal: typical inputs, chosen so that a small bug would change the result.
- boundary: edges of the valid input range, such as empty, zero, one, negative, equal
  values, duplicates, first and last element.
- invalid_input: inputs outside the contract, such as a wrong type. Use pytest.raises only
  for errors that any reasonable implementation would raise. Write fewer of these, or none,
  if the description does not make the behaviour clear.

Rules for correctness:
- Work out each expected value from the description and write it as a literal. Do not
  re-implement the function in the test.
- Test only what the description settles. If it leaves something open, such as the order
  of results or list versus tuple, write the assertion so that every valid choice passes.
- Compare floats with pytest.approx.

Rules for the code:
- Each test is one top-level function named test_<behaviour>, and checks one behaviour.
- @pytest.mark.parametrize is allowed.
- pytest and the function under test are already imported. Import any other standard
  library module inside the test function.
- No randomness, clock, files, network, or printing.

Answer with JSON only: {"tests": [{"category": "normal" | "boundary" | "invalid_input",
"explanation": "...", "code": "..."}]}. The explanation is one or two plain sentences on
what the test checks and which kind of bug it would catch.
"""


def build_user_prompt(problem: Problem, include_code: bool = False) -> str:
    """Describe the function to the LLM.

    include_code is off by default. For MBPP problems the code is the reference solution,
    and the team is still asking the professor whether that may appear in a prompt.
    """
    parts = [
        f"Description:\n{problem.description}",
        f"Signature:\n{problem.signature}",
    ]
    if include_code:
        parts.append(
            "Current implementation (it may contain bugs, so trust the description over it):\n"
            f"{problem.code.strip()}"
        )
    return "\n\n".join(parts)
