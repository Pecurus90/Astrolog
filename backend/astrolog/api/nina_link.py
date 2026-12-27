"""Impostazioni > N.I.N.A., "Computer col plugin" (ADR 0055): the address the plugin calls, and one
key for each computer with N.I.N.A."""

import sqlite3
from enum import StrEnum
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field, StringConstraints
from starlette.datastructures import State

from .. import home_net
from ..db.transaction import transaction
from ..spine import nina_computers, rigs
from ..startup import LOCAL_HOSTS
from .deps import get_db

router = APIRouter(prefix="/api/v1", tags=["settings"])

# The longest name of a computer. [D ADR 0055: it fits its row]
_NAME_MAX = 60


class Network(StrEnum):
    """Where an address of this machine is reached from."""

    HOME = "home"
    OTHER = "other"  # a VPN's or a virtual one
    TAILSCALE = "tailscale"
    HERE = "here"  # this PC alone, `ASTROLOG_HOST=127.0.0.1`


class PluginAddress(BaseModel):
    """An address to write in the plugin."""

    url: str
    network: Network


class NinaComputer(BaseModel):
    """A computer with N.I.N.A., its key told by the last four characters."""

    id: int
    name: str
    key_end: str
    heard_at: str | None = Field(description="Its last call, to the minute; null: never heard.")
    off_at: str | None = Field(description="Since when its key is off; null: on.")
    setup: str | None = Field(description="The setup of its last plan; null: none asked yet.")
    site: str | None = Field(description="The site of its last plan.")


class NinaLink(BaseModel):
    """The card "Computer col plugin"."""

    needs_key: bool = Field(
        description="False on a NAS without a password: the plugin's key may stay empty."
    )
    addresses: list[PluginAddress] = Field(
        description="Empty on the NAS: the address is the one the page is open at."
    )
    computers: list[NinaComputer]


class ComputerIn(BaseModel):
    """A computer to add."""

    name: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=_NAME_MAX)
    ]


class ComputerSwitch(BaseModel):
    """Its key on or off."""

    on: bool


class ComputerKey(BaseModel):
    """A key just made: whole this once."""

    name: str
    key: str


def _addresses(state: State) -> list[PluginAddress]:
    """Where this machine answers: the way out is the home network's, the rest another network."""
    if not state.token:
        return []
    if state.alone:
        return [PluginAddress(url=f"http://{LOCAL_HOSTS[0]}:{state.port}", network=Network.HERE)]
    out: list[PluginAddress] = []
    for a, tail in home_net.addresses():
        network = Network.TAILSCALE if tail else Network.OTHER if out else Network.HOME
        out.append(PluginAddress(url=f"http://{a}:{state.port}", network=network))
    return out


def _card(request: Request, conn: sqlite3.Connection) -> NinaLink:
    """The whole card, after a read or a write."""
    state = request.app.state
    names = rigs.titles(conn)
    setups = {key: names[r["id"]] for key, r in rigs.rigs_with_keys(conn)}
    return NinaLink(
        needs_key=bool(state.token) or state.account is not None,
        addresses=_addresses(state),
        computers=[
            NinaComputer(**c, setup=setups.get(c["rig_key"])) for c in nina_computers.every(conn)
        ],
    )


def _missing() -> HTTPException:
    """No computer with that id."""
    return HTTPException(status_code=404, detail={"code": "computer_not_found"})


@router.get("/settings/nina/computers", response_model=NinaLink)
def nina_link(request: Request, conn: sqlite3.Connection = Depends(get_db)) -> NinaLink:
    """Where the plugin calls, whether it needs a key, and the computers, in order of arrival."""
    return _card(request, conn)


@router.post("/settings/nina/computers", response_model=ComputerKey)
def add_computer(body: ComputerIn, conn: sqlite3.Connection = Depends(get_db)) -> ComputerKey:
    """Adds a computer and tells its key, whole this once. 409 `name_taken`."""
    try:
        with transaction(conn):
            key = nina_computers.add(conn, body.name)
    except nina_computers.NameTakenError as e:
        raise HTTPException(status_code=409, detail={"code": "name_taken"}) from e
    return ComputerKey(name=body.name, key=key)


@router.post("/settings/nina/computers/{computer_id}/key", response_model=ComputerKey)
def renew_computer_key(computer_id: int, conn: sqlite3.Connection = Depends(get_db)) -> ComputerKey:
    """A new key, whole this once: the old one stops at once, a computer turned off is on again.
    404 `computer_not_found`."""
    with transaction(conn):
        made = nina_computers.renew(conn, computer_id)
    if made is None:
        raise _missing()
    return ComputerKey(name=made[0], key=made[1])


@router.patch("/settings/nina/computers/{computer_id}", response_model=NinaLink)
def switch_computer(
    computer_id: int,
    body: ComputerSwitch,
    request: Request,
    conn: sqlite3.Connection = Depends(get_db),
) -> NinaLink:
    """Turns its key off, or on again as it was. 404 `computer_not_found`."""
    with transaction(conn):
        found = nina_computers.turn(conn, computer_id, body.on)
    if not found:
        raise _missing()
    return _card(request, conn)
