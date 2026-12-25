"""The Ricerca's register over HTTP: the files of the user's measures, imported and taken out."""

import sqlite3
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from ..db.transaction import transaction
from ..research import register
from .deps import get_db

router = APIRouter(prefix="/api/v1/research/register", tags=["research"])

# How a file is written, as the answers name it.
FormatName = Literal["mpc80", "ades_xml", "ades_psv", "aavso"]
# The longest file taken: some two hundred thousand lines.
TEXT_MOST = 32 * 1024 * 1024  # [T] a year of time series is under a tenth of it
# How many unread lines an answer carries.
UNREAD_SHOWN = 12  # [T] enough to see what they have in common

# And how much of each.
LINE_SHOWN = 200  # [T] a line of any of the formats, whole


class RegisterFileIn(BaseModel):
    """A file to import: its name and its whole text."""

    name: str = Field(min_length=1, max_length=255)  # [C the longest name of a file system]
    text: str = Field(min_length=1, max_length=TEXT_MOST)


class RegisterImport(BaseModel):
    """How an import went."""

    file_id: int
    format: FormatName
    new: int = Field(description="Measures the register did not have.")
    known: int = Field(description="Those it had already, or the file holds twice.")
    unread: int = Field(description="Lines nobody could read.")
    unread_lines: list[str] = Field(description="The first of them, as written.")


class RegisterFile(BaseModel):
    """A file of the register."""

    id: int
    name: str
    format: FormatName
    imported_at: str
    measures: int = Field(description="Those it holds, also when another file has them too.")
    unread: int


@router.get("/files", response_model=list[RegisterFile])
def read_files(conn: sqlite3.Connection = Depends(get_db)) -> list[RegisterFile]:
    """Every file imported, the newest first."""
    return [RegisterFile.model_validate(dict(r)) for r in register.files(conn)]


@router.post("/files", response_model=RegisterImport)
def import_file(body: RegisterFileIn, conn: sqlite3.Connection = Depends(get_db)) -> RegisterImport:
    """Imports a file of measures: the Minor Planet Center's 80 columns, ADES as XML or with
    pipes, the AAVSO's extended format, told apart by itself. 422 `not_measures`: none reads."""
    try:
        with transaction(conn):
            done = register.put(conn, body.name, body.text)
    except ValueError as e:
        raise HTTPException(status_code=422, detail={"code": "not_measures"}) from e
    return RegisterImport(
        file_id=done.file_id, format=done.format.value, new=done.new, known=done.known,
        unread=len(done.unread),
        unread_lines=[line[:LINE_SHOWN] for line in done.unread[:UNREAD_SHOWN]],
    )  # fmt: skip


@router.delete("/files/{file_id}", status_code=204)  # [C RFC 9110: no content]
def delete_file(file_id: int, conn: sqlite3.Connection = Depends(get_db)) -> None:
    """Takes a file out with its measures, but those another file holds too. 404: not there."""
    with transaction(conn):
        found = register.take_out(conn, file_id)
    if not found:
        raise HTTPException(status_code=404, detail={"code": "file_not_found"})
