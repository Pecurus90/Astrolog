"""The Ricerca's register over HTTP: the files of the user's measures, imported and taken out."""

import sqlite3
from dataclasses import fields
from datetime import UTC, datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from ..db.transaction import transaction
from ..research import checks, objects, published, register, residuals, statistics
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

# What became of a measure, as the answers name it.
StateName = Literal["provisional", "confirmed", "rejected"]
# How long a note on an object may be: the page stops at a tenth, objects made one add theirs up.
NOTE_MOST = 40_000  # [T] twenty pages
# And the other names of it.
NAMES_MOST = 3000  # [T] a hundred names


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


class RegisterStates(BaseModel):
    """How many measures of an object are in each state."""

    provisional: int = 0
    confirmed: int = 0
    rejected: int = 0


class ObjectMarks(BaseModel):
    """What the user marks an object as."""

    watched: bool = Field(description="To be observed.")
    priority: bool = Field(description="Before the others to be observed.")
    archived: bool = Field(description="Out of the list, unless asked for.")
    uncounted: bool = Field(description="Out of the counts and the statistics.")


class RegisterObject(BaseModel):
    """An object measured, with what its measures add up to."""

    id: int
    kind: Literal["asteroid", "comet", "star"]
    name: str
    names: list[str] = Field(description="The others in its files, the official first.")
    note: str = Field(description="What the user wrote on it; empty: nothing.")
    own_names: str = Field(description="Other names the user wrote; empty: none.")
    marks: ObjectMarks
    measures: int
    quality: residuals.ResidualsSummary | None = Field(
        None, description="Of its places; null: too few residuals to tell."
    )
    state: StateName = Field(description="Provisional while a measure is, else the best.")
    states: RegisterStates
    nights: int = Field(description="Each noon to noon at its station, else at home.")
    first_night: str | None = Field(description="null: out of the calendar.")
    last_night: str | None
    mag_min: float | None = Field(description="The brightest in `band`; null: never measured.")
    mag_max: float | None
    band: str | None = Field(description="That of the last measure that saw it.")


class RegisterStation(BaseModel):
    """A station measured from: an observatory code, or an AAVSO observer's."""

    code: str
    site: str | None = Field(description="The user's site with that code.")
    measures: int


class RegisterObjects(BaseModel):
    """The objects of the register."""

    objects: list[RegisterObject]
    stations: list[RegisterStation] = Field(description="All of them, whatever was asked.")


class RegisterMeasure(BaseModel):
    """A measure of an object, as the newest file that holds it says."""

    id: int
    station: str
    at_utc: str
    night: str | None = Field(description="Noon to noon at the station, else at home.")
    heliocentric: bool = Field(description="The instant is as seen from the Sun.")
    state: StateName
    published_in: str | None
    said: str | None = Field(description="The agency's words, in English.")
    ra_deg: float | None
    dec_deg: float | None
    mag: float | None
    mag_err: float | None
    fainter: bool = Field(description="Not seen: fainter than `mag`.")
    band: str | None


class RegisterObjectDetail(BaseModel):
    """An object and its measures by their instant, the newest five thousand."""

    object: RegisterObject
    measures: list[RegisterMeasure]
    curves: list[objects.LightCurve] = Field(description="One a band, the first measured first.")


class RegisterWordsIn(BaseModel):
    """What the user writes on an object."""

    note: str = Field(max_length=NOTE_MOST)
    own_names: str = Field(max_length=NAMES_MOST)
    marks: ObjectMarks


class RegisterJoinIn(BaseModel):
    """The object that is the same as this one."""

    other_id: int


class RegisterCheck(BaseModel):
    """The last question to the Minor Planet Center about the user's measures."""

    attempted_at: str | None = Field(description="null: never asked.")
    status: Literal["ok", "refused", "limited", "unreachable", "bad_answer"] | None
    succeeded_at: str | None
    changed: int = Field(description="Measures it confirmed or rejected that time.")
    next_at: str | None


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


