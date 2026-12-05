"""Shopping list calculation: plain unit tests, no database or API involved."""

import pytest

from tripkit.domain.shopping import (
    IngredientAmount,
    ShoppingListItem,
    build_shopping_list,
    normalize_name,
    restrictions_overview,
    total_portions,
)
from tripkit.domain.units import Unit


def ingredient(name: str, amount: float, unit: Unit) -> IngredientAmount:
    return IngredientAmount(name=name, amount=amount, unit=unit)


def item(name: str, amount: float, unit: Unit) -> ShoppingListItem:
    return ShoppingListItem(name=name, amount=amount, unit=unit)


class TestTotalPortions:
    def test_sums_portion_factors(self) -> None:
        assert total_portions([1.0, 0.5, 1.5]) == 3.0

    def test_no_members_means_no_portions(self) -> None:
        assert total_portions([]) == 0

    def test_has_no_float_noise(self) -> None:
        assert total_portions([0.1, 0.1, 0.1]) == 0.3  # plain sum() gives 0.30000000000000004


@pytest.mark.parametrize(
    ("name", "expected"),
    [("Pasta", "pasta"), ("  olive   OIL ", "olive oil"), ("Crème fraîche", "crème fraîche")],
)
def test_normalize_name(name: str, expected: str) -> None:
    assert normalize_name(name) == expected


class TestScaling:
    def test_multiplies_per_person_amounts_by_total_portions(self) -> None:
        shopping_list = build_shopping_list([ingredient("pasta", 125, Unit.G)], portions=4)

        assert shopping_list == [item("pasta", 500, Unit.G)]

    def test_fractional_portions(self) -> None:
        shopping_list = build_shopping_list([ingredient("rice", 100, Unit.G)], portions=2.5)

        assert shopping_list == [item("rice", 250, Unit.G)]

    @pytest.mark.parametrize("portions", [0, -1])
    def test_no_portions_means_nothing_to_buy(self, portions: float) -> None:
        assert build_shopping_list([ingredient("pasta", 125, Unit.G)], portions) == []

    def test_no_ingredients_means_nothing_to_buy(self) -> None:
        assert build_shopping_list([], portions=4) == []


class TestCombining:
    def test_same_name_across_meals_is_one_item(self) -> None:
        shopping_list = build_shopping_list(
            [ingredient("pasta", 125, Unit.G), ingredient("pasta", 100, Unit.G)], portions=2
        )

        assert shopping_list == [item("pasta", 450, Unit.G)]

    def test_matching_ignores_case_and_extra_whitespace(self) -> None:
        shopping_list = build_shopping_list(
            [
                ingredient(" Olive  oil", 10, Unit.ML),
                ingredient("olive oil", 10, Unit.ML),
                ingredient("OLIVE OIL ", 10, Unit.ML),
            ],
            portions=1,
        )

        assert shopping_list == [item("Olive oil", 30, Unit.ML)]  # first spelling, tidied

    def test_converts_within_weight(self) -> None:
        shopping_list = build_shopping_list(
            [ingredient("flour", 0.1, Unit.KG), ingredient("flour", 50, Unit.G)], portions=1
        )

        assert shopping_list == [item("flour", 150, Unit.G)]

    def test_converts_within_volume(self) -> None:
        shopping_list = build_shopping_list(
            [ingredient("milk", 0.25, Unit.L), ingredient("milk", 50, Unit.ML)], portions=2
        )

        assert shopping_list == [item("milk", 600, Unit.ML)]

    def test_never_mixes_dimensions(self) -> None:
        shopping_list = build_shopping_list(
            [
                ingredient("milk", 200, Unit.ML),
                ingredient("milk", 1, Unit.PCS),
                ingredient("milk", 100, Unit.G),
            ],
            portions=1,
        )

        assert shopping_list == [
            item("milk", 1, Unit.PCS),
            item("milk", 200, Unit.ML),
            item("milk", 100, Unit.G),
        ]

    def test_different_names_stay_separate_and_are_sorted(self) -> None:
        shopping_list = build_shopping_list(
            [
                ingredient("tomatoes", 2, Unit.PCS),
                ingredient("Basil", 5, Unit.G),
                ingredient("pasta", 125, Unit.G),
            ],
            portions=1,
        )

        assert [entry.name for entry in shopping_list] == ["Basil", "pasta", "tomatoes"]


