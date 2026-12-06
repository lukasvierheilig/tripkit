# Changelog

All notable changes to tripkit are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.2.0] - 2026-12-06

A robust command line: every feature is written down as a user story and
tested like a user would use it, error messages are plain sentences, and odd
input is handled. The terminal UI is included as a preview, but already
deprecated: a web UI will replace it in 0.3.0.

### Added

- User stories in the documentation: the complete feature set, with a status
  per frontend.
- Documentation site built with Zensical: home page, user guide, glossary, API
  overview, changelog, design and development notes. Preview it with
  `uv run zensical serve`.
- Terminal UI, started with `tripkit tui` (preview): list, create, edit and
  delete trips; add, edit and remove members and see the total portions;
  plan meals and their ingredients; switch tabs with `1`–`3`; reload with
  `r`, help with `?`, and a retry screen when the backend isn't running.

### Deprecated

- The terminal UI (`tripkit tui`) is no longer developed and will be removed
  in 0.3.0, when a web UI replaces it.

### Changed

- Limits that keep amounts meaningful: a portion factor is between 0.01 and
  10 (before: anything above 0), an amount per person between 0.001 and
  100,000 (before: anything above 0).
- IDs of deleted trips, members, meals and ingredients are never reused, so
  a stale ID can't point to something new. This applies to databases created
  from this version on; existing databases keep the old behavior.

### Fixed

- Names and dietary restrictions can't contain line breaks, tabs or other
  control characters, which broke the tables.
- The command line prints names exactly as typed; text in square brackets
  (e.g. `[bold]`) was taken as formatting.
- Very large IDs give "not found" instead of a server error.
- Numbers are written out in full: no `1e+07`, and large amounts are no
  longer rounded (e.g. `1234.567 kg`, not `1234.57 kg`).
- Error messages for invalid input are plain sentences, e.g. "Portion factor
  can be at most 10." instead of "portion_factor: Input should be less than or
  equal to 10".
- `tripkit member list` says "1 member" and "1 portion" for one.
- `tripkit member add/update --portion nan` (or `inf`) no longer crashes; it
  reports that numbers must be finite.

## [0.1.0] - 2026-12-05

First release: the MVP. Plan a trip from the terminal — create it, add members
with portion factors and dietary restrictions, plan meals, and get a shopping
list with amounts calculated for the group.

### Added

- Backend API (FastAPI) with SQLite storage, started manually with `tripkit-server`.
- `GET /health` and `tripkit status` to check that the backend is reachable.
- Trips: create, list, show, update and delete through the API (`/trips`) and
  the CLI (`tripkit trip …`), with table or `--json` output.
- Members: add, list, show, update and remove the members of a trip through the
  API (`/trips/{id}/members`, `/members/{id}`) and the CLI (`tripkit member …`).
  Each member has a portion factor and optional dietary restrictions; names are
  unique within a trip, ignoring case.
- Meals and ingredients: plan the meals of a trip through the API
  (`/trips/{id}/meals`, `/meals/{id}`, `/meals/{id}/ingredients`,
  `/ingredients/{id}`) and the CLI (`tripkit meal …`, `tripkit ingredient …`).
  Ingredient amounts are per person in `g`, `kg`, `ml`, `l` or `pcs`.
- Deleting a trip also deletes its members, meals and ingredients; deleting a
  meal deletes its ingredients.
- Shopping list: `GET /trips/{id}/shopping-list` and
  `tripkit shopping-list --trip ID` show everything to buy for a trip. Amounts
  are scaled to the members' portion factors, combined across meals by
  ingredient name, converted between g/kg and ml/l, and always rounded up.
  Members' dietary restrictions are listed alongside.
- `tripkit --version`; the version is also shown in the API docs.

[Unreleased]: https://github.com/lukasvierheilig/tripkit/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/lukasvierheilig/tripkit/compare/v0.1.0...v0.2.0
[0.1.0]: https://github.com/lukasvierheilig/tripkit/releases/tag/v0.1.0
