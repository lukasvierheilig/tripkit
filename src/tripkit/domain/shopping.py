"""Shopping list calculation — the core of food planning.

Rules (see "Shopping list rules" in docs/design.md):

- Each ingredient amount is per person; it is multiplied by the trip's total
  portions (the sum of all members' portion factors).
- Ingredients with the same name (case-insensitive, extra whitespace ignored)
  and the same dimension (weight, volume, count) become one item. Weight and
  volume are never mixed, so "milk 200 ml" and "milk 1 pcs" stay separate.
- Amounts are always rounded **up**, so there is never too little:
  to whole grams/millilitres and to whole pieces.
- Weights and volumes of 1000 g/ml or more are shown in kg/l (1200 g → 1.2 kg).
- Items are sorted alphabetically by name.
"""

import math
from collections.abc import Iterable
from dataclasses import dataclass

from tripkit.domain.units import Dimension, Unit

# Float arithmetic can leave tiny errors (0.1 * 3 = 0.30000000000000004). They are
# removed before rounding up, so that e.g. exactly 300 g never becomes 301 g.
_PRECISION = 6
_LARGE_UNITS = {Unit.G: Unit.KG, Unit.ML: Unit.L}


@dataclass(frozen=True)
class IngredientAmount:
    """One ingredient of a meal: amount per person."""

    name: str
    amount: float
    unit: Unit


@dataclass(frozen=True)
class ShoppingListItem:
    """One line of the shopping list: the total amount to buy."""

    name: str
    amount: float
    unit: Unit


def total_portions(portion_factors: Iterable[float]) -> float:
    """Sum of the members' portion factors, without float noise (0.1 * 3 → 0.3)."""
    return round(math.fsum(portion_factors), _PRECISION)


def normalize_name(name: str) -> str:
    """The key used to match ingredients: lowercase, single spaces."""
    return " ".join(name.split()).casefold()


def build_shopping_list(
    ingredients: Iterable[IngredientAmount], portions: float
) -> list[ShoppingListItem]:
    """Combine all ingredients of a trip into what has to be bought.

    ``portions`` is the trip's total portions. With no portions (no members)
    there is nothing to buy and the list is empty.
    """
    if portions <= 0:
        return []

    # (normalized name, dimension) -> [display name, total in base unit]
    totals: dict[tuple[str, Dimension], tuple[str, float]] = {}
    for ingredient in ingredients:
        key = (normalize_name(ingredient.name), ingredient.unit.dimension)
        display_name, total = totals.get(key, (" ".join(ingredient.name.split()), 0.0))
        totals[key] = (display_name, total + ingredient.unit.to_base(ingredient.amount))

    items = [
        _item(display_name, total * portions, dimension)
        for (_, dimension), (display_name, total) in totals.items()
    ]
    return sorted(items, key=lambda item: (normalize_name(item.name), item.unit.dimension))


def _item(name: str, amount_in_base_unit: float, dimension: Dimension) -> ShoppingListItem:
    base_unit = dimension.base_unit
    amount = math.ceil(round(amount_in_base_unit, _PRECISION))

    large_unit = _LARGE_UNITS.get(base_unit)
    if large_unit is not None and amount >= 1000:
        return ShoppingListItem(name, amount / 1000, large_unit)
    return ShoppingListItem(name, amount, base_unit)


def restrictions_overview(
    members: Iterable[tuple[str, Iterable[str]]],
) -> dict[str, list[str]]:
    """Which members have which dietary restriction, e.g. ``{"vegan": ["Anna"]}``.

    ``members`` are ``(name, restrictions)`` pairs. Labels are sorted
    alphabetically; names keep the order in which the members were given.
    """
    overview: dict[str, list[str]] = {}
    for name, restrictions in members:
        for label in restrictions:
            overview.setdefault(label, []).append(name)
    return dict(sorted(overview.items()))
