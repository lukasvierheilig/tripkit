"""Trip endpoints."""

from typing import Any

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from tripkit.api.deps import SessionDep, find
from tripkit.api.schemas import TripCreate, TripRead, TripUpdate, check_date_order
from tripkit.models import Trip

router = APIRouter(prefix="/trips", tags=["trips"])

NOT_FOUND: dict[int | str, dict[str, Any]] = {404: {"description": "Trip not found"}}


def get_trip_or_404(session: Session, trip_id: int) -> Trip:
    trip = find(session, Trip, trip_id)
    if trip is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=f"Trip {trip_id} not found.")
    return trip


@router.get("")
def list_trips(session: SessionDep) -> list[TripRead]:
    """List all trips, oldest first."""
    trips = session.scalars(select(Trip).order_by(Trip.id))
    return [TripRead.model_validate(trip) for trip in trips]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_trip(data: TripCreate, session: SessionDep) -> TripRead:
    """Create a trip."""
    trip = Trip(**data.model_dump())
    session.add(trip)
    session.commit()
    return TripRead.model_validate(trip)


@router.get("/{trip_id}", responses=NOT_FOUND)
def get_trip(trip_id: int, session: SessionDep) -> TripRead:
    """Get a single trip."""
    return TripRead.model_validate(get_trip_or_404(session, trip_id))


@router.patch("/{trip_id}", responses=NOT_FOUND)
def update_trip(trip_id: int, data: TripUpdate, session: SessionDep) -> TripRead:
    """Change a trip. Only the fields sent are updated."""
    trip = get_trip_or_404(session, trip_id)
    changes = data.model_dump(exclude_unset=True)

    # The date order must hold for the combination of old and new values.
    try:
        check_date_order(
            changes.get("start_date", trip.start_date), changes.get("end_date", trip.end_date)
        )
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from None

    for field, value in changes.items():
        setattr(trip, field, value)
    session.commit()
    return TripRead.model_validate(trip)


@router.delete(
    "/{trip_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=NOT_FOUND,
)
def delete_trip(trip_id: int, session: SessionDep) -> None:
    """Delete a trip and everything that belongs to it."""
    session.delete(get_trip_or_404(session, trip_id))
    session.commit()
