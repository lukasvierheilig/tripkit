# User guide

## Install

tripkit needs [uv](https://docs.astral.sh/uv/). Install the latest release as a
tool:

```sh
uv tool install git+https://github.com/lukasvierheilig/tripkit@v0.2.0
```

This provides two commands: `tripkit-server` (the backend) and `tripkit` (the
command line, including the terminal UI `tripkit tui`).

## Start the backend

The command line needs the backend to be running. Start it in its own
terminal and keep it open:

```sh
tripkit-server
```

Check from another terminal that the command line can reach it:

```console
$ tripkit status
Backend is up.
```

Your data is stored in `~/.local/share/tripkit/tripkit.db`.

## Plan a trip

### 1. Create the trip

```console
$ tripkit trip create "Summer camp" --start 2027-07-01 --end 2027-07-05
Created trip 1: Summer camp
```

Dates are optional and use the `YYYY-MM-DD` format.

### 2. Add the members

```sh
tripkit member add Anna  --trip 1 --portion 0.5 -r vegetarian
tripkit member add Ben   --trip 1 --portion 1.5
tripkit member add Carla --trip 1 -r vegetarian -r gluten-free
tripkit member add Dan   --trip 1
```

- `--portion` is how much someone eats compared to an average adult
  (default `1`). The shopping list is scaled by the sum of all portion
  factors.
- `-r` / `--restriction` adds a dietary restriction; repeat it for several.
  Restrictions are listed with the shopping list but don't change amounts.
- Names must be unique within a trip, ignoring case.

### 3. Plan the meals

Add a meal, then its ingredients with the amount **per person**:

```sh
tripkit meal add "Pasta bolognese" --trip 1
tripkit ingredient add pasta 125 g --meal 1
tripkit ingredient add "minced meat" 100 g --meal 1
tripkit ingredient add tomatoes 2 pcs --meal 1
```

Units are `g`, `kg`, `ml`, `l` and `pcs`. See what you planned with
`tripkit meal list --trip 1` and `tripkit meal show 1`.

### 4. Get the shopping list

```sh
tripkit shopping-list --trip 1
```

How the amounts are calculated:

- Each amount per person is multiplied by the trip's total portions.
- The same ingredient in several meals becomes one line — names are matched
  ignoring case and extra spaces, `g`/`kg` and `ml`/`l` are converted.
  Weight, volume and pieces are never mixed.
- Amounts are always rounded **up**: to whole pieces, grams and millilitres.
  From 1000 g or ml on, they are shown in `kg` or `l`.

## Change and remove things

Every kind of object has `show`, `update` and a way to remove it:

| Object | Commands |
|---|---|
| Trip | `tripkit trip list / show / update / delete` |
| Member | `tripkit member list / show / update / remove` |
| Meal | `tripkit meal list / show / update / remove` |
| Ingredient | `tripkit ingredient update / remove` (IDs via `tripkit meal show`) |

Deleting asks for confirmation; `--force` skips the question. Deleting a trip
also deletes its members, meals and ingredients.

Every command explains itself with `-h`, including examples:

```sh
tripkit member update -h
```

## Terminal UI (deprecated)

!!! warning "Deprecated"
    The terminal UI is no longer developed and will be removed in 0.3.0; a web
    UI replaces it. The command line stays.

`tripkit tui` opens a full-screen interface. It needs the backend too. So far
it covers trips, members and meals; the shopping list follows in the next
version.

The start screen lists the trips:

| Key | Action |
|---|---|
| `↑` `↓` | Move through the trips |
| `Enter` | Open the trip |
| `n` | Create a trip |
| `d` | Delete the trip (asks first) |

An open trip has three tabs; switch with `1`, `2` and `3`. In every tab, `e`
edits the trip (name and dates; empty a date to remove it) and `Escape` goes
back to the trip list.

**1 Members**, with the total portions above the list:

| Key | Action |
|---|---|
| `n` | Add a member |
| `Enter` | Edit the member |
| `d` | Remove the member (asks first) |

Dietary restrictions are entered comma-separated, e.g. `vegetarian, gluten-free`.

**2 Meals**: the meals on the left, the selected meal's ingredients on the
right. `Tab` switches between the two lists; the keys act on the list that
has the focus:

| Key | Meals list | Ingredients list |
|---|---|---|
| `n` | Add a meal | Add an ingredient to the selected meal |
| `Enter` | Rename the meal | Edit the ingredient |
| `d` | Remove the meal and its ingredients (asks first) | Remove the ingredient (asks first) |

Ingredient amounts are per person, in `g`, `kg`, `ml`, `l` or `pcs`.

Everywhere: `r` reloads (e.g. after changes made with the command line), `?`
shows the keys of the current screen, `Escape` closes a dialog, `q` quits.

If the backend isn't running, the TUI says so and offers to retry once it is.

## Output for scripts

Commands that show data accept `--json`:

```sh
tripkit shopping-list --trip 1 --json
```

Data goes to standard output, messages and errors to standard error. The exit
code is `0` on success, `1` when something went wrong and `2` for invalid
usage.

## Configuration

| Environment variable | Default | Used by |
|---|---|---|
| `TRIPKIT_DB` | `~/.local/share/tripkit/tripkit.db` | backend |
| `TRIPKIT_HOST` | `127.0.0.1` | backend |
| `TRIPKIT_PORT` | `8000` | backend |
| `TRIPKIT_API_URL` | `http://127.0.0.1:8000` | command line, TUI |

## Troubleshooting

**`Error: can't reach the tripkit backend`** — the backend isn't running, or
runs somewhere else. Start it with `tripkit-server`, or point the command line
to it with `TRIPKIT_API_URL`.
