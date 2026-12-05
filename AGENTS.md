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

## Type checking

- Code is type-checked with **basedpyright** (`recommended` mode, configured in
  `[tool.basedpyright]` in `pyproject.toml`; a few rules are switched off there,
  each with its reason). Run it with `uv run basedpyright`.
- Write fully typed code: annotate parameters and return values, give generics
  their type arguments (`dict[str, object]`, not `dict`).
- Don't silence diagnostics with `# pyright: ignore` or `cast()` unless there is
  no better fix, and say why in a comment. Prefer changing the configuration
  for a whole rule, with a reason, over scattering ignores.

## Definition of done

A task is only finished when **all** of these pass with **no errors and no
warnings** — fix every warning, don't leave any for later:

```sh
uv lock --check
uv run ruff check .
uv run ruff format --check .
uv run basedpyright --warnings
uv run pytest
uv run zensical build --strict --clean
```

This applies before every commit and before reporting work as done. pytest
treats warnings as errors (`filterwarnings = ["error"]`), and
`basedpyright --warnings` fails on warnings too.

## Pre-commit hooks

- `.pre-commit-config.yaml` mirrors CI locally: the same checks, with the same
  locked tool versions (`uv run --locked …`), run on **every commit on every
  branch**. A commit that would fail CI is stopped before it is created.
- Set up once per clone: `uv run pre-commit install`.
- Run all hooks manually: `uv run pre-commit run --all-files`.
- The ruff hooks fix what they can; if they change files, the commit is
  stopped — review the changes, `git add` them and commit again.
- Never bypass the hooks (`git commit --no-verify`). Fix the problem instead.
- When a check is added to or changed in CI, change the pre-commit hooks in
  the same commit (and vice versa), so both always run the same checks.

## Continuous integration

- GitHub Actions (`.github/workflows/ci.yml`) runs exactly the checks above on
  every push to `main` and every pull request, plus `uv build`. A red CI is a
  blocker: fix it before doing anything else.
- Shared setup (uv, cache, `uv sync --locked`) lives in the composite action
  `.github/actions/setup`. The uv version there matches the one used locally.
- Third-party actions are pinned to a full commit SHA with the version in a
  comment (e.g. `@3d3c42e… # v7.0.1`), so a moved tag can't change what runs.

## Testing

- **Everything is tested with pytest.** Every change to behavior comes with
  tests; no feature is done without them.
- Run the full suite with `uv run pytest`. It must pass before every commit.
- Test at the right level:
  - domain logic (e.g. shopping list calculation): plain unit tests,
  - API: FastAPI's `TestClient`,
  - CLI: Typer's `CliRunner`,
  - TUI: Textual's `App.run_test()` (the `tui` fixture, with `backend`),
  - features across all frontends: acceptance scenarios (see below).
- Tests live in `tests/`.
- **Coverage** (branch coverage of `src/tripkit`) is measured on every test run
  and must not fall below `fail_under` in `[tool.coverage.report]` in
  `pyproject.toml` (currently 97 %). New code comes with tests that cover it.
  Never lower the threshold; raise it whenever coverage goes up, with 100 % as
  the goal. CI shows the coverage table in the run's job summary.
  `uv run coverage html` creates a browsable report in `htmlcov/`. Use
  `pytest --no-cov` when debugging.

### Acceptance tests: one feature set for all frontends

`tests/acceptance/` describes what tripkit can do, as scenarios in domain
language ("add member Anna to Summer camp"). Every scenario runs against every
frontend through a **driver** (`tests/acceptance/drivers.py`): `CliDriver`
runs `tripkit` commands, `TuiDriver` presses keys in the TUI. So a feature
exists in a frontend exactly when its scenarios pass there.

- A **new feature** gets a scenario (and the step in `Driver`) in the same
  change that adds it to the API and the CLI. The detailed edge cases stay in
  the API, CLI and TUI tests.
- A frontend that doesn't offer a scenario yet keeps the `Driver` default
  (`NotImplementedError`), and the scenario is marked
  `@pytest.mark.planned("tui", release="0.2.0", step="4.3")`. It is then an
  expected failure until that release, and a real failure from that release
  on, so a release can't ship with planned features missing.
- When a frontend implements the feature, implement the step in its driver
  and remove the mark (a passing scenario with the mark fails as `XPASS`).
- `pytest -rx` lists everything still planned.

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

## Documentation

- The documentation site is built with Zensical from `docs/` (`zensical.toml`).
  Preview it with `uv run zensical serve`.
- User-facing changes update [docs/user-guide.md](docs/user-guide.md) in the
  same commit (new commands, options, behavior).
- New pages are added to `nav` in `zensical.toml`. The changelog page includes
  `CHANGELOG.md`; don't copy it.
- The site must build with `--strict` (no warnings, no broken links) and load
  no external resources.

## Design decisions

- Decisions that change the design are recorded in
  [docs/design.md](docs/design.md).
- The CLI follows [clig.dev](https://clig.dev/); see the CLI design section of
  the design doc.

## Git

- **Never commit, merge or push unless explicitly asked to.** Finishing a
  task, passing checks or an earlier "yes" for a different change is not
  permission. Prepare the change, report it, and wait to be told.
- `main` holds finished work. Every change is built on its own branch and
  merged into `main` when done (fast-forward, after tests and ruff pass).
- Branch names: `<type>/<short-description>`, e.g. `feat/members`,
  `fix/date-validation`, `docs/glossary`.
- Small, focused commits following
  [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/):
  `<type>(<optional scope>): <summary>`, e.g. `feat(cli): add member commands`.
  Types: `feat`, `fix`, `docs`, `test`, `refactor`, `chore`, `build`.
  Breaking changes are marked with `!` (e.g. `feat(api)!: …`).

## Versioning and releases

- tripkit follows [Semantic Versioning](https://semver.org/). While the version
  is `0.x`, minor versions may contain breaking changes.
- The version lives in exactly one place: `version` in `pyproject.toml`. Code
  reads it via `tripkit.__version__`; it is shown by `tripkit --version` and
  in the API docs. Change it only with `uv version`.
- Between releases the version carries a `.devN` suffix (e.g. `0.1.0.dev0`),
  so unreleased code is never mistaken for a release.
- Every user-facing change gets an entry under `## [Unreleased]` in
  [CHANGELOG.md](CHANGELOG.md) (format:
  [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)), in the same
  commit as the change.
- Planned milestones: **0.1.0** = MVP complete (roadmap steps 1–2).
- Release steps (example: releasing 0.2.0 after 0.1.0):
  1. `uv version --bump stable` (e.g. `0.2.0.dev0` → `0.2.0`). The tests now
     fail for every acceptance scenario still `planned` for this release:
     finish those features or move them to a later release first.
  2. In `CHANGELOG.md`, rename `[Unreleased]` to `[0.2.0] - YYYY-MM-DD`, start
     a new empty `[Unreleased]` section, and update the links at the bottom:

     ```markdown
     [Unreleased]: https://github.com/lukasvierheilig/tripkit/compare/v0.2.0...HEAD
     [0.2.0]: https://github.com/lukasvierheilig/tripkit/compare/v0.1.0...v0.2.0
     ```

  3. Commit `chore(release): v0.2.0` and create an annotated tag:
     `git tag -a v0.2.0 -m "tripkit 0.2.0"`.
  4. Start the next cycle: `uv version 0.3.0.dev0`, commit
     `chore: start 0.3.0 development`.
  5. Push `main` and the tag: `git push origin main v0.2.0`.
  6. On GitHub: Releases → Draft a new release → choose the tag, title
     `v0.2.0` → "Generate release notes" → Publish.
