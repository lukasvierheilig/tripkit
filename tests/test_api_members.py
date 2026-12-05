from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from tripkit.models import Member, Trip

CreateTrip = Callable[..., Trip]
CreateMember = Callable[..., Member]


class TestAdd:
    def test_returns_201_with_the_new_member(
        self, api: TestClient, create_trip: CreateTrip
    ) -> None:
        trip = create_trip()

        response = api.post(
            f"/trips/{trip.id}/members",
            json={"name": "Anna", "portion_factor": 0.5, "dietary_restrictions": ["vegetarian"]},
        )

        assert response.status_code == 201
        member = response.json()
        assert member == {
            "id": member["id"],
            "trip_id": trip.id,
            "name": "Anna",
            "portion_factor": 0.5,
            "dietary_restrictions": ["vegetarian"],
        }
        assert api.get(f"/members/{member['id']}").json() == member

    def test_defaults(self, api: TestClient, create_trip: CreateTrip) -> None:
        trip = create_trip()

        member = api.post(f"/trips/{trip.id}/members", json={"name": "Ben"}).json()

        assert member["portion_factor"] == 1.0
        assert member["dietary_restrictions"] == []

    def test_normalizes_restrictions(self, api: TestClient, create_trip: CreateTrip) -> None:
        trip = create_trip()

        member = api.post(
            f"/trips/{trip.id}/members",
            json={"name": "Ben", "dietary_restrictions": [" Vegan ", "vegan", "Gluten-Free"]},
        ).json()

        assert member["dietary_restrictions"] == ["vegan", "gluten-free"]

    @pytest.mark.parametrize(
        "payload",
        [
            {},
            {"name": " "},
            {"name": "Anna", "portion_factor": 0},
            {"name": "Anna", "portion_factor": -1},
            {"name": "Anna", "portion_factor": 10.5},
            {"name": "Anna", "dietary_restrictions": [""]},
            {"name": "Anna", "dietary_restrictions": "vegan"},
        ],
        ids=[
            "missing name",
            "blank name",
            "zero portion",
            "negative portion",
            "portion too large",
            "empty restriction",
            "restrictions not a list",
        ],
    )
    def test_rejects_invalid_input(
        self, api: TestClient, create_trip: CreateTrip, payload: dict[str, object]
    ) -> None:
        trip = create_trip()

        assert api.post(f"/trips/{trip.id}/members", json=payload).status_code == 422

    @pytest.mark.parametrize("name", ["Anna", "anna", " ANNA "])
    def test_names_are_unique_within_a_trip_ignoring_case(
        self, api: TestClient, create_member: CreateMember, name: str
    ) -> None:
        existing = create_member(name="Anna")

        response = api.post(f"/trips/{existing.trip_id}/members", json={"name": name})

        assert response.status_code == 409
        assert "already exists" in response.json()["detail"]

    def test_same_name_in_another_trip_is_fine(
        self, api: TestClient, create_trip: CreateTrip, create_member: CreateMember
    ) -> None:
        create_member(name="Anna")
        other_trip = create_trip()

        response = api.post(f"/trips/{other_trip.id}/members", json={"name": "Anna"})

        assert response.status_code == 201

    def test_unknown_trip_is_404(self, api: TestClient) -> None:
        assert api.post("/trips/999/members", json={"name": "Anna"}).status_code == 404


class TestList:
    def test_lists_only_the_members_of_the_trip_in_order(
        self, api: TestClient, create_trip: CreateTrip, create_member: CreateMember
    ) -> None:
        trip = create_trip()
        create_member(trip=trip, name="Anna")
        create_member(trip=trip, name="Ben")
        create_member(name="Someone else")

        response = api.get(f"/trips/{trip.id}/members")

        assert [member["name"] for member in response.json()] == ["Anna", "Ben"]

    def test_empty(self, api: TestClient, create_trip: CreateTrip) -> None:
        trip = create_trip()

        assert api.get(f"/trips/{trip.id}/members").json() == []

    def test_unknown_trip_is_404(self, api: TestClient) -> None:
        assert api.get("/trips/999/members").status_code == 404


class TestGet:
    def test_unknown_member_is_404(self, api: TestClient) -> None:
        response = api.get("/members/999")

        assert response.status_code == 404
        assert response.json() == {"detail": "Member 999 not found."}


class TestUpdate:
    def test_changes_only_the_fields_sent(
        self, api: TestClient, create_member: CreateMember
    ) -> None:
        member = create_member(name="Anna", dietary_restrictions=["vegan"])

        response = api.patch(f"/members/{member.id}", json={"portion_factor": 1.5})

        assert response.status_code == 200
        assert response.json()["portion_factor"] == 1.5
        assert response.json()["name"] == "Anna"
        assert response.json()["dietary_restrictions"] == ["vegan"]

    def test_replaces_restrictions(self, api: TestClient, create_member: CreateMember) -> None:
        member = create_member(dietary_restrictions=["vegan"])

        response = api.patch(f"/members/{member.id}", json={"dietary_restrictions": []})

        assert response.json()["dietary_restrictions"] == []

    def test_rename_to_a_taken_name_is_409(
        self, api: TestClient, create_trip: CreateTrip, create_member: CreateMember
    ) -> None:
        trip = create_trip()
        create_member(trip=trip, name="Anna")
        ben = create_member(trip=trip, name="Ben")

        response = api.patch(f"/members/{ben.id}", json={"name": "anna"})

        assert response.status_code == 409

    def test_changing_the_case_of_the_own_name_is_fine(
        self, api: TestClient, create_member: CreateMember
    ) -> None:
        member = create_member(name="anna")

        response = api.patch(f"/members/{member.id}", json={"name": "Anna"})

        assert response.status_code == 200
        assert response.json()["name"] == "Anna"

    @pytest.mark.parametrize(
        "payload",
        [{"name": None}, {"portion_factor": None}, {"dietary_restrictions": None}],
    )
    def test_rejects_null(
        self, api: TestClient, create_member: CreateMember, payload: dict[str, object]
    ) -> None:
        member = create_member()

        assert api.patch(f"/members/{member.id}", json=payload).status_code == 422

    def test_unknown_member_is_404(self, api: TestClient) -> None:
        assert api.patch("/members/999", json={"name": "X"}).status_code == 404


class TestRemove:
    def test_removes_the_member(self, api: TestClient, create_member: CreateMember) -> None:
        member = create_member()

        assert api.delete(f"/members/{member.id}").status_code == 204
        assert api.get(f"/members/{member.id}").status_code == 404

    def test_unknown_member_is_404(self, api: TestClient) -> None:
        assert api.delete("/members/999").status_code == 404


def test_deleting_a_trip_deletes_its_members(
    api: TestClient, db_session: Session, create_trip: CreateTrip, create_member: CreateMember
) -> None:
    trip = create_trip()
    create_member(trip=trip)
    create_member(trip=trip)
    other = create_member()

    api.delete(f"/trips/{trip.id}")

    remaining = db_session.scalars(select(Member.id)).all()
    assert remaining == [other.id]


def test_database_cascades_member_deletion(
    db_session: Session, create_trip: CreateTrip, create_member: CreateMember
) -> None:
    """ON DELETE CASCADE works even when rows are deleted without the ORM."""
    trip = create_trip()
    create_member(trip=trip)

    db_session.execute(delete(Trip).where(Trip.id == trip.id))

    assert db_session.scalar(select(func.count()).select_from(Member)) == 0
