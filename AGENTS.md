# Repository Guidelines

## Project Structure & Module Organization
- Root contains `README.md` and `backend/` for service code. Keep app logic under `backend/src/`, reusable helpers in `backend/src/lib/`, and configuration in `backend/config/` (create directories as you add components).
- Place automated tests in `backend/tests/` mirroring module names (e.g., `backend/src/appointments.py` → `backend/tests/test_appointments.py`).
- Store design docs or ADRs in `docs/` and sample configuration in `.env.example`; never commit real secrets.

## Build, Test, and Development Commands
- Recommended Python workflow (adopt once dependencies are added): `python -m venv .venv && source .venv/bin/activate`, then `pip install -r requirements.txt`.
- Run the suite with `pytest` from the repo root; add `-k <pattern>` for focused runs. Keep tests fast and deterministic.
- Add a `Makefile` (or `justfile`) with `install`, `lint`, `test`, and `serve` targets as you stabilize tooling; document new commands in `README.md` to keep onboarding simple.

## Coding Style & Naming Conventions
- Use 4-space indentation and UTF-8 text files. Prefer `snake_case` for modules, functions, and variables; use `PascalCase` for classes.
- Keep functions small and pure where practical; push I/O to the edges. Validate inputs at API boundaries and log actionable messages.
- When introducing linters/formatters (e.g., `ruff`, `black`, `isort`), add configs under `pyproject.toml` or tool-specific files and run them before committing.

## Testing Guidelines
- Co-locate fixtures and factories in `backend/tests/fixtures/` to avoid duplication. Use descriptive test names and one assertion theme per test.
- Aim for high coverage on domain logic and any clinical/decision rules; integration tests should cover API contracts and error paths.
- If you add async code, include tests for concurrency and cancellation paths; prefer fakes over real external calls.

## Commit & Pull Request Guidelines
- Follow a Conventional Commit style (`feat: ...`, `fix: ...`, `chore: ...`, `docs: ...`) with concise, present-tense summaries.
- For PRs, include the problem statement, the solution approach, test evidence (commands + results), and screenshots or JSON samples for API changes.
- Keep PRs small and focused; call out breaking changes and required migrations in the description.

## Security & Configuration Tips
- Keep secrets out of git; rely on environment variables and provide `.env.example` with safe defaults.
- Check generated health data for PII before committing fixtures or logs. Prefer anonymized, synthetic samples.
- Review dependencies for licenses and vulnerabilities when adding packages; note any risk in the PR summary.
