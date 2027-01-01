# TestSmith — Intelligent Unit-Test Engineer
### Project Proposal

| | |
|---|---|
| **Course** | Deep Learning & Generative AI — PW26-DSC02 DL_GenAI_90 (Winter 2026/27) |
| **Team** | Daniil Hontar (team lead), Elif Sila Okutucu, Nisarga |
| **Date** | 17 December 2026 |
| **Planned submission** | 10 January 2027 |

---

## 1. Problem statement

Writing good unit tests takes time, so developers often test only the expected cases and miss edge cases and invalid inputs. LLMs can generate tests in seconds, but a test suite is only useful if it **fails when the code is wrong**. Most LLM test generators report how many tests they produce or how much code they cover. Neither shows whether the tests find bugs.

**TestSmith** generates unit tests for Python functions with an LLM and **measures their bug-finding power**. It runs the tests in an isolated sandbox against a correct reference implementation and against deliberately faulty variants (mutants). An agentic refinement loop feeds the bugs that were not caught back to the LLM so it can write stronger tests. Users can review, edit and export the tests and re-check them when their code changes.

**Research questions**
1. How many deliberately introduced faults do LLM-generated tests detect, compared with human-written tests and a non-LLM baseline?
2. Does a refinement loop driven by surviving mutants improve fault detection over single-shot generation?
3. How small can a test suite get while keeping the same fault detection?

## 2. Intended users

| User | Need |
|---|---|
| **Python developer / QA engineer** (main user) | Get meaningful tests for a function, review and edit them, export them, and re-check them when the code changes |
| **Team lead** | See on the dashboard how strong the test suites are and how quality changes over time |

**User journeys** (detailed success criteria to be completed in Phase 1):
1. Generate, review and export tests for a pasted function
2. See which bugs the tests catch and which they miss
3. Re-check saved tests after the function changes (regression check)
4. Find a past project and its test revisions in the history
5. **Failure and recovery:** the LLM returns broken or useless tests → the user sees the classification and reason, then reruns or edits them

## 3. Functional requirements

| ID | Requirement |
|---|---|
| FR1 | Accept a function description and implementation, from MBPP or pasted by the user |
| FR2 | Generate **normal, boundary and invalid-input** tests with an LLM as runnable pytest code |
| FR3 | Generate **metamorphic tests**, each linked to the behaviour it checks |
| FR4 | Validate tests and **reject tautological tests** (e.g. `assert True`, tests that never call the function) |
| FR5 | **Classify** each test as valid, syntax-invalid, flaky, timeout or failing on the reference |
| FR6 | Run tests on the reference and all faulty variants in a sandbox; collect failures, exceptions, coverage and logs |
| FR7 | Explain each test and each detected or missed fault |
| FR8 | **Refinement loop:** surviving dev-set mutants go back to the LLM to generate targeted tests |
| FR9 | **Minimal test-suite selection:** remove redundant tests while keeping the same fault detection |
| FR10 | User actions on each test: **accept, edit, reject, rerun** |
| FR11 | **Export** accepted tests as a pytest file |
| FR12 | **CI-style regression check:** for a changed function, show the failing input with expected vs observed output |
| FR13 | **Searchable history** of projects, test revisions and code snapshots |
| FR14 | Dashboard comparing our tests with baselines |

## 4. Non-functional requirements

| ID | Requirement |
|---|---|
| NFR1 | **Security:** untrusted code runs only in a disposable Docker container with no network, read-only filesystem, non-root user, CPU/memory/process/time limits |
| NFR2 | **Security testing:** at least 10 hostile submissions and a blocked-operations test suite; all must be blocked |
| NFR3 | **Hold-out rule:** hidden mutants and hold-out bugs never reach any prompt. The refinement loop uses dev-set mutants only; the prompt builder enforces this in code |
| NFR4 | **Reproducibility:** prompts, model and version, temperature, seeds, generated tests and logs are stored for every run |
| NFR5 | **Reliability:** parsing errors, timeouts and sandbox crashes are caught, classified and reported |
| NFR6 | **Cost control:** LLM responses are cached; token budget per run |
| NFR7 | **Secrets:** API keys only in `.env`, never in git |
| NFR8 | **Portability:** the whole system starts with `docker compose up` |

## 5. Dataset and licence review

**MBPP — Mostly Basic Python Problems** (Google Research): https://github.com/google-research/google-research/tree/master/mbpp

