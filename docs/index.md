# tripkit

**Plan and run trips with friends from the terminal.**

Every trip brings the same chores: who comes along, what do we eat, and how
much do we need to buy? tripkit takes care of the bookkeeping so the group can
focus on the trip itself.

```console
$ tripkit shopping-list --trip 1
Shopping list for Summer camp  (trip 1, 4 portions)
┏━━━━━━━━━━━━━┳━━━━━━━━┓
┃ Item        ┃ Amount ┃
┡━━━━━━━━━━━━━╇━━━━━━━━┩
│ eggs        │ 6 pcs  │
│ milk        │ 800 ml │
│ Pasta       │ 1.1 kg │
│ tomatoes    │ 8 pcs  │
└─────────────┴────────┘
Dietary restrictions (not taken into account in the amounts):
  vegetarian: Anna, Carla
```

## What it does

- **Trips** with an optional date range.
- **Members** with a portion factor (`0.5` for a child, `1.5` for a big eater)
  and dietary restrictions.
- **Meals** with ingredients given as amounts per person.
- A **shopping list** that scales every amount to the group, combines the
  same ingredient across meals and rounds up, so there is never too little.

Everything runs locally: a small backend keeps the data in SQLite, and the
`tripkit` command line talks to it.

## Where to go next

- [User guide](user-guide.md) — install tripkit and plan your first trip.
- [Glossary](glossary.md) — the words tripkit uses, and what they mean.
- [API](api.md) — the HTTP API behind the command line.
- [Design](design.md) — goals, decisions and the roadmap.
