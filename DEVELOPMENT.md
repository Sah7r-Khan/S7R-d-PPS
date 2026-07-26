# Development workflow â€” S7R-d-PPS

Branching
- Primary development branch: `development`
- Releases are merged into `main` only after CI and code review.
- Create feature branches: `feature/<short-desc>`.

Commits and PRs
- Follow conventional commits style: `feat:`, `fix:`, `chore:`, `docs:`, `refactor:`.
- Add tests for new features and update docs.

Environment
- Use a virtualenv and install requirements.txt.
- Use tools: `black`, `ruff` for formatting and linting.

Testing
- Run tests with pytest: `pytest tests/`

Packaging
- Use `pyproject.toml` and `setup.cfg` (included).
- For local builds: `python -m build` then `pip install dist/*.whl`.

Security
- Do NOT commit secrets. Use .env for local configuration and GitHub Secrets for CI.

Code ownership
- All changes must include docstrings and follow PEP8 and project coding standards.
