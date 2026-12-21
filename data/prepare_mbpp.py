"""Download MBPP (sanitized), filter usable problems and pick a fixed 60-problem split.

Run from the repository root:
    python data/prepare_mbpp.py

Outputs
    data/raw/sanitized-mbpp.json   full MBPP file (gitignored, never committed)
    data/mbpp_selection.json       chosen task ids + split + seed (committed)
"""
import ast
import json
import random
import subprocess
import sys
import tempfile
import urllib.request
import warnings
from pathlib import Path

MBPP_URL = ("https://raw.githubusercontent.com/google-research/google-research/"
            "master/mbpp/sanitized-mbpp.json")
SEED = 42
N_DEV = 30
N_TEST = 30
TIMEOUT_S = 60  # generous on purpose: a slow laptop must not change which problems are usable

DATA_DIR = Path(__file__).resolve().parent
RAW_FILE = DATA_DIR / "raw" / "sanitized-mbpp.json"
SELECTION_FILE = DATA_DIR / "mbpp_selection.json"


def download():
    """Download the dataset once; later runs reuse the local copy."""
    if RAW_FILE.exists():
        return
    RAW_FILE.parent.mkdir(parents=True, exist_ok=True)
    print(f"Downloading {MBPP_URL}")
    urllib.request.urlretrieve(MBPP_URL, RAW_FILE)


def parse(code):
    """Parse code into an AST, hiding warnings about old string escapes in MBPP."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", SyntaxWarning)
        return ast.parse(code)


def has_single_function(code):
    """True if the reference solution defines exactly one top-level function.

    One function per problem keeps test generation and mutation simple.
    """
    try:
        tree = parse(code)
    except SyntaxError:
        return False
    funcs = [n for n in tree.body if isinstance(n, ast.FunctionDef)]
    return len(funcs) == 1


def has_mutation_points(code):
    """True if the code has at least one place our mutation operators can change:
    a comparison, an arithmetic operation or a number."""
    for node in ast.walk(parse(code)):
        if isinstance(node, (ast.Compare, ast.BinOp, ast.AugAssign)):
            return True
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return True
    return False


def reference_passes(problem):
    """Run the reference code with its MBPP asserts in a separate process.

    MBPP is trusted data, so a plain subprocess with a timeout is enough here.
    Generated tests later run only in the Docker sandbox."""
    script = "\n".join(problem["test_imports"] + [problem["code"], ""] + problem["test_list"])
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False) as f:
        f.write(script)
        path = f.name
    try:
        result = subprocess.run([sys.executable, path], capture_output=True, timeout=TIMEOUT_S)
        return result.returncode == 0
    except subprocess.TimeoutExpired:
        return False
    finally:
        Path(path).unlink(missing_ok=True)


def main():
    download()
    problems = json.loads(RAW_FILE.read_text())

    excluded = {"not_single_function": [], "no_mutation_points": [], "reference_fails_tests": []}
    usable = []
    for p in problems:
        if not has_single_function(p["code"]):
            excluded["not_single_function"].append(p["task_id"])
        elif not has_mutation_points(p["code"]):
            excluded["no_mutation_points"].append(p["task_id"])
        elif not reference_passes(p):
            excluded["reference_fails_tests"].append(p["task_id"])
        else:
            usable.append(p["task_id"])

    # Sort first so the result does not depend on file order, then shuffle with the fixed seed.
    usable.sort()
    rng = random.Random(SEED)
    chosen = rng.sample(usable, N_DEV + N_TEST)
    dev, test = sorted(chosen[:N_DEV]), sorted(chosen[N_DEV:])

    selection = {
        "source": MBPP_URL,
        "license": "CC BY 4.0",
        "seed": SEED,
        "total_problems": len(problems),
        "usable_problems": len(usable),
        "excluded": {k: sorted(v) for k, v in excluded.items()},
        "dev": dev,
        "test": test,
    }
    SELECTION_FILE.write_text(json.dumps(selection, indent=2) + "\n")

    print(f"Total: {len(problems)}  usable: {len(usable)}  "
          f"excluded: { {k: len(v) for k, v in excluded.items()} }")
    print(f"Dev: {len(dev)}  Test: {len(test)}  -> {SELECTION_FILE}")


if __name__ == "__main__":
    main()
