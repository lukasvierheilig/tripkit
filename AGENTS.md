# AGENTS.md

Working rules for this project — for humans and AI coding agents alike.
_What_ we build and _why_ lives in [docs/design.md](docs/design.md); this file
is about _how_ we work.

## Tooling

- Use **uv** for everything: `uv add <pkg>` (`--dev` for dev tools),
  `uv run <cmd>`. Do not use `pip` directly.
- Python version is pinned in `.python-version`.

## Testing

- **Everything is tested with pytest.** Every change to behavior comes with
  tests; no feature is done without them.
- Run the full suite with `uv run pytest`. It must pass before every commit.
- Test at the right level:
  - domain logic (e.g. shopping list calculation): plain unit tests,
  - API: FastAPI's `TestClient`,
  - CLI: Typer's `CliRunner`.
- Tests live in `tests/`.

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
