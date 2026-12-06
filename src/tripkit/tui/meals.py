"""The Meals tab of the trip view: meals on the left, their ingredients on the right."""

from collections.abc import Callable
from typing import ClassVar, override

from textual import getters, on
from textual.app import ComposeResult
from textual.binding import Binding, BindingType
from textual.containers import Horizontal, Vertical
from textual.widgets import DataTable, Label, Static

from tripkit import client
from tripkit.api.schemas import IngredientRead, MealRead
from tripkit.tui.base import BaseApp, fill_table, selected_id
from tripkit.tui.dialogs import ConfirmScreen, Field, FormScreen, show_backend_unavailable


def parse_amount(text: str) -> float:
    """The amount in ``text``. Raises ``ValueError`` with a message."""
    try:
        return float(text)
    except ValueError:
        raise ValueError("Amount must be a number, e.g. 125 or 0.5.") from None


class MealFormScreen(FormScreen[MealRead]):
    """Add a meal to a trip, or rename ``meal``. Returns the saved meal."""

    def __init__(self, trip_id: int, meal: MealRead | None = None) -> None:
        self.trip_id: int = trip_id
        self.meal: MealRead | None = meal
        name = meal.name if meal else ""
        super().__init__(
            "Rename meal" if meal else "New meal",
            [Field("name", "Name", "e.g. Pasta night", name)],
        )

    @override
    def submit(self) -> MealRead:
        if self.meal:
            return client.rename_meal(self.meal.id, self.value("name"))
        return client.create_meal(self.trip_id, self.value("name"))


class IngredientFormScreen(FormScreen[IngredientRead]):
    """Add an ingredient to a meal, or edit ``ingredient``. Returns the saved ingredient."""

    def __init__(self, meal_id: int, ingredient: IngredientRead | None = None) -> None:
        self.meal_id: int = meal_id
        self.ingredient: IngredientRead | None = ingredient
        i = ingredient
        super().__init__(
            "Edit ingredient" if i else "New ingredient",
            [
                Field("name", "Name", "e.g. pasta", i.name if i else ""),
                Field("amount", "Amount per person", "e.g. 125", f"{i.amount:g}" if i else ""),
                Field("unit", "Unit", "g, kg, ml, l or pcs", i.unit if i else ""),
            ],
        )

    @override
    def submit(self) -> IngredientRead:
        name = self.value("name")
        amount = parse_amount(self.value("amount"))
        unit = self.value("unit").lower()
        if self.ingredient:
            return client.update_ingredient(self.ingredient.id, name=name, amount=amount, unit=unit)
        return client.create_ingredient(self.meal_id, name, amount, unit)


