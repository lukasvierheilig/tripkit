from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, insert, select
from sqlalchemy.orm import Session

from tripkit.domain.units import Unit
from tripkit.models import Ingredient, Meal, Trip

CreateTrip = Callable[..., Trip]
CreateMeal = Callable[..., Meal]
CreateIngredient = Callable[..., Ingredient]


def count(session: Session, model: type) -> int:
    return session.scalar(select(func.count()).select_from(model)) or 0


class TestAddMeal:
    def test_with_ingredients(self, api: TestClient, create_trip: CreateTrip) -> None:
        trip = create_trip()

        response = api.post(
            f"/trips/{trip.id}/meals",
            json={
                "name": "Pasta bolognese",
                "ingredients": [
                    {"name": "pasta", "amount": 125, "unit": "g"},
                    {"name": "tomatoes", "amount": 2, "unit": "pcs"},
                ],
            },
        )

        assert response.status_code == 201
        meal = response.json()
        assert meal["trip_id"] == trip.id
        assert meal["name"] == "Pasta bolognese"
        assert [(i["name"], i["amount"], i["unit"]) for i in meal["ingredients"]] == [
            ("pasta", 125, "g"),
            ("tomatoes", 2, "pcs"),
        ]
        assert api.get(f"/meals/{meal['id']}").json() == meal

    def test_ingredients_are_optional(self, api: TestClient, create_trip: CreateTrip) -> None:
        trip = create_trip()

        response = api.post(f"/trips/{trip.id}/meals", json={"name": "Breakfast"})

        assert response.status_code == 201
        assert response.json()["ingredients"] == []

    @pytest.mark.parametrize(
        "payload",
        [
            {},
            {"name": " "},
            {"name": "Meal", "ingredients": [{"name": "pasta", "amount": 0, "unit": "g"}]},
            {"name": "Meal", "ingredients": [{"name": "pasta", "amount": 1, "unit": "cups"}]},
            {"name": "Meal", "ingredients": [{"name": "", "amount": 1, "unit": "g"}]},
        ],
        ids=["missing name", "blank name", "zero amount", "unknown unit", "blank ingredient"],
    )
    def test_rejects_invalid_input(
        self, api: TestClient, create_trip: CreateTrip, payload: dict[str, object]
    ) -> None:
        trip = create_trip()

        assert api.post(f"/trips/{trip.id}/meals", json=payload).status_code == 422

    def test_unknown_trip_is_404(self, api: TestClient) -> None:
        assert api.post("/trips/999/meals", json={"name": "Meal"}).status_code == 404


class TestListMeals:
    def test_lists_only_the_meals_of_the_trip(
        self, api: TestClient, create_trip: CreateTrip, create_meal: CreateMeal
    ) -> None:
        trip = create_trip()
        create_meal(trip=trip, name="Breakfast", ingredients=[("eggs", 2, Unit.PCS)])
        create_meal(trip=trip, name="Dinner")
        create_meal(name="Other trip's meal")

        meals = api.get(f"/trips/{trip.id}/meals").json()

        assert [meal["name"] for meal in meals] == ["Breakfast", "Dinner"]
        assert meals[0]["ingredients"][0]["name"] == "eggs"

    def test_reflects_changes_made_through_the_api(
        self, api: TestClient, create_trip: CreateTrip
    ) -> None:
        trip = create_trip()
        assert api.get(f"/trips/{trip.id}/meals").json() == []

        meal = api.post(f"/trips/{trip.id}/meals", json={"name": "Dinner"}).json()
        assert [m["id"] for m in api.get(f"/trips/{trip.id}/meals").json()] == [meal["id"]]

        api.delete(f"/meals/{meal['id']}")
        assert api.get(f"/trips/{trip.id}/meals").json() == []

    def test_unknown_trip_is_404(self, api: TestClient) -> None:
        assert api.get("/trips/999/meals").status_code == 404


class TestShowMeal:
    def test_shows_the_meal_with_its_ingredients(
        self, api: TestClient, create_meal: CreateMeal
    ) -> None:
        meal = create_meal(name="Dinner", ingredients=[("pasta", 125, Unit.G)])

        shown = api.get(f"/meals/{meal.id}").json()

        assert shown["name"] == "Dinner"
        assert [i["name"] for i in shown["ingredients"]] == ["pasta"]

    def test_unknown_meal_is_404(self, api: TestClient) -> None:
        assert api.get("/meals/999").status_code == 404


class TestUpdateMeal:
    def test_renames(self, api: TestClient, create_meal: CreateMeal) -> None:
        meal = create_meal(name="Old", ingredients=[("pasta", 125, Unit.G)])

        response = api.patch(f"/meals/{meal.id}", json={"name": "New"})

        assert response.status_code == 200
        assert response.json()["name"] == "New"
        assert len(response.json()["ingredients"]) == 1

    def test_rejects_null_name(self, api: TestClient, create_meal: CreateMeal) -> None:
        meal = create_meal()

        assert api.patch(f"/meals/{meal.id}", json={"name": None}).status_code == 422

    def test_unknown_meal_is_404(self, api: TestClient) -> None:
        assert api.patch("/meals/999", json={"name": "X"}).status_code == 404


