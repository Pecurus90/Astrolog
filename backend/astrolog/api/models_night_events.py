"""The plugin's errors and warnings of the night (notte-col-plugin.md par. 8)."""

from typing import Annotated, Any

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field

from ..clock import now_iso
from ..spine.focus_run import FocusPoint, FocusRun
from ..spine.night_events import NightEvent
from ..spine.night_steps import NightStep
from .plugin_values import Exposure, Flag, Id, Instant, Number, Positive, Text, Whole, group

# The kind of event that measures a step of the night: kept apart, no line of the diary.
_STEP_DONE = "passo_finito"
# An event's fields that only a finished step has.
_STEP_FIELDS = (
    "step", "started_at", "duration_s", "tries", "distance_deg", "filter_name", "filter_from",
    "trial",
)  # fmt: skip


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


class SentClock(BaseModel):
    """N.I.N.A.'s clock against a time server's; every field null: not measured."""

    error_s: Number = Field(
        default=None, alias="errore_s", description="The computer's hour less the server's."
    )
    precision_s: Positive = Field(default=None, alias="precisione_s")
    vote: Text = Field(default=None, alias="voto", description="Shown, never judged.")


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
        description="`istruzione_fallita`, `dispositivo_scollegato`, `copia_fallita`, ...: any"
        " text is kept.",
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
    clock: Annotated[SentClock | None, BeforeValidator(group)] = Field(
        default=None,
        alias="orologio",
        description="Of `orologio` alone, one each start; it may come after the sequence's end.",
    )
    step: Text = Field(
        default=None,
        alias="passo",
        description="From here on, of `passo_finito` alone: `puntamento`, `autofocus`, ...: any "
        "text is kept.",
    )
    started_at: Instant = Field(default=None, alias="inizio_utc")
    duration_s: Exposure = Field(default=None, alias="durata_s")
    tries: Whole = Field(default=None, alias="tentativi_fatti", description="Those made.")
    distance_deg: Positive = Field(default=None, alias="distanza_deg")
    filter_name: Text = Field(default=None, alias="filtro", description="The one it ends on.")
    filter_from: Text = Field(default=None, alias="filtro_da")
    trial: Flag = Field(
        default=None, alias="prova", description="From the sequence that only measures the times."
    )

    def event(self) -> NightEvent:
        """The row to keep, arrived now."""
        said = self.model_dump(exclude={"night_id", "focus", "clock", *_STEP_FIELDS})
        clock = self.clock or SentClock()
        focus = self.focus.run().text() if self.focus else None
        return NightEvent(
            **said,
            night_date=self.night_id,
            focus_json=focus,
            clock_error_s=clock.error_s,
            clock_precision_s=clock.precision_s,
            clock_vote=clock.vote,
            arrived_at=now_iso(),
        )

    def finished_step(self) -> NightStep | None:
        """The finished step this event tells; None: it is another event."""
        if self.kind != _STEP_DONE:
            return None
        return NightStep(
            id=self.id,
            night_date=self.night_id,
            step=self.step,
            started_at=self.started_at or self.happened_at,
            duration_s=self.duration_s,
            attempts=self.tries,
            distance_deg=self.distance_deg,
            filter_name=self.filter_name,
            filter_from=self.filter_from,
            trial=bool(self.trial),
            arrived_at=now_iso(),
        )
