# Changelog

All notable changes to tripkit are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- Backend API (FastAPI) with SQLite storage, started manually with `tripkit-server`.
- `GET /health` and `tripkit status` to check that the backend is reachable.
- Trips: create, list, show, update and delete through the API (`/trips`) and
  the CLI (`tripkit trip …`), with table or `--json` output.
- `tripkit --version`; the version is also shown in the API docs.
