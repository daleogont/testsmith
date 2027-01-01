# TestSmith — Intelligent Unit-Test Engineer

TestSmith uses an LLM to generate unit tests for Python functions, then measures whether those tests **actually catch bugs**. It runs them in a secure sandbox against a correct reference implementation and against deliberately faulty variants (mutants).

> Course: Deep Learning & Generative AI (PW26-DSC02 DL_GenAI_90), Winter 2026/27
> Team: Daniil Hontar (lead), Elif Sila Okutucu, Nisarga

## Status
🚧 Phase 1 — Foundation. See [PROGRESS.md](PROGRESS.md) for the weekly log and [docs/proposal.md](docs/proposal.md) for the full plan.

## Planned stack
React · FastAPI · PostgreSQL · Docker Compose · LLM API

## Dataset
[MBPP — Mostly Basic Python Problems](https://github.com/google-research/google-research/tree/master/mbpp) (Google Research, CC BY 4.0). Downloaded by script; not stored in this repository.

## Workflow
- `main` is protected: team members merge through pull requests with one approval (from the team lead or another member). The team lead may push directly to `main` with small, clearly named commits.
- Branches: `feature/...`, `fix/...`, `docs/...`
- Every task is a GitHub issue with acceptance criteria.
- Never commit API keys: copy `.env.example` to `.env` locally.

## Setup
1. Copy `.env.example` to `.env` and fill in the values
2. `docker compose up --build`
3. Frontend: http://localhost:5173 · API: http://localhost:8000/health
