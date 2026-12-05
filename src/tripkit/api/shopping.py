"""Shopping list endpoint: computed from a trip's members and meals, read-only."""

from fastapi import APIRouter

from tripkit.api.deps import SessionDep
from tripkit.api.schemas import ShoppingListItemRead, ShoppingListRead
from tripkit.api.trips import NOT_FOUND, get_trip_or_404
from tripkit.domain.shopping import (
    IngredientAmount,
    build_shopping_list,
    restrictions_overview,
    total_portions,
)

router = APIRouter(tags=["shopping list"])


@router.get("/trips/{trip_id}/shopping-list", responses=NOT_FOUND)
def get_shopping_list(trip_id: int, session: SessionDep) -> ShoppingListRead:
    """Everything to buy for a trip, scaled to its members' portions.

    See "Shopping list rules" in docs/design.md for how amounts are combined
    and rounded.
    """
    trip = get_trip_or_404(session, trip_id)
    portions = total_portions(member.portion_factor for member in trip.members)
    ingredients = (
        IngredientAmount(name=ingredient.name, amount=ingredient.amount, unit=ingredient.unit)
        for meal in trip.meals
        for ingredient in meal.ingredients
    )
    return ShoppingListRead(
        trip_id=trip.id,
        total_portions=portions,
        items=[
            ShoppingListItemRead.model_validate(item)
            for item in build_shopping_list(ingredients, portions)
        ],
        dietary_restrictions=restrictions_overview(
            (member.name, member.dietary_restrictions) for member in trip.members
        ),
    )
