"""Command line: python -m generator --task-id <MBPP task id>"""
import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

import anthropic
from dotenv import load_dotenv

from .llm import BudgetExceeded, LLMError, make_client
from .parsing import AnswerFormatError
from .pipeline import generate_tests
from .problem import load_mbpp_problem
from .prompts import SYSTEM_PROMPT, build_user_prompt


def main() -> int:
    parser = argparse.ArgumentParser(prog="python -m generator", description=__doc__)
    parser.add_argument("--mbpp", type=Path, default=Path("data/raw/sanitized-mbpp.json"))
    parser.add_argument("--task-id", type=int, required=True)
    parser.add_argument("--out", type=Path, default=Path("generator/output"))
    parser.add_argument("--model", help="overrides LLM_MODEL, e.g. ollama/qwen2.5-coder:3b")
    parser.add_argument("--sample", type=int, default=0, help="change to get a fresh answer")
    parser.add_argument("--dry-run", action="store_true", help="print the prompt, call nothing")
    args = parser.parse_args()

    load_dotenv()
    if not args.mbpp.exists():
        print(f"{args.mbpp} not found, run: python data/prepare_mbpp.py", file=sys.stderr)
        return 1
    problem = load_mbpp_problem(args.mbpp, args.task_id)
    if args.dry_run:
        print(SYSTEM_PROMPT, build_user_prompt(problem), sep="\n---\n")
        return 0

    try:
        result = generate_tests(problem, make_client(args.model), sample=args.sample)
    except (anthropic.AnthropicError, LLMError, BudgetExceeded, AnswerFormatError) as error:
        print(f"Generation failed: {error}", file=sys.stderr)
        return 1

    folder = args.out / problem.problem_id
    folder.mkdir(parents=True, exist_ok=True)
    test_path = folder / f"test_{problem.function_name}.py"
    test_path.write_text(result.test_file, encoding="utf-8")
    (folder / "result.json").write_text(
        json.dumps(asdict(result), indent=2, ensure_ascii=False), encoding="utf-8"
    )
    source = "cached answer" if result.answer.cached else "new answer"
    print(f"{len(result.tests)} tests, {len(result.rejected)} rejected ({source}): {test_path}")
    for test in result.rejected:
        print(f"  rejected: {test.reason}")
    return 0 if result.tests else 1


if __name__ == "__main__":
    sys.exit(main())
