"""Units for ingredient amounts (see docs/glossary.md)."""

from enum import StrEnum


class Dimension(StrEnum):
    """What a unit measures. Amounts are only converted within one dimension."""

    WEIGHT = "weight"
    VOLUME = "volume"
    COUNT = "count"

    @property
    def base_unit(self) -> Unit:
        """The smallest unit of this dimension: g, ml or pcs."""
        return _BASE_UNITS[self]


class Unit(StrEnum):
    """The fixed set of units. Conversion only within weight and within volume."""

    G = "g"
    KG = "kg"
    ML = "ml"
    L = "l"
    PCS = "pcs"

    @property
    def dimension(self) -> Dimension:
        return _DIMENSIONS[self]

    @property
    def base_unit(self) -> Unit:
        """The smallest unit of the same dimension: g, ml or pcs."""
        return self.dimension.base_unit

    def to_base(self, amount: float) -> float:
        """Convert an amount in this unit to the base unit, e.g. 1.5 kg → 1500 g."""
        return amount * _FACTORS[self]


_DIMENSIONS = {
    Unit.G: Dimension.WEIGHT,
    Unit.KG: Dimension.WEIGHT,
    Unit.ML: Dimension.VOLUME,
    Unit.L: Dimension.VOLUME,
    Unit.PCS: Dimension.COUNT,
}
_BASE_UNITS = {Dimension.WEIGHT: Unit.G, Dimension.VOLUME: Unit.ML, Dimension.COUNT: Unit.PCS}
_FACTORS = {Unit.G: 1, Unit.KG: 1000, Unit.ML: 1, Unit.L: 1000, Unit.PCS: 1}
