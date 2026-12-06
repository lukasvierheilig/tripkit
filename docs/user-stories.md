# User stories

The complete feature set of tripkit, from the user's point of view. The user
is the trip organizer (see [Glossary](glossary.md)); there are no other users.

Every story has acceptance criteria: what must be true for the story to work.
Each frontend that offers a story has a **story test** that walks through it
like a user would, named after the story: `test_us01_cli_…`, `test_us01_web_…`
in `tests/stories/`. A test checks that every ✅ below has such a test.

## Status

✅ available and tested · 🕓 planned (roadmap step) · — not offered, on purpose

The TUI is deprecated and not listed; it will be removed (see the
[roadmap](design.md#92-steps)).

| Story | CLI | Web |
|---|---|---|
| [US-01](#us-01-create-a-trip) Create a trip | ✅ | 🕓 6.1 |
| [US-02](#us-02-see-all-trips) See all trips | ✅ | 🕓 6.1 |
| [US-03](#us-03-open-a-trip) Open a trip | ✅ | 🕓 6.2 |
| [US-04](#us-04-edit-a-trip) Edit a trip | ✅ | 🕓 6.2 |
| [US-05](#us-05-delete-a-trip) Delete a trip | ✅ | 🕓 6.1 |
| [US-06](#us-06-add-a-member) Add a member | ✅ | 🕓 6.2 |
| [US-07](#us-07-see-the-members-and-total-portions) See the members and total portions | ✅ | 🕓 6.2 |
| [US-08](#us-08-edit-a-member) Edit a member | ✅ | 🕓 6.2 |
| [US-09](#us-09-remove-a-member) Remove a member | ✅ | 🕓 6.2 |
| [US-10](#us-10-add-a-meal) Add a meal | ✅ | 🕓 6.3 |
| [US-11](#us-11-see-the-meals-and-their-ingredients) See the meals and their ingredients | ✅ | 🕓 6.3 |
| [US-12](#us-12-rename-a-meal) Rename a meal | ✅ | 🕓 6.3 |
| [US-13](#us-13-remove-a-meal) Remove a meal | ✅ | 🕓 6.3 |
| [US-14](#us-14-add-an-ingredient) Add an ingredient | ✅ | 🕓 6.3 |
| [US-15](#us-15-edit-an-ingredient) Edit an ingredient | ✅ | 🕓 6.3 |
| [US-16](#us-16-remove-an-ingredient) Remove an ingredient | ✅ | 🕓 6.3 |
| [US-17](#us-17-get-the-shopping-list) Get the shopping list | ✅ | 🕓 6.4 |
| [US-18](#us-18-see-who-has-which-dietary-restriction) See who has which dietary restriction | ✅ | 🕓 6.4 |
| [US-19](#us-19-move-around-a-trip) Move around a trip | — | 🕓 6.2 |
| [US-20](#us-20-know-when-the-backend-is-not-running) Know when the backend is not running | ✅ | — |
| [US-21](#us-21-use-the-data-in-scripts) Use the data in scripts | ✅ | — |

US-19 is about navigation, which only the web UI has. US-20 and US-21 are
command-line concerns: the web UI is served by the backend itself, and
scripts use the command line.

## Trips

### US-01 Create a trip

As the organizer, I want to create a trip with a name and, optionally, its
first and last day, so that I can start planning it.

- The name is required (1–200 characters, surrounding spaces removed, no line
  breaks or tabs).
- Start and end date are optional; the end date can't be before the start date.
- Invalid input is explained and nothing is created.
- The new trip appears in the list of trips.

### US-02 See all trips

As the organizer, I want to see all my trips with their dates, so that I can
pick the one I'm working on.

- Trips are listed oldest first, with start and end date where set.
- Without any trips, I'm told how to create one.

### US-03 Open a trip

As the organizer, I want to open a trip and see its name, dates, members,
meals and shopping list, so that I have everything about it in one place.

### US-04 Edit a trip

As the organizer, I want to rename a trip and change or remove its dates, so
that it stays accurate when plans change.

- The same rules as when creating it apply, for the combination of old and new
  values.
- Removing a date is possible without retyping the other one.

### US-05 Delete a trip

As the organizer, I want to delete a trip I no longer need, after confirming,
so that my list stays tidy and nothing is deleted by accident.

- Its members, meals and ingredients are deleted with it.
- Without confirmation, nothing is deleted.

## Members

### US-06 Add a member

As the organizer, I want to add the people coming on a trip, each with how
much they eat and their dietary restrictions, so that the amounts fit the
group.

- The name is required and unique within the trip, ignoring case ("Anna" and
  "anna" are the same member).
- The [portion factor](glossary.md#portion-factor) is optional (default 1),
  between 0.01 and 10.
- [Dietary restrictions](glossary.md#dietary-restriction) are optional labels;
  they are stored lowercase, without duplicates.

### US-07 See the members and total portions

As the organizer, I want to see who is coming, with their portion factors and
dietary restrictions, and the [total portions](glossary.md#total-portions), so
that I know how much food to plan for.

### US-08 Edit a member

As the organizer, I want to change a member's name, portion factor or dietary
restrictions, so that changes in the group are reflected.

- The same rules as when adding apply; restrictions can be removed entirely.

### US-09 Remove a member

As the organizer, I want to remove a member who no longer comes, after
confirming, so that the amounts are only for the people who come.

## Meals

### US-10 Add a meal

As the organizer, I want to add the meals of a trip by name, so that I can
plan what to cook.

### US-11 See the meals and their ingredients

As the organizer, I want to see all meals of a trip with their ingredients and
amounts per person, so that I can review the meal plan.

### US-12 Rename a meal

As the organizer, I want to rename a meal, so that the plan says what I
actually cook.

### US-13 Remove a meal

As the organizer, I want to remove a meal with its ingredients, after
confirming, so that dropped meals don't end up on the shopping list.

### US-14 Add an ingredient

As the organizer, I want to add ingredients to a meal with an amount per
person and a [unit](glossary.md#unit), so that the shopping list can be
calculated.

- The amount is between 0.001 and 100,000; the unit is one of `g`, `kg`,
  `ml`, `l`, `pcs`.
- Invalid input is explained and nothing is added.

### US-15 Edit an ingredient

As the organizer, I want to change an ingredient's name, amount or unit, so
that I can correct the recipe.

### US-16 Remove an ingredient

As the organizer, I want to remove an ingredient from a meal, after
confirming, so that it is no longer bought.

## Shopping list

### US-17 Get the shopping list

As the organizer, I want a shopping list for the whole trip, so that I know
what to buy.

- Amounts are per person × the trip's total portions, summed over all meals.
- Ingredients with the same name (ignoring case and extra spaces) and the
  same kind of unit (weight, volume, pieces) are one line.
- Amounts are rounded up, to whole grams, millilitres and pieces; from 1000 g
  or ml on they are shown in kg or l.
- Lines are sorted by name. Without members, there is nothing to buy, and I'm
  told why.

### US-18 See who has which dietary restriction

As the organizer, I want to see which members have which dietary
restrictions next to the shopping list, so that I can buy for them.

## Using tripkit

### US-19 Move around a trip

As the organizer, I want to get from the list of trips to a trip, and between
its members, meals and shopping list and back, in any order, so that I never
get stuck or lose my place.

- Every page can be reached from the trip list, and the trip list from every
  page.
- After adding, changing or removing something, I'm back where I was, and the
  change is visible.
- The browser's back button and reloading a page work as expected.

### US-20 Know when the backend is not running

As the organizer, I want to be told clearly when the backend isn't running
and how to start it, so that I'm not left with a cryptic error.

### US-21 Use the data in scripts

As the organizer, I want trips, members, meals and the shopping list as JSON,
so that I can use them in my own scripts.
