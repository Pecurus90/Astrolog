"""The plugin's errors and warnings of the night (notte-col-plugin.md par. 8)."""

from pydantic import BaseModel, ConfigDict, Field

from ..clock import now_iso
from ..spine.night_events import NightEvent
from .plugin_values import Id, Instant, Text, Whole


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

    def event(self) -> NightEvent:
        """The row to keep, arrived now."""
        said = self.model_dump(exclude={"night_id"})
        return NightEvent(**said, night_date=self.night_id, arrived_at=now_iso())
