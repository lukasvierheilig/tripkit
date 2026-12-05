from collections.abc import Callable
from datetime import date

import pytest
from fastapi.testclient import TestClient

from tripkit.models import Trip

CreateTrip = Callable[..., Trip]


class TestCreate:
    def test_returns_201_with_the_created_trip(self, api: TestClient) -> None:
        response = api.post(
            "/trips",
            json={"name": "Summer camp", "start_date": "2027-07-01", "end_date": "2027-07-05"},
        )

        assert response.status_code == 201
        trip = response.json()
        assert trip == {
            "id": trip["id"],
            "name": "Summer camp",
            "start_date": "2027-07-01",
            "end_date": "2027-07-05",
        }
        assert api.get(f"/trips/{trip['id']}").json() == trip

    def test_dates_are_optional(self, api: TestClient) -> None:
        response = api.post("/trips", json={"name": "Someday"})

        assert response.status_code == 201
        assert response.json()["start_date"] is None
        assert response.json()["end_date"] is None

    def test_strips_whitespace_from_name(self, api: TestClient) -> None:
        response = api.post("/trips", json={"name": "  Ski trip  "})

        assert response.json()["name"] == "Ski trip"

    @pytest.mark.parametrize(
        "payload",
        [
            {},
            {"name": ""},
            {"name": "   "},
            {"name": "x" * 201},
            {"name": "Trip", "start_date": "not-a-date"},
            {"name": "Trip", "start_date": "2027-07-05", "end_date": "2027-07-01"},
        ],
        ids=[
            "missing name",
            "empty name",
            "blank name",
            "name too long",
            "bad date",
            "end before start",
        ],
    )
    def test_rejects_invalid_input(self, api: TestClient, payload: dict[str, object]) -> None:
        assert api.post("/trips", json=payload).status_code == 422


class TestList:
    def test_empty(self, api: TestClient) -> None:
        assert api.get("/trips").json() == []

    def test_returns_all_trips_oldest_first(self, api: TestClient, create_trip: CreateTrip) -> None:
        create_trip(name="First")
        create_trip(name="Second")

        assert [trip["name"] for trip in api.get("/trips").json()] == ["First", "Second"]


class TestGet:
    def test_returns_the_trip(self, api: TestClient, create_trip: CreateTrip) -> None:
        trip = create_trip(name="Ski trip", start_date=date(2027, 2, 1))

        response = api.get(f"/trips/{trip.id}")

        assert response.status_code == 200
        assert response.json() == {
            "id": trip.id,
            "name": "Ski trip",
            "start_date": "2027-02-01",
            "end_date": None,
        }

    def test_unknown_trip_is_404(self, api: TestClient) -> None:
        response = api.get("/trips/999")

        assert response.status_code == 404
        assert response.json() == {"detail": "Trip 999 not found."}


class TestUpdate:
    def test_changes_only_the_fields_sent(self, api: TestClient, create_trip: CreateTrip) -> None:
        trip = create_trip(name="Old", start_date=date(2027, 7, 1))

        response = api.patch(f"/trips/{trip.id}", json={"name": "New"})

        assert response.status_code == 200
        assert response.json()["name"] == "New"
        assert response.json()["start_date"] == "2027-07-01"

    def test_null_clears_a_date(self, api: TestClient, create_trip: CreateTrip) -> None:
        trip = create_trip(start_date=date(2027, 7, 1))

        response = api.patch(f"/trips/{trip.id}", json={"start_date": None})

        assert response.json()["start_date"] is None

    def test_rejects_end_before_existing_start(
        self, api: TestClient, create_trip: CreateTrip
    ) -> None:
        trip = create_trip(start_date=date(2027, 7, 5))

        response = api.patch(f"/trips/{trip.id}", json={"end_date": "2027-07-01"})

        assert response.status_code == 422
        assert api.get(f"/trips/{trip.id}").json()["end_date"] is None

    @pytest.mark.parametrize("payload", [{"name": None}, {"name": " "}])
    def test_rejects_invalid_name(
        self, api: TestClient, create_trip: CreateTrip, payload: dict[str, object]
    ) -> None:
        trip = create_trip()

        assert api.patch(f"/trips/{trip.id}", json=payload).status_code == 422

    def test_unknown_trip_is_404(self, api: TestClient) -> None:
        assert api.patch("/trips/999", json={"name": "New"}).status_code == 404


class TestDelete:
    def test_removes_the_trip(self, api: TestClient, create_trip: CreateTrip) -> None:
        trip = create_trip()

        response = api.delete(f"/trips/{trip.id}")

        assert response.status_code == 204
        assert response.content == b""
        assert api.get(f"/trips/{trip.id}").status_code == 404

    def test_unknown_trip_is_404(self, api: TestClient) -> None:
        assert api.delete("/trips/999").status_code == 404

    def test_ids_are_never_reused(self, api: TestClient) -> None:
        """A stale ID (e.g. in an open TUI) must never point to a newer trip."""
        old = api.post("/trips", json={"name": "Old"}).json()["id"]
        api.delete(f"/trips/{old}")

        assert api.post("/trips", json={"name": "New"}).json()["id"] > old


def test_trips_appear_in_the_openapi_docs(api: TestClient) -> None:
    paths = api.get("/openapi.json").json()["paths"]

    assert set(paths["/trips"]) == {"get", "post"}
    assert set(paths["/trips/{trip_id}"]) == {"get", "patch", "delete"}
