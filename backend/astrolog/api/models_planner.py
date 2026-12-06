"""Planner shapes (planner.md, "Trova"): rows ready for the screen, words and names of types and
constellations left to it."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from ..spine.planner_search import Match
from .models_review import OnlineFound


class NameRow(BaseModel):
    key: str = Field(description="The catalogue slug, or `added:` and the key of an added object.")
    name: str = Field(description="The designation written when one was found, else the main one.")
    primary: str | None = Field(
        description="The main designation, beside `name` when the search found another; null for "
        "an added object."
    )
    common_name: str | None
    type_code: str | None = Field(description="The catalogue's code; null: Sesame gave none.")
    constellation: str | None = Field(description="IAU code; null for an added object.")
    ra_deg: float
    dec_deg: float
    match: Match = Field(
        description="How it was found, strongest first; `misspelt`: one letter off."
    )
    in_archive: bool


class NameSearch(BaseModel):
    total: int = Field(description="Every object found; `rows` are the first `limit`.")
    rows: list[NameRow]


class OnlineName(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=200)  # [T]


class PlannerOnline(BaseModel):
    status: Literal["found", "not_found", "offline"] = Field(
        description="`offline`: the service did not answer, nothing is written."
    )
    answer: OnlineFound | None
    key: str | None = Field(
        description="Where it is already: the catalogue entry Sesame's answer lands on, or the "
        "added object; null: flying there adds it."
    )


class PlannerAdded(BaseModel):
    key: str = Field(description="The added object's key, `added:` and its key.")