class MealsPane(Horizontal):
    """Meals and their ingredients. ``n``/Enter/``d`` act on the focused list; Tab switches."""

    app = getters.app(BaseApp)

    BINDINGS: ClassVar[list[BindingType]] = [
        Binding("n", "add_meal", "Add meal"),
        Binding("d", "remove_meal", "Remove meal"),
        Binding("n", "add_ingredient", "Add ingredient"),
        Binding("d", "remove_ingredient", "Remove ingredient"),
        Binding("tab", "switch_list", "Switch list"),
    ]

    def __init__(self, trip_id: int) -> None:
        super().__init__(id="meals-pane")
        self.trip_id: int = trip_id
        self.meals: dict[int, MealRead] = {}
        self.meal_table: DataTable[str] = DataTable(id="meals", cursor_type="row")
        self.ingredient_table: DataTable[str] = DataTable(id="ingredients", cursor_type="row")
        self.summary: Label = Label("", classes="summary")
        self.ingredient_title: Label = Label("", classes="summary")
        self.empty: Static = Static(
            "No meals yet. Press n to add one.", id="meals-empty", classes="empty"
        )

    @override
    def compose(self) -> ComposeResult:
        with Vertical(classes="column"):
            yield self.summary
            yield self.empty
            yield self.meal_table
        with Vertical(classes="column"):
            yield self.ingredient_title
            yield self.ingredient_table

    def on_mount(self) -> None:
        self.meal_table.display = self.empty.display = False  # until loaded
        self.load()

    @property
    def selected_meal(self) -> MealRead | None:
        meal_id = selected_id(self.meal_table)
        return self.meals.get(meal_id) if meal_id is not None else None

    @property
    def selected_ingredient(self) -> IngredientRead | None:
        meal, ingredient_id = self.selected_meal, selected_id(self.ingredient_table)
        if meal is None or ingredient_id is None:
            return None
        return next((i for i in meal.ingredients if i.id == ingredient_id), None)

    def load(self, select_meal: int | None = None, select_ingredient: int | None = None) -> None:
        """Load the meals again, keeping the cursors where they were or on the given IDs."""
        if select_meal is None and (current := self.selected_meal):
            select_meal = current.id
        try:
            meals = client.list_meals(self.trip_id)
        except client.BackendUnavailable:
            show_backend_unavailable(self.app, self.load)
            return
        except client.ApiError as exc:
            self.notify(exc.message, severity="error")
            return

        self.meals = {meal.id: meal for meal in meals}
        rows = {m.id: (m.name, str(len(m.ingredients))) for m in meals}
        fill_table(self.meal_table, ("Meal", "Ingredients"), rows, select_meal)
        self.summary.update(f"{len(meals)} meal{'' if len(meals) == 1 else 's'}")
        self.meal_table.display = bool(meals)
        self.empty.display = not meals
        self.show_ingredients(select_ingredient)

    def show_ingredients(self, select: int | None = None) -> None:
        """Show the ingredients of the selected meal."""
        meal = self.selected_meal
        ingredients = meal.ingredients if meal else []
        rows = {i.id: (i.name, f"{i.amount:g} {i.unit}") for i in ingredients}
        fill_table(self.ingredient_table, ("Ingredient", "Per person"), rows, select)
        if meal is None:
            self.ingredient_title.update("")
        elif ingredients:
            self.ingredient_title.update(f"Ingredients of {meal.name}")
        else:
            self.ingredient_title.update(f"{meal.name} has no ingredients yet. Tab, then n.")
        self.ingredient_table.display = meal is not None

    @on(DataTable.RowHighlighted, "#meals")
    def meal_highlighted(self) -> None:
        self.show_ingredients()

    @override
    def check_action(self, action: str, parameters: tuple[object, ...]) -> bool | None:
        """Ingredient keys apply when the ingredients have the focus, meal keys otherwise."""
        on_ingredients = self.ingredient_table.has_focus
        if action in ("add_ingredient", "remove_ingredient"):
            return on_ingredients
        if action in ("add_meal", "remove_meal"):
            return not on_ingredients
        return True

    def action_switch_list(self) -> None:
        """Tab: between meals and ingredients. Without meals, the focus stays put."""
        if self.ingredient_table.has_focus:
            self.meal_table.focus()
        elif self.selected_meal:
            self.ingredient_table.focus()

    def on_descendant_focus(self) -> None:
        self.refresh_bindings()  # the footer shows the keys of the focused list

    # --- Adding and editing -------------------------------------------------------

    def action_add_meal(self) -> None:
        def saved(meal: MealRead | None) -> None:
            if meal:
                self.notify(f"Added {meal.name}.")
                self.load(select_meal=meal.id)

        self.app.push_screen(MealFormScreen(self.trip_id), saved)

    def action_add_ingredient(self) -> None:
        if meal := self.selected_meal:
            self.open_ingredient_form(IngredientFormScreen(meal.id), "Added")

    @on(DataTable.RowSelected, "#meals")
    def rename_meal(self, event: DataTable.RowSelected) -> None:
        """Enter on a meal renames it."""
        meal = self.meals[int(str(event.row_key.value))]

        def renamed(saved: MealRead | None) -> None:
            if saved:
                self.notify(f"Renamed to {saved.name}.")
                self.load()

        self.app.push_screen(MealFormScreen(self.trip_id, meal), renamed)

    @on(DataTable.RowSelected, "#ingredients")
    def edit_ingredient(self, event: DataTable.RowSelected) -> None:
        """Enter on an ingredient edits it."""
        ingredient_id = int(str(event.row_key.value))
        ingredient = next(
            i for m in self.meals.values() for i in m.ingredients if i.id == ingredient_id
        )
        form = IngredientFormScreen(ingredient.meal_id, ingredient)
        self.open_ingredient_form(form, "Saved")

    def open_ingredient_form(self, form: IngredientFormScreen, verb: str) -> None:
        def saved(ingredient: IngredientRead | None) -> None:
            if ingredient:
                self.notify(f"{verb} {ingredient.name}.")
                self.load(select_ingredient=ingredient.id)

        self.app.push_screen(form, saved)

    # --- Removing -----------------------------------------------------------------

    def action_remove_meal(self) -> None:
        if meal := self.selected_meal:
            self.confirm_delete(
                "Remove meal",
                f"Remove {meal.name} and its ingredients?",
                lambda: client.delete_meal(meal.id),
                f"Removed {meal.name}.",
            )

    def action_remove_ingredient(self) -> None:
        meal, ingredient = self.selected_meal, self.selected_ingredient
        if meal and ingredient:
            self.confirm_delete(
                "Remove ingredient",
                f"Remove {ingredient.name} from {meal.name}?",
                lambda: client.delete_ingredient(ingredient.id),
                f"Removed {ingredient.name}.",
            )

    def confirm_delete(
        self, heading: str, question: str, delete: Callable[[], None], done: str
    ) -> None:
        def confirmed(yes: bool | None) -> None:
            if not yes:
                return
            try:
                delete()
            except client.BackendUnavailable:
                show_backend_unavailable(self.app, self.load)
                return
            except client.ApiError as exc:
                self.notify(exc.message, severity="error")
            else:
                self.notify(done)
            self.load()

        self.app.push_screen(ConfirmScreen(heading, question), confirmed)
