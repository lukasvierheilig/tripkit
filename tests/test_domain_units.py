import pytest

from tripkit.domain.units import Unit


@pytest.mark.parametrize(
    ("unit", "base_unit"),
    [
        (Unit.G, Unit.G),
        (Unit.KG, Unit.G),
        (Unit.ML, Unit.ML),
        (Unit.L, Unit.ML),
        (Unit.PCS, Unit.PCS),
    ],
)
def test_base_unit(unit: Unit, base_unit: Unit) -> None:
    assert unit.base_unit is base_unit


@pytest.mark.parametrize(
    ("unit", "amount", "expected"),
    [
        (Unit.G, 250, 250),
        (Unit.KG, 1.5, 1500),
        (Unit.ML, 330, 330),
        (Unit.L, 0.5, 500),
        (Unit.PCS, 3, 3),
    ],
)
def test_to_base(unit: Unit, amount: float, expected: float) -> None:
    assert unit.to_base(amount) == expected
