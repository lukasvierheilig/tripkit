from collections.abc import Callable

from fastapi.testclient import TestClient

from tripkit.domain.units import Unit
from tripkit.models import Meal, Member, Trip

CreateTrip = Callable[..., Trip]
CreateMember = Callable[..., Member]
CreateMeal = Callable[..., Meal]


def test_combines_meals_and_scales_to_members(
    api: TestClient, create_trip: CreateTrip, create_member: CreateMember, create_meal: CreateMeal
) -> None:
    trip = create_trip()
    create_member(trip=trip, name="Anna", portion_factor=0.5, dietary_restrictions=["vegetarian"])
    create_member(trip=trip, name="Ben", portion_factor=1.5)
    create_member(trip=trip, name="Carla", dietary_restrictions=["vegetarian", "gluten-free"])
    create_meal(trip=trip, ingredients=[("Pasta", 125, Unit.G), ("tomatoes", 2, Unit.PCS)])
    create_meal(trip=trip, ingredients=[("pasta", 0.2, Unit.KG), ("eggs", 0.5, Unit.PCS)])
    create_meal(ingredients=[("rice", 100, Unit.G)])  # another trip: not included

    response = api.get(f"/trips/{trip.id}/shopping-list")

    assert response.status_code == 200
    assert response.json() == {
        "trip_id": trip.id,
        "total_portions": 3.0,
        "items": [
            {"name": "eggs", "amount": 2, "unit": "pcs"},  # 1.5 rounded up
            {"name": "Pasta", "amount": 975, "unit": "g"},  # (125 g + 200 g) * 3, below 1 kg
            {"name": "tomatoes", "amount": 6, "unit": "pcs"},
        ],
        "dietary_restrictions": {"gluten-free": ["Carla"], "vegetarian": ["Anna", "Carla"]},
    }


def test_trip_without_members_has_nothing_to_buy(
    api: TestClient, create_trip: CreateTrip, create_meal: CreateMeal
) -> None:
    trip = create_trip()
    create_meal(trip=trip, ingredients=[("pasta", 125, Unit.G)])

    shopping_list = api.get(f"/trips/{trip.id}/shopping-list").json()

    assert shopping_list["total_portions"] == 0
    assert shopping_list["items"] == []


def test_trip_without_meals(
    api: TestClient, create_trip: CreateTrip, create_member: CreateMember
) -> None:
    trip = create_trip()
    create_member(trip=trip)

    shopping_list = api.get(f"/trips/{trip.id}/shopping-list").json()

    assert shopping_list["total_portions"] == 1.0
    assert shopping_list["items"] == []
    assert shopping_list["dietary_restrictions"] == {}


def test_reflects_changes(
    api: TestClient, create_trip: CreateTrip, create_member: CreateMember
) -> None:
    trip = create_trip()
    anna = create_member(trip=trip)
    meal = api.post(f"/trips/{trip.id}/meals", json={"name": "Dinner"}).json()
    api.post(f"/meals/{meal['id']}/ingredients", json={"name": "rice", "amount": 100, "unit": "g"})

    api.patch(f"/members/{anna.id}", json={"portion_factor": 2})
    api.post(f"/meals/{meal['id']}/ingredients", json={"name": "rice", "amount": 50, "unit": "g"})

    items = api.get(f"/trips/{trip.id}/shopping-list").json()["items"]
    assert items == [{"name": "rice", "amount": 300, "unit": "g"}]


def test_unknown_trip_is_404(api: TestClient) -> None:
    response = api.get("/trips/999/shopping-list")

    assert response.status_code == 404
    assert response.json() == {"detail": "Trip 999 not found."}
