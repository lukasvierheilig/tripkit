# tripkit — API Overview

The MVP API at a glance. Once the backend runs, the interactive OpenAPI docs at
`/docs` are the detailed reference; this page is the plan behind them.
Terms follow the [glossary](glossary.md).

## Endpoints

| Resource      | Endpoints |
|---------------|-----------|
| Health        | `GET /health` |
| Trips         | `GET /trips` · `POST /trips` · `GET /trips/{trip_id}` · `PATCH /trips/{trip_id}` · `DELETE /trips/{trip_id}` |
| Members       | `GET /trips/{trip_id}/members` · `POST /trips/{trip_id}/members` · `GET /members/{member_id}` · `PATCH /members/{member_id}` · `DELETE /members/{member_id}` |
| Meals         | `GET /trips/{trip_id}/meals` · `POST /trips/{trip_id}/meals` · `GET /meals/{meal_id}` · `PATCH /meals/{meal_id}` · `DELETE /meals/{meal_id}` |
| Ingredients   | `POST /meals/{meal_id}/ingredients` · `GET /ingredients/{ingredient_id}` · `PATCH /ingredients/{ingredient_id}` · `DELETE /ingredients/{ingredient_id}` |
| Shopping list | `GET /trips/{trip_id}/shopping-list` (calculated, read-only) |

**Shallow nesting:** resources are created and listed under their parent
(`POST /trips/1/members`) but read, updated and deleted by their own ID
(`/members/7`). A meal's ingredients are returned with `GET /meals/{meal_id}`
and added one at a time with `POST /meals/{meal_id}/ingredients`.

## Data

```text
Trip        id, name, start_date?, end_date?
Member      id, trip_id, name (unique per trip, ignoring case), portion_factor = 1.0 (0.01–10),
            dietary_restrictions: list[str] = [] (stored lowercase, no duplicates)
Meal        id, trip_id, name, ingredients: list[Ingredient] (oldest first)
Ingredient  id, meal_id, name, amount (0.001–100000, per person), unit: g | kg | ml | l | pcs
```

Shopping list response:

```json
{
  "trip_id": 1,
  "total_portions": 4.5,
  "items": [
    {"name": "pasta", "amount": 1.2, "unit": "kg"},
    {"name": "eggs", "amount": 9, "unit": "pcs"}
  ],
  "dietary_restrictions": {"vegetarian": ["Anna"], "gluten-free": ["Ben"]}
}
```

## Conventions

- **Status codes:** create → `201` with the created object; `PATCH` updates
  only the fields sent; delete → `204`; unknown ID → `404`; invalid input →
  `422`; name already taken → `409`.
- **Error messages** are plain sentences a frontend can show as they are. For
  invalid input (`422`), `detail` is a list with one entry per problem:
  `{"loc": ["body", "portion_factor"], "type": "greater_than_equal", "msg": "Portion
  factor must be at least 0.01."}` — `loc` and `type` for programs, `msg` for
  people. Other errors have a single message in `detail`.
- **Cascading deletes:** deleting a trip deletes its members, meals and
  ingredients; deleting a meal deletes its ingredients.
- **Amounts** are plain floats. Rounding and readable units are handled by the
  shopping list calculation.
- **Ingredient names** are stored as entered and only normalized when the
  shopping list combines them.
- **No version prefix** — local only, and all clients are under our control.
