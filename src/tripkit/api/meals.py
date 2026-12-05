"""Meal and ingredient endpoints: created under their parent, otherwise addressed by ID."""

from typing import Any

from fastapi import APIRouter, HTTPException, status
from sqlalchemy.orm import Session

from tripkit.api.deps import SessionDep
from tripkit.api.schemas import (
    IngredientCreate,
    IngredientRead,
    IngredientUpdate,
    MealCreate,
    MealRead,
    MealUpdate,
)
from tripkit.api.trips import get_trip_or_404
from tripkit.models import Ingredient, Meal

Responses = dict[int | str, dict[str, Any]]

router = APIRouter()

MEAL_NOT_FOUND: Responses = {404: {"description": "Meal (or trip) not found"}}
INGREDIENT_NOT_FOUND: Responses = {404: {"description": "Ingredient not found"}}


def get_meal_or_404(session: Session, meal_id: int) -> Meal:
    meal = session.get(Meal, meal_id)
    if meal is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=f"Meal {meal_id} not found.")
    return meal


def get_ingredient_or_404(session: Session, ingredient_id: int) -> Ingredient:
    ingredient = session.get(Ingredient, ingredient_id)
    if ingredient is None:
        raise HTTPException(
            status.HTTP_404_NOT_FOUND, detail=f"Ingredient {ingredient_id} not found."
        )
    return ingredient


# --- Meals -------------------------------------------------------------------


@router.get("/trips/{trip_id}/meals", tags=["meals"], responses=MEAL_NOT_FOUND)
def list_meals(trip_id: int, session: SessionDep) -> list[MealRead]:
    """List the meals of a trip, with their ingredients."""
    trip = get_trip_or_404(session, trip_id)
    return [MealRead.model_validate(meal) for meal in trip.meals]


@router.post(
    "/trips/{trip_id}/meals",
    tags=["meals"],
    status_code=status.HTTP_201_CREATED,
    responses=MEAL_NOT_FOUND,
)
def add_meal(trip_id: int, data: MealCreate, session: SessionDep) -> MealRead:
    """Add a meal to a trip, optionally with ingredients."""
    trip = get_trip_or_404(session, trip_id)
    meal = Meal(
        name=data.name,
        ingredients=[Ingredient(**ingredient.model_dump()) for ingredient in data.ingredients],
    )
    trip.meals.append(meal)
    session.commit()
    return MealRead.model_validate(meal)


@router.get("/meals/{meal_id}", tags=["meals"], responses=MEAL_NOT_FOUND)
def get_meal(meal_id: int, session: SessionDep) -> MealRead:
    """Get a meal with its ingredients."""
    return MealRead.model_validate(get_meal_or_404(session, meal_id))


@router.patch("/meals/{meal_id}", tags=["meals"], responses=MEAL_NOT_FOUND)
def update_meal(meal_id: int, data: MealUpdate, session: SessionDep) -> MealRead:
    """Change a meal. Only the fields sent are updated."""
    meal = get_meal_or_404(session, meal_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(meal, field, value)
    session.commit()
    return MealRead.model_validate(meal)


@router.delete(
    "/meals/{meal_id}",
    tags=["meals"],
    status_code=status.HTTP_204_NO_CONTENT,
    responses=MEAL_NOT_FOUND,
)
def remove_meal(meal_id: int, session: SessionDep) -> None:
    """Remove a meal and its ingredients."""
    session.delete(get_meal_or_404(session, meal_id))
    session.commit()


# --- Ingredients -------------------------------------------------------------


@router.post(
    "/meals/{meal_id}/ingredients",
    tags=["ingredients"],
    status_code=status.HTTP_201_CREATED,
    responses=MEAL_NOT_FOUND,
)
def add_ingredient(meal_id: int, data: IngredientCreate, session: SessionDep) -> IngredientRead:
    """Add an ingredient to a meal."""
    meal = get_meal_or_404(session, meal_id)
    ingredient = Ingredient(**data.model_dump())
    meal.ingredients.append(ingredient)
    session.commit()
    return IngredientRead.model_validate(ingredient)


@router.get("/ingredients/{ingredient_id}", tags=["ingredients"], responses=INGREDIENT_NOT_FOUND)
def get_ingredient(ingredient_id: int, session: SessionDep) -> IngredientRead:
    """Get a single ingredient."""
    return IngredientRead.model_validate(get_ingredient_or_404(session, ingredient_id))


@router.patch("/ingredients/{ingredient_id}", tags=["ingredients"], responses=INGREDIENT_NOT_FOUND)
def update_ingredient(
    ingredient_id: int, data: IngredientUpdate, session: SessionDep
) -> IngredientRead:
    """Change an ingredient. Only the fields sent are updated."""
    ingredient = get_ingredient_or_404(session, ingredient_id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(ingredient, field, value)
    session.commit()
    return IngredientRead.model_validate(ingredient)


@router.delete(
    "/ingredients/{ingredient_id}",
    tags=["ingredients"],
    status_code=status.HTTP_204_NO_CONTENT,
    responses=INGREDIENT_NOT_FOUND,
)
def remove_ingredient(ingredient_id: int, session: SessionDep) -> None:
    """Remove an ingredient from its meal."""
    session.delete(get_ingredient_or_404(session, ingredient_id))
    session.commit()
