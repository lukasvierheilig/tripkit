# tripkit — Glossary

The domain language of tripkit. These terms are used consistently in the
design, the code (models, API, database), the CLI/TUI and the documentation.
If a term changes here, it changes everywhere.

## Core

### Trip

A single journey planned with tripkit, e.g. a weekend getaway. Has a name, an
optional time frame and members. Everything else belongs to a trip.

### Member

A person taking part in a trip. Members are added by name and do not use the
app themselves. Names are unique within a trip, ignoring case ("Anna" and
"anna" are the same member). A member has a portion factor and may have
dietary restrictions.

_Avoid:_ participant, guest, traveler, person.

### User

The person operating tripkit. The user manages trips and is not necessarily a
member of them.

---

## Food planning

### Portion factor

How much a member eats relative to an average adult. Defaults to `1.0`;
e.g. `0.5` for a child, `1.5` for a big eater. Must be greater than `0` and at
most `10`.

### Total portions

The sum of the portion factors of all members of a trip. Shopping amounts are
scaled by this number.

### Dietary restriction

A simple label on a member describing what they can or will not eat, e.g.
`vegetarian`, `gluten-free`. Labels are stored lowercase without duplicates.
In the MVP, restrictions are only shown, not acted upon.

### Meal

Something the group eats during the trip, e.g. "Pasta bolognese". A meal is a
list of ingredients. In the MVP every member eats every meal, and meals are
not tied to a day or time.

_Avoid:_ recipe, dish.

### Ingredient

One line of a meal: a name, an amount per person (greater than `0`) and a
unit, e.g. `pasta, 125 g`. Ingredient names are free text.

### Unit

The unit of an amount. One of `g`, `kg`, `ml`, `l`, `pcs`.

### Shopping list

Everything to buy for a trip, generated from its meals: each ingredient's
amount per person × total portions, combined across all meals.

### Shopping list item

One line of the shopping list: an ingredient name with its combined amount
and unit. Ingredients with the same name (case-insensitive, extra whitespace
ignored) and compatible units become one item.

---

## Later

Terms for shared payments are defined when that feature is designed.