- About 1,000 entry-level Python problems, each with a description, a reference solution and 3 test assertions.
- **Licence:** CC BY 4.0, so use and modification are allowed with attribution. The data is downloaded by script and not committed.
- **Subset:** 60 problems with a fixed seed: 30 **dev** (prompt design, refinement loop) and 30 **test** (final evaluation only).

**Faulty variants**, created by the team:
- **Automatic mutants:** AST operators, including off-by-one changes, flipped comparisons, swapped arithmetic operators, changed constants, negated conditions and removed statements.
- **Hold-out bugs:** 2 hand-written realistic bugs per test problem, used only in the final evaluation.
- **Equivalent mutants** (code changed but behaviour identical) are detected by output comparison on random inputs and excluded. Excluded cases are documented.

## 6. Architecture

```mermaid
flowchart LR
    U[User] --> FE[React frontend]
    FE <--> API[FastAPI backend]
    API <--> DB[(PostgreSQL)]
    API --> GEN[Test generator + validator]
    GEN <--> LLM[LLM API]
    API --> LOOP[Refinement agent]
    LOOP --> GEN
    API --> SB[Sandbox runner]
    SB --> C[Disposable Docker container<br/>no network, resource limits]
    SB --> EV[Evaluation and metrics]
    EV -- surviving dev mutants --> LOOP
    EV --> DB
```

| Component | Role |
|---|---|
| React frontend | Test review (accept/edit/reject/rerun), export, dashboard, history |
| FastAPI backend | REST API that orchestrates the pipeline |
| PostgreSQL | Problems, mutants, runs, tests, results, code snapshots |
| Test generator + validator | Prompts, parsing, tautology check, classification |
| Refinement agent | Surviving dev mutants → targeted prompt → new tests |
| Sandbox runner | pytest + coverage in a throwaway container |
| Evaluation | Mutation score, false alarms, coverage, minimal suite, baselines |

## 7. Methodology

1. **Data:** load the MBPP subset, generate mutants, filter out equivalent ones, write hold-out bugs.
2. **Generation:** a structured prompt asks for normal, boundary, invalid-input and metamorphic tests with explanations.
3. **Validation:** the tautology check runs, then each test runs twice on the reference and is classified. Tests that fail on the reference are **false alarms** and are excluded from scoring.
4. **Mutation testing:** a mutant is **killed** if at least one valid test fails on it.
5. **Refinement loop:** surviving **dev** mutants go back to the LLM, for at most 3 rounds.
6. **Minimal suite:** greedy selection keeps only tests that kill additional mutants.
7. **Final evaluation:** on the test set and hold-out bugs only.

## 8. Baselines

| Baseline | Description |
|---|---|
| B1 — Human tests | Original MBPP test assertions |
| B2 — Random testing | Random or type-based inputs compared with the reference output |
| B3 — Single-shot LLM | Our generator without the refinement loop |

## 9. Evaluation plan

| Metric | Definition |
|---|---|
| Fault-detection rate | Killed mutants / non-equivalent mutants |
| Hold-out detection rate | The same, on hand-written bugs only |
| False-alarm rate | Tests failing on the reference / all tests |
| Valid-test rate | Valid tests / all generated tests (by classification) |
| Coverage | Statement and branch coverage |
| Refinement gain | Score after the loop − single-shot score |
| Suite reduction | Minimal suite size / full suite size at equal detection |
| Cost and runtime | Tokens, API cost, generation and execution time per problem |
| Usability | Success on the 5 journeys in a review with 3 people outside the team |

**Analysis:** results per mutation operator, failure cases, weak and tautological test examples, excluded cases and limitations.

## 10. Technologies

Python 3.11, pytest, coverage.py, AST mutation tool, LLM API, FastAPI, PostgreSQL, React, Docker Compose, GitHub (issues, pull requests, Actions CI).

## 11. Project phases (minimal version)

Each phase ends with a working, committed state, a tagged release with a changelog, and a PROGRESS.md entry.

### Phase 1 — Foundation (17–23 Dec) → release `v0.1`
**Goal:** everything is set up and each part works on its own.

| Member | Tasks |
|---|---|
| Daniil | Repo, proposal, CI, issue backlog; Docker Compose (FastAPI, PostgreSQL, React); database schema; sandbox with resource limits; first 5 hostile samples |
| Elif | Select and load 60 MBPP problems (30 dev / 30 test); first AST mutation operators; proposal sections on dataset and evaluation; document mutant generation |
| Nisarga | Choose LLM, API access, caching; prompt for normal/boundary/invalid tests; parse into pytest; users and 5 journeys with success criteria |

