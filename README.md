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
- `main` is protected: all changes go through pull requests with one approval.
- Branches: `feature/...`, `fix/...`, `docs/...`
- Every task is a GitHub issue with acceptance criteria.
- Never commit API keys: copy `.env.example` to `.env` locally.

Setup instructions will be added with the Docker Compose setup.
