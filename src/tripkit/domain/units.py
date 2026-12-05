"""Units for ingredient amounts (see docs/glossary.md)."""

from enum import StrEnum


class Unit(StrEnum):
    """The fixed set of units. Conversion only within weight and within volume."""

    G = "g"
    KG = "kg"
    ML = "ml"
    L = "l"
    PCS = "pcs"
