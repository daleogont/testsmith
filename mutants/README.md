# Mutant generation

A **mutant** is a copy of a function with exactly one small change that imitates a
typical programming mistake. TestSmith runs generated tests against each mutant:
if at least one test fails, the mutant is **killed**. The share of killed mutants
(the mutation score) shows how good a test suite is at catching bugs.

## Files

| File | Purpose |
|---|---|
| `operators.py` | Mutation operators. `generate_mutants(code)` returns every single-change mutant of a function. |
| `generate_mutants.py` | Generates mutants for the 60 selected MBPP problems and writes `data/raw/mutants.json`. |
| `test_operators.py` | Unit tests for the operators. |

## Operators (Phase 1)

Mutants are created by editing the Python AST (abstract syntax tree), not the raw
text, so every mutant is valid Python and the change is always in the code itself
(never in a comment or a string).

| Code | Name | Changes | Example |
|---|---|---|---|
| ROR | Relational operator replacement | comparison operators | `<` → `<=` (off-by-one), `<` → `>=` (negated condition), `==` → `!=`, `in` → `not in`, `is` → `is not` |
| AOR | Arithmetic operator replacement | arithmetic and bitwise operators | `+` → `-`, `*` → `+`, `//` → `/`, `%` → `//`, `**` → `*`, `^` → `\|` |
| CRP | Constant replacement | integer constants | `10` → `11` and `10` → `9` |

Rules:

- Each mutant contains exactly one change.
- Mutants whose code is identical to the original or to another mutant are dropped.
- `True` and `False` are not treated as numbers.

Planned for Phase 2: statement deletion, negated `if` conditions, an
equivalent-mutant filter (mutants that behave exactly like the original on random
inputs are removed, because no test can kill them).

## Usage

Run from the repository root, after `python data/prepare_mbpp.py`:

```bash
python mutants/generate_mutants.py   # writes data/raw/mutants.json
python -m pytest mutants -v          # unit tests
```

`data/raw/mutants.json` is not committed: the script regenerates it identically
at any time.

## Phase 1 numbers (60 problems, 30 dev / 30 test)

- 558 mutants in total: ROR 91, AOR 133, CRP 334
- 1 to 32 mutants per problem
- The original MBPP tests (baseline B1) already kill about 79% of them. This is an
  upper bound until the equivalent-mutant filter is added in Phase 2.

## Hold-out rule

Mutants of **test** problems are never shown to the LLM, in any prompt. The
refinement loop may only use feedback from **dev** mutants.
