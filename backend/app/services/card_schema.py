"""Strict Pydantic schema and source-ID validator for Circular Cards (Section 8)."""

from typing import Literal
from pydantic import BaseModel, Field, field_validator


class DeadlineField(BaseModel):
    value: str = ""
    normalized_date: str = ""
    source_ids: list[str] = Field(default_factory=list)
    status: Literal["verified", "check"] = "verified"


class TextCitationItem(BaseModel):
    text: str
    source_ids: list[str] = Field(default_factory=list)


class MoneyItem(BaseModel):
    text: str
    amount: str = ""
    source_ids: list[str] = Field(default_factory=list)
    status: Literal["verified", "check"] = "verified"


class CircularCard(BaseModel):
    language: Literal["en", "kn", "hi", "ta", "te"]
    title: str = ""
    issuing_body: str = ""
    deadline: DeadlineField = Field(default_factory=DeadlineField)
    applies_to: list[TextCitationItem] = Field(default_factory=list)
    documents: list[TextCitationItem] = Field(default_factory=list)
    steps: list[TextCitationItem] = Field(default_factory=list)
    money: list[MoneyItem] = Field(default_factory=list)
    warnings: list[TextCitationItem] = Field(default_factory=list)
    audio_script: str = ""

    @field_validator("steps")
    @classmethod
    def cap_steps_to_six(cls, value: list[TextCitationItem]) -> list[TextCitationItem]:
        return value[:6]


def validate_card_source_ids(card: CircularCard, valid_ids: set[str]) -> list[str]:
    """Return a list of any unknown/missing source_ids referenced in the card."""
    errors: list[str] = []

    def _check_ids(label: str, ids: list[str], require_non_empty: bool = True) -> None:
        if require_non_empty and not ids:
            errors.append(f"{label} is missing source_ids")
            return
        unknown = [sid for sid in ids if sid not in valid_ids]
        if unknown:
            errors.append(f"{label} cites unknown source_ids: {unknown}")

    if card.deadline.value.strip():
        _check_ids("deadline", card.deadline.source_ids, require_non_empty=True)
    elif card.deadline.source_ids:
        _check_ids("deadline", card.deadline.source_ids, require_non_empty=False)

    for idx, item in enumerate(card.applies_to):
        _check_ids(f"applies_to[{idx}]", item.source_ids)
    for idx, item in enumerate(card.documents):
        _check_ids(f"documents[{idx}]", item.source_ids)
    for idx, item in enumerate(card.steps):
        _check_ids(f"steps[{idx}]", item.source_ids)
    for idx, item in enumerate(card.money):
        _check_ids(f"money[{idx}]", item.source_ids)
    for idx, item in enumerate(card.warnings):
        _check_ids(f"warnings[{idx}]", item.source_ids)

    return errors
