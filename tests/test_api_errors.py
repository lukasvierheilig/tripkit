"""Plain-language validation messages (tripkit.api.errors)."""

from datetime import date
from typing import Annotated

import pytest
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field, ValidationError

from tripkit.api.errors import label, message
from tripkit.domain.units import Unit


class Everything(BaseModel):
    """One field per kind of rule, to get real Pydantic errors."""

    name: Annotated[str, Field(min_length=1, max_length=5)] = "x"
    code: Annotated[str, Field(min_length=3)] = "abc"
    portion_factor: Annotated[float, Field(gt=0, le=10)] = 1
    amount: Annotated[float, Field(ge=1.5, lt=100)] = 2
    unit: Unit = Unit.G
    start_date: date | None = None
    flag: bool = False


@pytest.mark.parametrize(
    ("data", "expected"),
    [
        ({"name": ""}, "Name can't be empty."),
        ({"name": "toolong"}, "Name can be at most 5 characters."),
        ({"code": "ab"}, "Code must be at least 3 characters."),
        ({"portion_factor": 0}, "Portion factor must be greater than 0."),
        ({"portion_factor": 11}, "Portion factor can be at most 10."),
        ({"portion_factor": "x"}, "Portion factor must be a number."),
        ({"amount": 1}, "Amount must be at least 1.5."),
        ({"amount": 100}, "Amount must be less than 100."),
        ({"unit": "cups"}, "Unit must be one of g, kg, ml, l or pcs."),
        ({"start_date": "1 July"}, "Start date must be a date in the format YYYY-MM-DD."),
        ({"flag": "maybe"}, "Flag input should be a valid boolean, unable to interpret input."),
    ],
)
def test_message(data: dict[str, object], expected: str) -> None:
    with pytest.raises(ValidationError) as exc_info:
        _ = Everything.model_validate(data)

    assert [message(error) for error in exc_info.value.errors()] == [expected]


def test_message_without_a_field() -> None:
    error = {"type": "model_type", "loc": ("body",), "msg": "Input should be an object"}
    assert message(error) == "Input should be an object."


@pytest.mark.parametrize(
    ("loc", "expected"),
    [
        (("body", "portion_factor"), "Portion factor"),
        (("body", "dietary_restrictions", 0), "Dietary restriction"),
        (("body", "some_field"), "Some field"),
        (("body",), ""),
    ],
)
def test_label(loc: tuple[str | int, ...], expected: str) -> None:
    assert label(loc) == expected


def test_api_answers_with_plain_sentences_in_the_standard_shape(api: TestClient) -> None:
    response = api.post("/trips", json={"name": " ", "start_date": "soon"})

    assert response.status_code == 422
    assert response.json() == {
        "detail": [
            {"loc": ["body", "name"], "type": "string_too_short", "msg": "Name can't be empty."},
            {
                "loc": ["body", "start_date"],
                "type": "date_from_datetime_parsing",
                "msg": "Start date must be a date in the format YYYY-MM-DD.",
            },
        ]
    }