def object_out(
    o: objects.Seen, quality: residuals.ResidualsSummary | None = None
) -> RegisterObject:
    """An object as the answers write it."""
    row = {f.name: getattr(o, f.name) for f in fields(o)}
    marks = {mark: getattr(o.words, mark) for mark in objects.MARKS}
    row |= {"note": o.words.note, "own_names": o.words.names, "marks": marks}
    return RegisterObject.model_validate(row | {"state": o.state, "quality": quality})


def _found(conn: sqlite3.Connection, object_id: int) -> RegisterObjectDetail:
    """An object with its measures; 404: not there."""
    seen = objects.one(conn, object_id)
    if seen is None:
        raise HTTPException(status_code=404, detail={"code": "object_not_found"})
    rows = objects.measures(conn, object_id)
    return RegisterObjectDetail(
        object=object_out(seen, statistics.qualities(conn, object_id=object_id).get(object_id)),
        measures=[RegisterMeasure.model_validate(r) for r in rows],
        curves=objects.curves(rows),
    )


@router.get("/objects", response_model=RegisterObjects)
def read_objects(
    station: str | None = None, conn: sqlite3.Connection = Depends(get_db)
) -> RegisterObjects:
    """The objects measured, the last measured first, and the stations to tell them by. With a
    `station`, its measures alone count."""
    good = statistics.qualities(conn, station)
    return RegisterObjects(
        objects=[object_out(o, good.get(o.id)) for o in objects.listed(conn, station)],
        stations=[RegisterStation.model_validate(dict(r)) for r in objects.stations(conn)],
    )


@router.get("/objects/{object_id}", response_model=RegisterObjectDetail)
def read_object(object_id: int, conn: sqlite3.Connection = Depends(get_db)) -> RegisterObjectDetail:
    """An object with its measures from every station. 404 `object_not_found`."""
    return _found(conn, object_id)


@router.put("/objects/{object_id}/words", response_model=RegisterObjectDetail)
def write_words(
    object_id: int, body: RegisterWordsIn, conn: sqlite3.Connection = Depends(get_db)
) -> RegisterObjectDetail:
    """The user's note on an object, the other names they know it by and what they mark it as; empty
    takes them away. They outlive its files, and go in the backup. 404 `object_not_found`."""
    with transaction(conn):
        words = objects.Words(body.note.strip(), body.own_names.strip(), **body.marks.model_dump())
        objects.write(conn, object_id, words)
    return _found(conn, object_id)


@router.post("/objects/{object_id}/join", response_model=RegisterObjectDetail)
def join_objects(
    object_id: int, body: RegisterJoinIn, conn: sqlite3.Connection = Depends(get_db)
) -> RegisterObjectDetail:
    """Two objects that are one: measures and names go under the one with a number, then with a
    designation, else the first; the answer is that one. 404 `object_not_found`; 422
    `different_kinds`: a star with an asteroid or a comet."""
    try:
        with transaction(conn):
            kept = objects.join(conn, object_id, body.other_id)
    except ValueError as e:
        raise HTTPException(status_code=422, detail={"code": "different_kinds"}) from e
    if kept is None:
        raise HTTPException(status_code=404, detail={"code": "object_not_found"})
    return _found(conn, kept)


@router.get("/check", response_model=RegisterCheck)
def read_check(conn: sqlite3.Connection = Depends(get_db)) -> RegisterCheck:
    """How the last question to the Minor Planet Center went, and when the next is."""
    return RegisterCheck.model_validate(checks.state(conn, published.AGENCY))


@router.post("/check", response_model=RegisterCheck)
def check_now(conn: sqlite3.Connection = Depends(get_db)) -> RegisterCheck:
    """Asks the Center now of the measures not confirmed yet of the user's stations: 200 also when
    it does not answer, `status` says why."""
    published.check(conn, datetime.now(UTC))
    return RegisterCheck.model_validate(checks.state(conn, published.AGENCY))


@router.delete("/files/{file_id}", status_code=204)  # [C RFC 9110: no content]
def delete_file(file_id: int, conn: sqlite3.Connection = Depends(get_db)) -> None:
    """Takes a file out with its measures, but those another file holds too. 404: not there."""
    with transaction(conn):
        found = objects.take_out(conn, file_id)
    if not found:
        raise HTTPException(status_code=404, detail={"code": "file_not_found"})
