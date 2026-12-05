"""Units for ingredient amounts (see docs/glossary.md)."""

from enum import StrEnum


class Unit(StrEnum):
    """The fixed set of units. Amounts convert only to their base unit (g, ml, pcs),
    so weight, volume and count are never mixed."""

    G = "g"
    KG = "kg"
    ML = "ml"
    L = "l"
    PCS = "pcs"

    @property
    def base_unit(self) -> Unit:
        """The smallest unit of the same kind: g, ml or pcs."""
        return _BASE[self][0]

    def to_base(self, amount: float) -> float:
        """Convert an amount in this unit to the base unit, e.g. 1.5 kg → 1500 g."""
        return amount * _BASE[self][1]


_BASE = {
    Unit.G: (Unit.G, 1),
    Unit.KG: (Unit.G, 1000),
    Unit.ML: (Unit.ML, 1),
    Unit.L: (Unit.ML, 1000),
    Unit.PCS: (Unit.PCS, 1),
}
