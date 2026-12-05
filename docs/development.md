# Development

## Setup

```sh
git clone git@github.com:lukasvierheilig/tripkit.git
cd tripkit
uv sync                      # install dependencies
uv run pre-commit install    # run the CI checks on every commit
```

## Everyday commands

| Command | What it does |
|---|---|
| `uv run tripkit-server` | Start the backend from the source tree |
| `uv run tripkit …` | Run the command line from the source tree |
| `uv run pre-commit run --all-files` | Run every check, exactly like CI |
| `uv run pytest` | Tests with coverage (at least 97 %) |
| `uv run coverage html` | Browsable coverage report in `htmlcov/` |
| `uv run basedpyright --warnings` | Type check |
| `uv run ruff check --fix . && uv run ruff format .` | Lint and format |
| `uv run zensical serve` | Preview this documentation at <http://localhost:8001> (port 8000 is the backend) |

## Project layout

```text
src/tripkit/
  domain/     plain Python: units, shopping list calculation
  models.py   SQLAlchemy models
  api/        FastAPI backend (one router per resource)
  cli/        Typer command line (one module per command group)
tests/        pytest: domain, API, CLI and TUI tests; acceptance/ runs
              every scenario against every frontend
docs/         this documentation
```

## Rules

How we work — testing, type checking, commits, versioning and releases — is
described in
[AGENTS.md](https://github.com/lukasvierheilig/tripkit/blob/main/AGENTS.md).
It applies to humans and AI coding agents alike.
