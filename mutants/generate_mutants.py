"""Generate mutants for the 60 selected MBPP problems and report what was produced.

Run from the repository root (after data/prepare_mbpp.py):
    python mutants/generate_mutants.py

Output: data/raw/mutants.json (gitignored; it is regenerated from code at any time)
"""
import json
import sys
from collections import Counter
from dataclasses import asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from mutants.operators import generate_mutants  # noqa: E402

RAW_FILE = ROOT / "data" / "raw" / "sanitized-mbpp.json"
SELECTION_FILE = ROOT / "data" / "mbpp_selection.json"
OUTPUT_FILE = ROOT / "data" / "raw" / "mutants.json"


def main():
    problems = {p["task_id"]: p for p in json.loads(RAW_FILE.read_text())}
    selection = json.loads(SELECTION_FILE.read_text())

    output, per_operator = [], Counter()
    for split in ("dev", "test"):
        for task_id in selection[split]:
            mutants = generate_mutants(problems[task_id]["code"])
            per_operator.update(m.operator for m in mutants)
            output.append({"task_id": task_id, "split": split,
                           "mutants": [asdict(m) for m in mutants]})

    OUTPUT_FILE.write_text(json.dumps(output, indent=2) + "\n")
    counts = [len(p["mutants"]) for p in output]
    print(f"Problems: {len(output)}  mutants: {sum(counts)}  "
          f"per problem: min {min(counts)}, max {max(counts)}")
    print(f"Per operator: {dict(per_operator)}  -> {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
