# tripkit — Design Document

> Status: **Draft v0.2** — MVP scoped, ready for implementation
> Last updated: 2026-12-05

Terms used here are defined in the [glossary](glossary.md).

## 1. Vision

tripkit helps plan and run trips with friends — weekend getaways, vacations,
group holidays. Every trip brings the same recurring chores: who paid what,
what food do we need and how much. tripkit takes care of
those chores so the group can focus on the trip itself.

## 2. Motivation

- **Personal tool first.** Built for my own trips and run locally.
- **Learning project.** A playground for Python API design, terminal UIs and
  clean application architecture — the journey matters as much as the result.
- **Terminal-first.** I enjoy working in the terminal, so the primary frontends
  are a CLI and a TUI.

## 3. Goals

- Manage multiple trips from one place.
- Remove repetitive bookkeeping from trip planning.
- Offer the same functionality through several frontends backed by one API.
- Stay small, understandable and pleasant to work on.

## 4. Non-Goals (for now)

- User accounts, logins, permissions.
- Being a booking platform or integrating with booking sites.
- Multi-currency support.
- Mobile apps.
- Hosting or deploying the backend anywhere other than the local machine.
- Scaling beyond a handful of people.

## 5. Users & Usage Model

**Initial model: admin tool.** One person (me) manages trips. Members are
simply people added to a trip by name — they don't interact with the app
themselves.

**Friend access:** not planned. tripkit is a local-only tool. Letting friends
access trips themselves would only be revisited if the backend is ever hosted.

## 6. Feature Areas

### 6.1 Trips

The central concept. A trip has a name, an optional time frame and a group of members.
All other features belong to a trip.

### 6.2 Shared Payments

- Record who paid for what and who it was for.
- See at any time who owes whom.
- Get a suggestion for settling up with as few transfers as possible.

### 6.3 Food Planning

- Plan meals for the trip.
- Derive what to buy and in which quantities, based on the members and
  their individual portion factors.
- Take members' dietary restrictions into account.
- Produce a shopping list.
- Later: AI-generated meal plans and quantities (see roadmap).

### 6.4 Ideas Parking Lot

Not planned, just captured:

- Turning a grocery purchase into a shared expense directly.
- Packing lists / who brings what.
- Trip itinerary / schedule.
- Carpooling / travel arrangements.
- Reusable templates (recipes, packing lists) across trips.
- Shared ingredient catalog instead of free-text ingredient names.
- Per-meal attendance (who eats which meal) and meals scheduled by day/time.

## 7. Architecture Overview

```
  ┌───────┐   ┌───────┐   ┌──────────────┐
  │  CLI  │   │  TUI  │   │ Web (later)  │
  └───┬───┘   └───┬───┘   └──────┬───────┘
      └───────────┼──────────────┘
                  │  HTTP
           ┌──────┴──────┐
           │   Backend   │  FastAPI
           │    (API)    │
           └──────┬──────┘
                  │
           ┌──────┴──────┐
           │   Storage   │  SQLite
           └─────────────┘
```

Guiding principles:

- **API-first.** The backend API is the single source of truth. All frontends —
  CLI, TUI and later web — are clients of the API.
- **Frontends are thin.** No business logic in the CLI/TUI.
- **Domain logic is isolated.** Calculations (balances, settlements, shopping
  quantities) live in plain, well-tested Python, independent of the web framework.
- **Same features in every frontend.** A user-facing feature is done when the
  API, the CLI and the TUI offer it, each with tests — unless this document
  says why a frontend doesn't.
- **One step at a time.** Build one feature end-to-end before starting the next.
- **Local only.** The backend, the SQLite database and the frontends all run on
  the user's own machine; frontends talk to the backend over localhost.
  Hosting the backend elsewhere is a distant maybe, not a goal for the MVP.
- **Backend runs independently.** The backend is started manually as its own
  process. The CLI and TUI only connect to it; they never start or manage it.

### CLI design

