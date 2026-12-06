# tripkit

[![CI](https://github.com/lukasvierheilig/tripkit/actions/workflows/ci.yml/badge.svg)](https://github.com/lukasvierheilig/tripkit/actions/workflows/ci.yml)

Plan and run trips with friends from the terminal.

Documentation: run `uv run zensical serve` and open <http://localhost:8001>,
or read the Markdown in [docs/](docs/) — start with the
[user guide](docs/user-guide.md).

See [docs/design.md](docs/design.md) for the design and
[docs/glossary.md](docs/glossary.md) for the domain language.
Project workflow rules are in [AGENTS.md](AGENTS.md).

## Development

```sh
uv sync                              # install dependencies
uv run pre-commit install            # run the CI checks on every commit (once per clone)
uv run pre-commit run --all-files    # run all checks now, exactly like CI
uv run pytest                        # run the tests with coverage (min. 98 %), in parallel
uv run coverage html                 # browsable coverage report in htmlcov/
uv run ruff check --fix . && uv run ruff format .   # lint and format
uv run basedpyright --warnings       # type check
```

## Running

```sh
uv run tripkit-server   # start the backend (keep it running)
uv run tripkit status   # in another terminal: check the CLI can reach it
```

Configuration via environment variables:

| Variable          | Default                               |
|-------------------|---------------------------------------|
| `TRIPKIT_DB`      | `~/.local/share/tripkit/tripkit.db`   |
| `TRIPKIT_HOST`    | `127.0.0.1`                           |
| `TRIPKIT_PORT`    | `8000`                                |
| `TRIPKIT_API_URL` | `http://127.0.0.1:8000`               |