class TestRemoveMeal:
    def test_removes_meal_and_its_ingredients(
        self, api: TestClient, db_session: Session, create_meal: CreateMeal
    ) -> None:
        meal = create_meal(ingredients=[("pasta", 125, Unit.G), ("salt", 1, Unit.G)])
        other = create_meal(ingredients=[("rice", 100, Unit.G)])

        assert api.delete(f"/meals/{meal.id}").status_code == 204

        assert api.get(f"/meals/{meal.id}").status_code == 404
        assert db_session.scalars(select(Ingredient.name)).all() == ["rice"]
        assert api.get(f"/meals/{other.id}").status_code == 200

    def test_unknown_meal_is_404(self, api: TestClient) -> None:
        assert api.delete("/meals/999").status_code == 404


class TestAddIngredient:
    def test_adds_to_the_meal(self, api: TestClient, create_meal: CreateMeal) -> None:
        meal = create_meal()
        assert api.get(f"/meals/{meal.id}").json()["ingredients"] == []

        response = api.post(
            f"/meals/{meal.id}/ingredients", json={"name": "Pasta", "amount": 0.125, "unit": "kg"}
        )

        assert response.status_code == 201
        ingredient = response.json()
        assert ingredient == {
            "id": ingredient["id"],
            "meal_id": meal.id,
            "name": "Pasta",
            "amount": 0.125,
            "unit": "kg",
        }
        assert api.get(f"/meals/{meal.id}").json()["ingredients"] == [ingredient]
        assert api.get(f"/ingredients/{ingredient['id']}").json() == ingredient

    @pytest.mark.parametrize("unit", list(Unit))
    def test_accepts_every_unit(self, api: TestClient, create_meal: CreateMeal, unit: Unit) -> None:
        meal = create_meal()

        response = api.post(
            f"/meals/{meal.id}/ingredients", json={"name": "x", "amount": 1, "unit": unit.value}
        )

        assert response.status_code == 201

    @pytest.mark.parametrize(
        "payload",
        [
            {"name": "pasta", "amount": 125},
            {"name": "pasta", "amount": -1, "unit": "g"},
            {"name": "pasta", "amount": 1, "unit": "G"},
        ],
        ids=["missing unit", "negative amount", "unit is case-sensitive"],
    )
    def test_rejects_invalid_input(
        self, api: TestClient, create_meal: CreateMeal, payload: dict[str, object]
    ) -> None:
        meal = create_meal()

        assert api.post(f"/meals/{meal.id}/ingredients", json=payload).status_code == 422

    def test_unknown_meal_is_404(self, api: TestClient) -> None:
        payload = {"name": "pasta", "amount": 1, "unit": "g"}

        assert api.post("/meals/999/ingredients", json=payload).status_code == 404


class TestUpdateIngredient:
    def test_changes_only_the_fields_sent(
        self, api: TestClient, create_ingredient: CreateIngredient
    ) -> None:
        ingredient = create_ingredient(name="pasta", amount=125, unit=Unit.G)

        response = api.patch(f"/ingredients/{ingredient.id}", json={"amount": 0.15, "unit": "kg"})

        assert response.status_code == 200
        assert response.json()["name"] == "pasta"
        assert response.json()["amount"] == 0.15
        assert response.json()["unit"] == "kg"

    @pytest.mark.parametrize("payload", [{"name": None}, {"amount": None}, {"unit": None}])
    def test_rejects_null(
        self, api: TestClient, create_ingredient: CreateIngredient, payload: dict[str, object]
    ) -> None:
        ingredient = create_ingredient()

        assert api.patch(f"/ingredients/{ingredient.id}", json=payload).status_code == 422

    def test_unknown_ingredient_is_404(self, api: TestClient) -> None:
        response = api.patch("/ingredients/999", json={"amount": 1})

        assert response.status_code == 404
        assert response.json() == {"detail": "Ingredient 999 not found."}


class TestRemoveIngredient:
    def test_removes_it_from_the_meal(self, api: TestClient, create_meal: CreateMeal) -> None:
        meal = create_meal(ingredients=[("pasta", 125, Unit.G), ("salt", 1, Unit.G)])
        pasta_id = api.get(f"/meals/{meal.id}").json()["ingredients"][0]["id"]

        assert api.delete(f"/ingredients/{pasta_id}").status_code == 204

        names = [i["name"] for i in api.get(f"/meals/{meal.id}").json()["ingredients"]]
        assert names == ["salt"]

    def test_unknown_ingredient_is_404(self, api: TestClient) -> None:
        assert api.delete("/ingredients/999").status_code == 404


def test_deleting_a_trip_deletes_its_meals_and_ingredients(
    api: TestClient, db_session: Session, create_trip: CreateTrip, create_meal: CreateMeal
) -> None:
    trip = create_trip()
    create_meal(trip=trip, ingredients=[("pasta", 125, Unit.G)])
    create_meal(trip=trip, ingredients=[("eggs", 2, Unit.PCS)])

    api.delete(f"/trips/{trip.id}")

    assert count(db_session, Meal) == 0
    assert count(db_session, Ingredient) == 0


def test_database_rejects_unknown_units(db_session: Session, create_meal: CreateMeal) -> None:
    """The CHECK constraint protects the data even when the API is bypassed."""
    from sqlalchemy.exc import IntegrityError

    meal = create_meal()

    with pytest.raises(IntegrityError):
        db_session.execute(
            insert(Ingredient).values(meal_id=meal.id, name="x", amount=1, unit="cups")
        )
