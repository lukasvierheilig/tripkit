"""Plain-language messages for invalid input (HTTP 422).

FastAPI reports validation errors with Pydantic's wording and the internal
field names ("portion_factor: Input should be greater than 0"). The handler
below keeps the standard shape — a list of ``{loc, type, msg}`` — but turns
``msg`` into a sentence a user understands ("Portion factor must be greater
than 0."), so every frontend can show it as is.
"""

from collections.abc import Mapping, Sequence
from typing import Any

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

LABELS = {
    "name": "Name",
    "start_date": "Start date",
    "end_date": "End date",
    "portion_factor": "Portion factor",
    "dietary_restrictions": "Dietary restriction",
    "amount": "Amount",
    "unit": "Unit",
}


def label(loc: Sequence[Any]) -> str:
    """The user-facing name of the field at ``loc``, e.g. ("body", "portion_factor")."""
    fields = [part for part in loc if isinstance(part, str) and part != "body"]
    if not fields:
        return ""
    field = fields[-1]
    return LABELS.get(field, field.replace("_", " ").capitalize())


def message(error: Mapping[str, Any]) -> str:
    """One validation error as a sentence."""
    kind: str = error["type"]
    ctx: Mapping[str, Any] = error.get("ctx", {})
    field = label(error["loc"])

    match kind:
        case "value_error":  # our own validators already speak plainly
            return str(ctx.get("error", error["msg"]))
        case "missing":
            text = "is required"
        case "string_too_short" if ctx.get("min_length") == 1:
            text = "can't be empty"
        case "string_too_short":
            text = f"must be at least {ctx['min_length']} characters"
        case "string_too_long":
            text = f"can be at most {ctx['max_length']} characters"
        case "greater_than":
            text = f"must be greater than {ctx['gt']:g}"
        case "greater_than_equal":
            text = f"must be at least {ctx['ge']:g}"
        case "less_than":
            text = f"must be less than {ctx['lt']:g}"
        case "less_than_equal":
            text = f"can be at most {ctx['le']:g}"
        case "float_parsing" | "float_type" | "int_parsing" | "int_type" | "finite_number":
            text = "must be a number"
        case "string_pattern_mismatch":  # the only pattern: no control characters
            text = "can't contain line breaks, tabs or other control characters"
        case "enum":
            text = f"must be one of {str(ctx['expected']).replace("'", '')}"
        case kind if kind.startswith("date"):
            text = "must be a date in the format YYYY-MM-DD"
        case _:
            text = str(error["msg"]).lower()
    return f"{field} {text}." if field else f"{text.capitalize()}."


async def friendly_validation_errors(_: Request, exc: Exception) -> JSONResponse:
    """Exception handler for ``RequestValidationError``."""
    assert isinstance(exc, RequestValidationError)
    detail = [
        {"loc": list(error["loc"]), "type": error["type"], "msg": message(error)}
        for error in exc.errors()
    ]
    return JSONResponse(status_code=422, content={"detail": detail})
