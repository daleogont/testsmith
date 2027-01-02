# Progress Log

Updated at least weekly. Newest entries at the top. Each entry lists what was done, who did it, decisions, obstacles, and links to commits/issues/PRs.

---

## 2027-01-02 — Phase 1 completed (v0.1)

**Completed**
- MBPP subset: 60 problems (30 dev / 30 test, seed 42), dataset card, reproducible selection in `data/mbpp_selection.json` (Elif)
- AST mutation operators ROR, AOR, CRP: 558 mutants with unit tests; the original MBPP tests kill ~79% of them, our first B1 number (Elif)
- LLM test generator: structured prompt, cached calls, Claude and Ollama support, parsing into pytest with reasons for rejected tests, 26 unit tests; 62% of generated tests valid on the reference with Qwen2.5-Coder 3B (Nisarga)
- Docker Compose stack (FastAPI, PostgreSQL, React), database schema, CI with 3 jobs (Daniil)
- Sandbox: disposable container with no network, read-only filesystem, memory/CPU/process/time limits; 5 hostile samples blocked, 10/10 backend tests pass (Daniil)
- Both feature branches reviewed and merged into `main` (PR #1, PR #2) (Daniil)

**Decisions**
- LLM: a stronger model is needed for the final results; asking the professor about API credits, otherwise one shared key
- NFR4: current Claude models don't accept temperature or seed, so every request and answer is stored instead (Nisarga)
- `main` protected: team members merge via PR with one approval; the team lead may push directly

**Obstacles**
- Docker on macOS could not mount files from the Desktop folder; project moved to `~/dev`
- Python Docker SDK needs the default Docker socket enabled in Docker Desktop

**Moved to Phase 2**
- End-to-end run of one problem (data → generator → sandbox) becomes the first step of the API pipeline

**Next (Phase 2, starts 2 Jan)**
- Daniil: API endpoints and end-to-end pipeline, refinement loop v1, remaining 5 hostile samples, regression check
- Elif: DB loader, equivalent-mutant filter, metrics, baselines B1/B2, minimal test suite, proposal sections 5 and 9
- Nisarga: test classification, tautology validator, metamorphic tests, baseline B3, user journeys and NFR4 in the proposal

---

## 2026-12-17 — Phase 1 start

**Completed**
- Repository created; proposal, README, progress log and repo rules added (Daniil)
- Project scope agreed by the team: minimal version for 10 Jan, upgrades afterwards
- Problems table schema agreed with Elif (task_id, description, reference code, MBPP test list, split)

**Decisions**
- Stack: React + FastAPI + PostgreSQL in Docker Compose
- 60 MBPP problems (30 dev / 30 test), fixed seed
- Hold-out rule: hidden mutants and hold-out bugs never reach any prompt
- MBPP selection (IDs + seed) committed in `data/mbpp_selection.json` for a reproducible split
- MBPP test_list stays out of all prompts until the professor confirms what "reference answers" means

**Next (Phase 1, until 23 Dec)**
- Daniil: Docker Compose skeleton, database schema, sandbox with first hostile samples
- Elif: MBPP selection and loading, first mutation operators
- Nisarga: LLM choice, first prompt, parsing into pytest, users and user journeys