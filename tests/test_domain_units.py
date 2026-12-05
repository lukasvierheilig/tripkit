import pytest

from tripkit.domain.units import Dimension, Unit


@pytest.mark.parametrize(
    ("unit", "dimension", "base_unit"),
    [
        (Unit.G, Dimension.WEIGHT, Unit.G),
        (Unit.KG, Dimension.WEIGHT, Unit.G),
        (Unit.ML, Dimension.VOLUME, Unit.ML),
        (Unit.L, Dimension.VOLUME, Unit.ML),
        (Unit.PCS, Dimension.COUNT, Unit.PCS),
    ],
)
def test_dimension_and_base_unit(unit: Unit, dimension: Dimension, base_unit: Unit) -> None:
    assert unit.dimension is dimension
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
