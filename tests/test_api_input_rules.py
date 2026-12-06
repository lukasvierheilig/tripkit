"""Edge cases of the input rules: control characters, number limits, huge IDs."""

from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient

from tripkit.models import Meal, Trip

CONTROL = "can't contain line breaks, tabs or other control characters"


@pytest.mark.parametrize("name", ["line1\nline2", "tab\there", "bell\x07"])
def test_names_and_labels_cant_contain_control_characters(
    api: TestClient, create_meal: Callable[..., Meal], name: str
) -> None:
    meal = create_meal()
    requests = [
        ("/trips", {"name": name}),
        (f"/trips/{meal.trip_id}/members", {"name": name}),
        (f"/trips/{meal.trip_id}/members", {"name": "Anna", "dietary_restrictions": [name]}),
        (f"/trips/{meal.trip_id}/meals", {"name": name}),
        (f"/meals/{meal.id}/ingredients", {"name": name, "amount": 1, "unit": "g"}),
    ]
    for path, payload in requests:
        response = api.post(path, json=payload)
        assert response.status_code == 422, path
        assert CONTROL in response.json()["detail"][0]["msg"], path


def test_other_characters_are_fine(api: TestClient) -> None:
    response = api.post("/trips", json={"name": "🏕️ Zeltlager Ü-30 [bold]"})
    assert response.status_code == 201
    assert response.json()["name"] == "🏕️ Zeltlager Ü-30 [bold]"


@pytest.mark.parametrize(
    ("portion_factor", "status_code"),
    [(0.009, 422), (0.01, 201), (10, 201), (10.001, 422)],
)
def test_portion_factor_limits(
    api: TestClient, create_trip: Callable[..., Trip], portion_factor: float, status_code: int
) -> None:
    trip = create_trip()
    payload = {"name": "Anna", "portion_factor": portion_factor}

    assert api.post(f"/trips/{trip.id}/members", json=payload).status_code == status_code


@pytest.mark.parametrize(
    ("amount", "status_code"),
    [(0.0009, 422), (0.001, 201), (100_000, 201), (100_001, 422)],
)
def test_amount_limits(
    api: TestClient, create_meal: Callable[..., Meal], amount: float, status_code: int
) -> None:
    meal = create_meal()
    payload = {"name": "rice", "amount": amount, "unit": "kg"}

    assert api.post(f"/meals/{meal.id}/ingredients", json=payload).status_code == status_code


@pytest.mark.parametrize("path", ["trips", "members", "meals", "ingredients"])
@pytest.mark.parametrize("id_", [0, 2**63, 10**30])
def test_ids_outside_the_database_range_are_not_found(api: TestClient, path: str, id_: int) -> None:
    assert api.get(f"/{path}/{id_}").status_code == 404
    assert api.delete(f"/{path}/{id_}").status_code == 404