The CLI follows the [Command Line Interface Guidelines](https://clig.dev/).
Design decisions for the CLI are checked against that guide first. In practice
this means, among other things:

- **Consistent command structure:** `tripkit <noun> <verb>`, e.g.
  `tripkit trip create`, `tripkit member add`.
- **Help everywhere:** `-h`/`--help` on every command, with examples.
- **Human-first output, machine-readable on request:** readable tables by
  default, `--json` for scripting.
- **stdout for data, stderr for messages and errors;** meaningful exit codes
  (`0` on success, non-zero on failure).
- **Helpful errors:** say what went wrong and how to fix it, e.g. when the
  backend is not running.
- **Safe destructive actions:** deleting asks for confirmation; `--force`
  skips the prompt for non-interactive use.
- **Respect the environment:** no colors when output is not a terminal or
  `NO_COLOR` is set.

## 8. Technology

| Concern   | Choice                  |
|-----------|-------------------------|
| Language  | Python                  |
| Project & dependency management | uv  |
| Backend   | FastAPI                 |
| CLI       | Typer                   |
| TUI       | Textual                 |
| Storage   | SQLite via SQLAlchemy   |
| Docs      | Zensical (see below)    |
| Web       | _later_                 |

### Documentation

The documentation site is built with [Zensical](https://zensical.org) from
`docs/` (config: `zensical.toml`). It replaced the original MkDocs choice:
MkDocs 1.x is effectively unmaintained and its Material theme reaches end of
life in May 2027; Zensical is the successor by the Material team.

- **Local only for now.** `uv run zensical serve` previews the site; CI and
  pre-commit build it with `--strict`, so broken links fail the build. The site
  loads no external resources (system fonts instead of Google Fonts).
- **Upgrade path to GitHub Pages**, when wanted:
  1. In the repository settings, set *Pages → Source* to *GitHub Actions*.
  2. Add a `docs` deploy workflow that runs on pushes to `main` with
     `permissions: pages: write, id-token: write` and the `github-pages`
     environment. Steps: checkout → `.github/actions/setup` →
     `uv run --locked zensical build --strict --clean` →
     `actions/configure-pages` → `actions/upload-pages-artifact` (path `site`)
     → `actions/deploy-pages` (all pinned to commit SHAs).
  3. `site_url` in `zensical.toml` already points to
     `https://lukasvierheilig.github.io/tripkit/`.
  4. Add the docs link to the README and the GitHub repository description.

## 9. Roadmap (rough)

### 9.1 MVP — Most Valuable Path

The smallest version worth using on a real trip:

1. Create a trip.
2. Add members to it, each with:
   - a **portion factor** (default `1.0`, e.g. `0.5` for a child, `1.5` for a
     big eater),
   - optional **dietary restrictions** as simple labels (e.g. `vegetarian`,
     `gluten-free`).
3. Plan meals, each with ingredients given as amounts per person.
4. Generate a shopping list: amounts scaled to the members and combined
   across all meals.

Quantities are calculated by simple, deterministic rules: per-person amount ×
sum of the members' portion factors. In the MVP, dietary restrictions are
only recorded and shown alongside the meal plan and shopping list; they do not
change amounts or suggest substitutions. Smarter handling of restrictions and
AI-generated plans or quantities are **not** part of the MVP.

#### Shopping list rules

- **Units.** A fixed set of units: `g`, `kg`, `ml`, `l`, `pcs`. Amounts are
  converted within weight (`g`/`kg`) and within volume (`ml`/`l`), never
  between them, so the same ingredient in `ml` and `pcs` stays two items.
- **Rounding.** Amounts are always rounded **up** so there is never too
  little: `pcs` to whole pieces, weights and volumes to whole grams and
  millilitres. From 1000 g/ml on they are shown in `kg`/`l` (e.g. `1.2 kg`
  instead of `1200 g`).
- **Order.** Items are sorted alphabetically by name. A trip without members
  (no portions) has an empty shopping list.
- **Ingredient matching.** Ingredients are free text per meal. Entries with the
  same name (case-insensitive, extra whitespace ignored) and compatible units
  are combined into one shopping list line.
- **Meal attendance.** Every member eats every meal. Meals are a simple
  list on the trip, not tied to days or times.

#### API scope

The backend offers basic CRUD (create, read, update, delete) for trips,
members, meals and their ingredients, plus an endpoint to generate the
shopping list. The MVP path above is deliberately general: further endpoints
are added when the CLI or TUI turn out to need them.

The MVP is done when this path works end-to-end through the API and the CLI.

### 9.2 Steps

1. **Foundation** — trips and members end-to-end through API and CLI.
   1. Project skeleton: uv project, FastAPI app, SQLAlchemy + SQLite, Typer
      CLI, pytest — wired together with a trivial health check.
   2. Trips: CRUD in the API and the CLI.
   3. Members: CRUD in the API and the CLI.
2. **Food planning (completes MVP)** — meals and shopping list end-to-end.
   1. Meals and their ingredients: CRUD in the API and the CLI.
   2. Shopping list calculation as plain, tested domain logic.
   3. Shopping list endpoint and CLI command.
   4. Release **v0.1.0**.
3. **Documentation** — documentation site built from `docs/`: user guide for
   the CLI, the existing design, glossary and API pages, and the changelog.
4. **TUI (completes v0.2.0)** — see [9.3 TUI MVP](#93-tui-mvp).
   1. TUI skeleton: `tripkit tui`, trip list (create, delete), help, reload,
      backend-unavailable screen. Starts the shared, typed API client
      (`tripkit/client.py`) with the calls the TUI needs. ✅
   2. Trip view: edit the trip (name, dates); members tab with editing and
      total portions. ✅
   3. Meals tab: meals and their ingredients with editing. ✅
   4. Shopping list tab, updated after every change.
   5. CLI moved onto the typed client (no behavior change); user guide;
      release **v0.2.0**.
5. **Shared payments** — end-to-end through API, CLI and TUI.
6. **AI-assisted food planning** — let AI suggest meals and quantities.
7. **Maybe: going online** — only if the backend is ever hosted; friend access
   would be revisited then.

### 9.3 TUI MVP

The CLI is good for single commands; the TUI's value is seeing a whole trip
at a glance and watching the shopping list change while planning. It is built
with Textual and, like the CLI, is only a client of the API (no business
logic).

**Screens**

1. **Trip list** (start screen): trips with their dates. `Enter` opens a trip,
   `n` creates one, `d` deletes one after confirmation.
2. **Trip view** with three tabs:
   - **Members** — name, portion factor, dietary restrictions, and the total
     portions. Add, edit and remove members in a form.
   - **Meals** — meals on the left, the selected meal's ingredients on the
     right. Add, rename and remove meals; add, edit and remove ingredients.
   - **Shopping list** — the calculated items and the restrictions overview.
3. **Everywhere:** a footer with the available keys, `?` help, `q` quit,
   `Escape` back. If the backend is not reachable, a clear message with a
   retry instead of a crash.

**Behavior**

- **Full editing:** everything the CLI can do for a trip, the TUI can do too,
  including editing the trip itself (see the checklist below).
  Deleting asks for confirmation.
- **Refresh:** after its own changes the TUI reloads the affected data
  (including the shopping list) automatically. Changes made elsewhere, e.g.
  with the CLI, appear after pressing `r`. No polling.
- **Validation** comes from the API: error messages (e.g. a name that is
  already taken) are shown in the form, not re-implemented in the TUI.

**Technical**

- Started with `tripkit tui` (a subcommand of the existing CLI).
- CLI and TUI share one API client (`tripkit/client.py`) that parses
  responses into the Pydantic models from `api/schemas.py`, so both work with
  typed data instead of raw JSON.
- Tested with Textual's test driver (`App.run_test()`, simulated key
  presses) against the in-process backend, like the CLI tests. The coverage
  threshold applies.

**Checklist for v0.2.0** — what the CLI can do, in the TUI:

- [x] List, create, open and delete trips (step 4.1)
- [x] Edit a trip: name, dates, clear dates (step 4.2)
- [x] Members: list with total portions, add, edit, remove (step 4.2)
- [x] Meals: list, add, rename, remove (step 4.3)
- [x] Ingredients: add, edit, remove (step 4.3)
- [ ] Shopping list with the dietary restrictions overview (step 4.4)

Only in the CLI, on purpose: `--json` output (for scripts) and `tripkit
status` (the TUI shows a retry screen instead).

**Not in the TUI MVP:** live updates from other clients (polling), mouse-only
workflows beyond Textual's defaults, themes or configuration, editing several
trips side by side.

## 10. Open Questions

_None at the moment._
