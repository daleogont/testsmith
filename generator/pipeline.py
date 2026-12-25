"""Single-shot generation: one prompt, one answer, one test file."""
from dataclasses import dataclass

from .llm import ClaudeClient, LLMAnswer
from .parsing import GeneratedTest, RejectedTest, parse_answer, render_test_file
from .problem import Problem
from .prompts import ANSWER_SCHEMA, PROMPT_VERSION, SYSTEM_PROMPT, build_user_prompt


@dataclass(frozen=True)
class GenerationResult:
    problem_id: str
    prompt_version: str
    answer: LLMAnswer
    tests: list[GeneratedTest]
    rejected: list[RejectedTest]
    test_file: str


def generate_tests(
    problem: Problem, llm: ClaudeClient, include_code: bool = False, sample: int = 0
) -> GenerationResult:
    answer = llm.ask(
        SYSTEM_PROMPT, build_user_prompt(problem, include_code), ANSWER_SCHEMA, sample
    )
    tests, rejected = parse_answer(answer.text, problem.function_name)
    test_file = render_test_file(tests, problem.function_name)
    return GenerationResult(problem.problem_id, PROMPT_VERSION, answer, tests, rejected, test_file)
