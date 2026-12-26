"""The plugin's errors and warnings of the night (notte-col-plugin.md par. 8)."""

from typing import Annotated, Any

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field

from ..clock import now_iso
from ..spine.focus_run import FocusPoint, FocusRun
from ..spine.night_events import NightEvent
from .plugin_values import Id, Instant, Number, Positive, Text, Whole, group


def _groups(value: object) -> list[Any]:
    """The groups of a list; empty for anything else."""
    return [x for x in value if isinstance(x, dict)] if isinstance(value, list) else []


class SentPoint(BaseModel):
    """A position tried by an autofocus."""

    position: Number = Field(default=None, alias="posizione")
    hfr: Positive = None


class SentFocus(BaseModel):
    """An autofocus from N.I.N.A.'s report."""

    position: Number = Field(default=None, alias="posizione", description="The one chosen.")
    hfr: Positive = Field(default=None, description="The curve's at that position.")
    r2: Number = Field(default=None, description="Of the curve used; null: the method has none.")
    filter: Text = Field(default=None, alias="filtro")
    temp_c: Number = Field(default=None, alias="temperatura_c")
    points: Annotated[list[SentPoint], BeforeValidator(_groups)] = Field(
        default_factory=list, alias="punti"
    )

    def run(self) -> FocusRun:
        """The autofocus to keep, its points from the lowest position."""
        points = [FocusPoint(p.position, p.hfr) for p in self.points if p.position is not None]
        points.sort(key=lambda p: p.position)
        return FocusRun(self.position, self.hfr, self.r2, self.filter, self.temp_c, tuple(points))


class SentEvent(BaseModel):
    """Body of `POST /stanotte/stato`: what happened to N.I.N.A.'s sequence."""

    model_config = ConfigDict(populate_by_name=True)

    id: Id = Field(description="The plugin's uuid: sent twice, the event counts once.")
    setup_id: Whole = None
    night_id: Text = Field(default=None, description="The plan's; null out of a plan.")
    project_id: Whole = Field(default=None, alias="progetto_id", description="The plan's.")
    block: Text = Field(default=None, alias="blocco", description="The block's `tipo`.")
    happened_at: Instant = Field(default=None, alias="quando_utc")
    kind: Text = Field(
        default=None,
        alias="tipo",
        description="`istruzione_fallita`, `dispositivo_scollegato`, ...: any text is kept.",
    )
    level: Text = Field(
        default=None, alias="livello", description="`info`, `avviso`, `errore`: any text is kept."
    )
    object_name: Text = Field(default=None, alias="oggetto")
    instruction: Text = Field(default=None, alias="istruzione")
    attempts: Whole = Field(
        default=None, alias="tentativi", description="Set in the instruction, not those made."
    )
    reason: Text = Field(default=None, alias="motivo", description="N.I.N.A.'s own message.")
    device: Text = Field(default=None, alias="dispositivo")
    outcome: Text = Field(
        default=None, alias="esito", description="Of a finished sequence: `completata`, `fermata`."
    )
    focus: Annotated[SentFocus | None, BeforeValidator(group)] = Field(
        default=None, alias="fuoco", description="Of `messa_a_fuoco` alone."
    )

    def event(self) -> NightEvent:
        """The row to keep, arrived now."""
        said = self.model_dump(exclude={"night_id", "focus"})
        focus = self.focus.run().text() if self.focus else None
        return NightEvent(**said, night_date=self.night_id, focus_json=focus, arrived_at=now_iso())
