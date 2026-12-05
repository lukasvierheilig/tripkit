# AGENTS.md

Working rules for this project — for humans and AI coding agents alike.
_What_ we build and _why_ lives in [docs/design.md](docs/design.md); this file
is about _how_ we work.

## Tooling

- Use **uv** for everything: `uv add <pkg>` (`--dev` for dev tools),
  `uv run <cmd>`. Do not use `pip` directly.
- Python version is pinned in `.python-version`.

## Linting and formatting

- **After every file change**, run the ruff linter and formatter:

  ```sh
  uv run ruff check --fix .
  uv run ruff format .
  ```

  Fix anything `ruff check` can't fix automatically before moving on.
- Ruff is configured in `pyproject.toml` (`[tool.ruff]`). Don't silence rules
  with `# noqa` unless there is a good reason, and say why in the comment.
- `uv run ruff check . && uv run ruff format --check .` must pass before every
  commit, together with the tests.

## Testing

- **Everything is tested with pytest.** Every change to behavior comes with
  tests; no feature is done without them.
- Run the full suite with `uv run pytest`. It must pass before every commit.
- Test at the right level:
  - domain logic (e.g. shopping list calculation): plain unit tests,
  - API: FastAPI's `TestClient`,
  - CLI: Typer's `CliRunner`.
- Tests live in `tests/`.

Test patterns follow "Pytest Design Patterns" (Miloslav Pojman, EuroPython
2024, [slides](https://pojman.cz/2024/pytest/)):

- **Database isolation.** Every test runs inside a transaction that is rolled
  back afterwards (`db_connection` → `db_session` in `tests/conftest.py`). The
  API gets the test's session via `dependency_overrides`. Never create tables,
  engines or database files in individual tests. `tests/test_db_isolation.py`
  guards this setup.
- **Use the fixture chain:** `db_session` for domain/DB tests, `api` for API
  tests, `backend` for CLI tests (routes the CLI to the in-process API).
- **Explicit test data.** Each test creates the data it needs, via factory
  fixtures (e.g. `create_trip(name=...)`) that fill sensible defaults. No
  shared global test data.
- **Fixtures close to tests.** Start with ad hoc data in the test; move to a
  fixture in the test file, then to `conftest.py` only when it's reused.
- **Fake, don't mock.** External services (e.g. a future AI integration) sit
  behind a small interface; tests use a fake implementation injected via
  dependency overrides instead of patching library internals.
- **Optional integration tests.** Tests that need real external services skip
  themselves when credentials are missing.

## Domain language

- Use the terms from [docs/glossary.md](docs/glossary.md) in code, API,
  database, CLI and docs (e.g. _member_, never _participant_).
- New domain terms are added to the glossary when they are introduced.

## Design decisions

- Decisions that change the design are recorded in
  [docs/design.md](docs/design.md).
- The CLI follows [clig.dev](https://clig.dev/); see the CLI design section of
  the design doc.

## Git

- `main` holds finished work. Each roadmap slice is built on its own branch
  and merged into `main` when done.
- Small, focused commits with descriptive messages.
