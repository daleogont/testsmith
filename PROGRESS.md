# Progress Log

Updated at least weekly. Newest entries at the top. Each entry lists what was done, who did it, decisions, obstacles, and links to commits/issues/PRs.

---

## 2026-12-17 — Phase 1 start

**Completed**
- Repository created; proposal, README, progress log and repo rules added (Daniil)
- Project scope agreed by the team: minimal version for 10 Jan, upgrades afterwards
- Docker Compose skeleton (FastAPI, PostgreSQL, React), database schema and CI added (Daniil)
- Problems table schema agreed with Elif (task_id, description, reference code, MBPP test list, split)

**Decisions**
- Stack: React + FastAPI + PostgreSQL in Docker Compose
- 60 MBPP problems (30 dev / 30 test), fixed seed
- Hold-out rule: hidden mutants and hold-out bugs never reach any prompt
- `main` protected; all work through pull requests
- MBPP selection (IDs + seed) committed in datasets/mbpp_selection.json for a reproducible split
- MBPP test_list stays out of all prompts until the professor confirms what "reference answers" means
- `main` protected: team members merge via PR with one approval; team lead may push directly

**Next (Phase 1, until 23 Dec)**
- Daniil: Docker Compose skeleton, database schema, sandbox with first hostile samples
- Elif: MBPP selection and loading, first mutation operators
- Nisarga: LLM choice, first prompt, parsing into pytest, users and user journeys
