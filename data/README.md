# Dataset: MBPP subset

## Source and licence

- **MBPP (Mostly Basic Python Problems)**, Google Research, **sanitized** version:
  https://github.com/google-research/google-research/tree/master/mbpp
- **Licence:** CC BY 4.0 (use and modification allowed with attribution).
- The dataset is **not stored in this repository**. `prepare_mbpp.py` downloads it to
  `data/raw/`, which is gitignored. Only the list of selected task IDs is committed.

We use the sanitized version (427 problems) because its descriptions and tests were
checked by hand by the MBPP authors. Each problem has `task_id`, `prompt`
(description), `code` (reference solution), `test_imports` and `test_list`
(3 assert statements).

## Filtering

A problem is usable only if:

| Rule | Why | Excluded |
|---|---|---|
| Exactly one top-level function | TestSmith tests one function at a time | 12 |
| Has at least one mutation point (comparison, arithmetic operator or number) | Every problem must produce mutants | 100 |
| Reference solution passes its own MBPP tests (60 s timeout) | The reference must be correct | 0 |

Result: **315 of 427** problems are usable. The timeout is deliberately long so a
slow machine does not change which problems are usable, and so does not change the
random selection (task 123 takes about 3 s).

## Selection

- 60 problems drawn with `random.Random(42)` from the sorted usable IDs
- **dev (30):** prompt design and the refinement loop
- **test (30):** final evaluation only; their mutants and hold-out bugs never reach a prompt
- Stored in `data/mbpp_selection.json` (seed, counts, exclusions, both ID lists)

## Reproduce

```bash
python data/prepare_mbpp.py
```

Expected output: `Total: 427  usable: 315 ... Dev: 30  Test: 30`. Running it again
on any machine gives the same `mbpp_selection.json`.