**Done when:** one MBPP problem can be loaded, given LLM tests, and run safely in the sandbox.

### Phase 2 — Core pipeline (24 Dec – 2 Jan) → release `v0.2`
**Goal:** generate → validate → classify → run on mutants → score, end to end on the dev set.

| Member | Tasks |
|---|---|
| Daniil | FastAPI endpoints, every run stored; refinement loop v1 (dev mutants only); remaining 5 hostile samples and blocked-operations suite; CI-style regression check |
| Elif | All mutation operators and equivalent-mutant filter; metrics (detection, false alarms, coverage, valid-test rate, cost); baselines B1 and B2; minimal test-suite selection |
| Nisarga | Test classification (valid / syntax-invalid / timeout / flaky / failing); tautology validator; metamorphic tests with behaviour labels; test explanations; baseline B3 |

**Done when:** one command runs the pipeline on all 30 dev problems and produces scores for our system and all baselines.

### Phase 3 — Product and evaluation (3–10 Jan) → release `v1.0`
**Goal:** working application, final results, submission.

| Member | Tasks |
|---|---|
| Daniil | React dashboard and per-problem view; searchable history; paste-your-own-function page; final README |
| Elif | Hold-out bugs (2 per test problem); final test-set evaluation vs B1–B3; analysis of hard bugs, excluded cases, limitations |
| Nisarga | Accept / edit / reject / rerun; pytest export; usability review with 3 outside people and top 3 fixes; demo script and slides |

**Done when:** all 5 journeys work live, the 10 hostile samples are blocked, and final metrics are in the repo and on the dashboard.

## 12. Possible improvements (after v1.0, if time allows)

| Member | High priority | Medium / low priority |
|---|---|---|
| Daniil | Commercial vs local LLM (Ollama) comparison; smarter refinement loop (grouping mutants by type, coverage-guided prompts) | Real GitHub Action integration; projects and accounts; async job queue; UI polish; public demo |
| Elif | LLM-generated realistic bugs vs AST mutants; scale to 200+ problems | Second dataset (HumanEval); significance tests; per-operator dashboard; ILP-based suite selection |
| Nisarga | Property-based tests with Hypothesis; more metamorphic relation types | Prompt variants experiment; multi-function modules; second usability round; CLI or VS Code extension |

## 13. Risks and mitigation

| Risk | Mitigation |
|---|---|
| Generated code is harmful or loops forever | Disposable sandbox with limits; 10 hostile samples tested |
| Hold-out data leaks into prompts | Prompt builder accepts dev mutants only; test for this rule |
| Equivalent mutants distort scores | Output-comparison filter, manual sample check, documented exclusions |
| Short timeline over the holidays | Three fixed phases; core pipeline before UI polish; extras in improvements |
| LLM cost or rate limits | Caching, small dev set, token budget |
| Flaky tests | Run twice and classify as flaky |
| Docker issues on Windows | Compose setup tested on every machine in Phase 1 |

## 14. Team responsibilities

| Member | Area |
|---|---|
| **Daniil Hontar** (lead) | Architecture, sandbox and security suite, backend and database, refinement agent, regression check, history, dashboard, CI and releases |
| **Elif Sila Okutucu** | Dataset, mutants and hold-out bugs, metrics, baselines B1/B2, minimal test suite, evaluation and analysis |
| **Nisarga** | Test generation and prompts, metamorphic tests, validator and classification, explanations, baseline B3, test review and export, usability review |

## 15. Repository rules

- `docs/proposal.md` is the first commit; `PROGRESS.md` is updated at least weekly with contributors and links.
- `main` is protected: team members work on `feature/...`, `fix/...` or `docs/...` branches and merge through pull requests with one approval (from the team lead or another member). The team lead may push directly to `main` with small, clearly named commits.
- The backlog is kept as GitHub issues with acceptance criteria.
- Releases `v0.1`, `v0.2` and `v1.0` are tagged with changelogs.
- No API keys, private data or dataset copies in the repository.

## 16. Open questions for the professor

1. Is 10 January the fixed submission date?
2. Does "reference answers must not reach the prompt" mean the MBPP reference solution itself, or only the expected outputs and tests?
