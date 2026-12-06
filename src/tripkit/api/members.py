"""Member endpoints: listed and created under a trip, otherwise addressed by ID."""

from typing import Any

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from tripkit.api.deps import SessionDep, find
from tripkit.api.schemas import MemberCreate, MemberRead, MemberUpdate
from tripkit.api.trips import get_trip_or_404
from tripkit.models import Member

Responses = dict[int | str, dict[str, Any]]

router = APIRouter(tags=["members"])

NOT_FOUND: Responses = {404: {"description": "Member (or trip) not found"}}
CONFLICT: Responses = {409: {"description": "A member with this name already exists in the trip"}}


def get_member_or_404(session: Session, member_id: int) -> Member:
    member = find(session, Member, member_id)
    if member is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=f"Member {member_id} not found.")
    return member


def ensure_name_is_free(
    session: Session, trip_id: int, name: str, exclude_id: int | None = None
) -> None:
    """Raise 409 if the trip already has a member with this name (ignoring case)."""
    query = select(Member.id).where(Member.trip_id == trip_id, Member.name == name)
    if exclude_id is not None:
        query = query.where(Member.id != exclude_id)
    if session.scalar(query) is not None:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            detail=f'A member named "{name}" already exists in trip {trip_id}.',
        )


@router.get("/trips/{trip_id}/members", responses=NOT_FOUND)
def list_members(trip_id: int, session: SessionDep) -> list[MemberRead]:
    """List the members of a trip."""
    trip = get_trip_or_404(session, trip_id)
    return [MemberRead.model_validate(member) for member in trip.members]


@router.post(
    "/trips/{trip_id}/members",
    status_code=status.HTTP_201_CREATED,
    responses=NOT_FOUND | CONFLICT,
)
def add_member(trip_id: int, data: MemberCreate, session: SessionDep) -> MemberRead:
    """Add a member to a trip."""
    trip = get_trip_or_404(session, trip_id)
    ensure_name_is_free(session, trip_id, data.name)
    member = Member(**data.model_dump())
    trip.members.append(member)
    session.commit()
    return MemberRead.model_validate(member)


@router.get("/members/{member_id}", responses=NOT_FOUND)
def get_member(member_id: int, session: SessionDep) -> MemberRead:
    """Get a single member."""
    return MemberRead.model_validate(get_member_or_404(session, member_id))


@router.patch("/members/{member_id}", responses=NOT_FOUND | CONFLICT)
def update_member(member_id: int, data: MemberUpdate, session: SessionDep) -> MemberRead:
    """Change a member. Only the fields sent are updated."""
    member = get_member_or_404(session, member_id)
    changes = data.model_dump(exclude_unset=True)
    if "name" in changes:
        ensure_name_is_free(session, member.trip_id, changes["name"], exclude_id=member.id)

    for field, value in changes.items():
        setattr(member, field, value)
    session.commit()
    return MemberRead.model_validate(member)


@router.delete("/members/{member_id}", status_code=status.HTTP_204_NO_CONTENT, responses=NOT_FOUND)
def remove_member(member_id: int, session: SessionDep) -> None:
    """Remove a member from their trip."""
    session.delete(get_member_or_404(session, member_id))
    session.commit()
