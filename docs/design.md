# tripkit — Design Document

> Status: **Draft v0.1** — brainstorming phase
> Last updated: 2026-12-04

## 1. Vision

tripkit helps plan and run trips with friends — weekend getaways, vacations,
group holidays. Every trip brings the same recurring chores: who paid what,
where do we stay, what food do we need and how much. tripkit takes care of
those chores so the group can focus on the trip itself.

## 2. Motivation

- **Personal tool first.** Built for my own trips; possibly shared with friends later.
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
- Scaling beyond a handful of people.

## 5. Users & Usage Model

**Initial model: admin tool.** One person (me) manages trips. Participants are
simply people added to a trip by name — they don't interact with the app
themselves.

**Possible later model:** friends access trips themselves via a web frontend.
This is explicitly out of scope until the core is working.

## 6. Feature Areas

### 6.1 Trips

The central concept. A trip has a name, a time frame and a group of participants.
All other features belong to a trip.

### 6.2 Shared Payments

- Record who paid for what and who it was for.
- See at any time who owes whom.
- Get a suggestion for settling up with as few transfers as possible.

### 6.3 Accommodation Selection

- Collect candidate places to stay.
- Compare them (price, capacity, per-person cost, notes).
- Let the group decide (e.g. voting).

### 6.4 Food Planning

- Plan meals for the trip.
- Derive what to buy and in which quantities, based on the number of people.
- Produce a shopping list.

### 6.5 Ideas Parking Lot

Not planned, just captured:

- Turning a grocery purchase into a shared expense directly.
- Packing lists / who brings what.
- Trip itinerary / schedule.
- Carpooling / travel arrangements.
- Reusable templates (recipes, packing lists) across trips.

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
           │   Storage   │
           └─────────────┘
```

Guiding principles:

- **API-first.** The backend API is the single source of truth. All frontends —
  CLI, TUI and later web — are clients of the API.
- **Frontends are thin.** No business logic in the CLI/TUI.
- **Domain logic is isolated.** Calculations (balances, settlements, shopping
  quantities) live in plain, well-tested Python, independent of the web framework.
- **One step at a time.** Build one feature end-to-end before starting the next.

## 8. Technology

| Concern   | Choice                  |
|-----------|-------------------------|
| Language  | Python                  |
| Project & dependency management | uv  |
| Backend   | FastAPI                 |
| CLI       | _tbd_                   |
| TUI       | _tbd_                   |
| Storage   | _tbd_                   |
| Web       | _later_                 |

## 9. Roadmap (rough)

1. **Foundation** — project setup, trips and participants via the API.
2. **Shared payments** — end-to-end through API and CLI.
3. **TUI** — a first interactive view of trips.
4. **Food planning.**
5. **Accommodation selection.**
6. **Going online** — web frontend, sharing with friends.

## 10. Open Questions

- What is the minimum useful version — which feature makes tripkit worth using on the next real trip?
- Which CLI and TUI libraries?
- How is the app run day-to-day — local server, always-on server?
- How (and whether) do friends ever get access?