class TestRounding:
    def test_pieces_are_rounded_up(self) -> None:
        shopping_list = build_shopping_list([ingredient("eggs", 1, Unit.PCS)], portions=2.5)

        assert shopping_list == [item("eggs", 3, Unit.PCS)]

    def test_grams_are_rounded_up_to_whole_grams(self) -> None:
        shopping_list = build_shopping_list([ingredient("salt", 2.5, Unit.G)], portions=3)

        assert shopping_list == [item("salt", 8, Unit.G)]  # 7.5 g

    def test_float_noise_does_not_round_up(self) -> None:
        # (0.2 g + 0.4 g) * 5 = 3.0000000000000004 in floating point; must stay 3 g, not 4 g.
        shopping_list = build_shopping_list(
            [ingredient("salt", 0.2, Unit.G), ingredient("salt", 0.4, Unit.G)], portions=5
        )

        assert shopping_list == [item("salt", 3, Unit.G)]


class TestReadableUnits:
    @pytest.mark.parametrize(
        ("per_person", "portions", "expected"),
        [
            (ingredient("pasta", 300, Unit.G), 4, item("pasta", 1.2, Unit.KG)),
            (ingredient("pasta", 250, Unit.G), 4, item("pasta", 1, Unit.KG)),
            (ingredient("pasta", 333, Unit.G), 3, item("pasta", 999, Unit.G)),
            (ingredient("flour", 0.4115, Unit.KG), 3, item("flour", 1.235, Unit.KG)),
            (ingredient("water", 1.5, Unit.L), 2, item("water", 3, Unit.L)),
            (ingredient("water", 0.2, Unit.L), 4, item("water", 800, Unit.ML)),
            (ingredient("eggs", 400, Unit.PCS), 3, item("eggs", 1200, Unit.PCS)),
        ],
        ids=[
            "1200 g -> 1.2 kg",
            "exactly 1000 g -> 1 kg",
            "999 g stays g",
            "kg keeps gram precision",
            "volume in l",
            "small volume stays ml",
            "pieces are never converted",
        ],
    )
    def test_large_amounts_use_kg_and_l(
        self, per_person: IngredientAmount, portions: float, expected: ShoppingListItem
    ) -> None:
        assert build_shopping_list([per_person], portions) == [expected]


def test_realistic_trip() -> None:
    """Pasta and breakfast for 4 members with portion factors 1, 1, 0.5 and 1.5."""
    portions = total_portions([1.0, 1.0, 0.5, 1.5])
    pasta_bolognese = [
        ingredient("Pasta", 125, Unit.G),
        ingredient("minced meat", 100, Unit.G),
        ingredient("tomatoes", 2, Unit.PCS),
        ingredient("olive oil", 10, Unit.ML),
    ]
    breakfast = [
        ingredient("oats", 0.08, Unit.KG),
        ingredient("milk", 0.2, Unit.L),
        ingredient("eggs", 1.5, Unit.PCS),
    ]
    pasta_pesto = [ingredient("pasta", 150, Unit.G), ingredient("Olive Oil", 15, Unit.ML)]

    shopping_list = build_shopping_list(pasta_bolognese + breakfast + pasta_pesto, portions)

    assert portions == 4
    assert shopping_list == [
        item("eggs", 6, Unit.PCS),
        item("milk", 800, Unit.ML),
        item("minced meat", 400, Unit.G),
        item("oats", 320, Unit.G),
        item("olive oil", 100, Unit.ML),
        item("Pasta", 1.1, Unit.KG),
        item("tomatoes", 8, Unit.PCS),
    ]


class TestRestrictionsOverview:
    def test_groups_members_by_label(self) -> None:
        overview = restrictions_overview(
            [
                ("Anna", ["vegetarian", "gluten-free"]),
                ("Ben", []),
                ("Carla", ["vegetarian"]),
            ]
        )

        assert overview == {"gluten-free": ["Anna"], "vegetarian": ["Anna", "Carla"]}
        assert list(overview) == ["gluten-free", "vegetarian"]  # sorted labels

    def test_no_restrictions(self) -> None:
        assert restrictions_overview([("Anna", []), ("Ben", [])]) == {}
        assert restrictions_overview([]) == {}
