"""The page of Statistics (docs/domini/statistiche.md): the cards' shapes are those that compute
them (`spine/stats_*.py`), here only what holds them together."""

from pydantic import BaseModel, Field

from ..spine.stats_facts import StatsRig, StatsSite
from ..spine.stats_quality import StatsSky
from ..spine.stats_year import (
    StatsCalendar,
    StatsFilters,
    StatsGlance,
    StatsRigUse,
    StatsVolumes,
)


class StatsChosen(BaseModel):
    """What the page shows, with every choice left open resolved."""

    site: int
    year: int | None = Field(description="Null: every year together.")
    compare: int | None = Field(description="The year beside it; null: none.")
    rig: int | None = Field(description="Null: every setup.")


class StatsChoices(BaseModel):
    """What can be chosen at the site."""

    sites: list[StatsSite] = Field(description="Those with nights, home first.")
    years: list[int] = Field(description="The years with nights, oldest first.")
    rigs: list[StatsRig] = Field(description="Most hours first.")
    today: str = Field(description="Tonight's date at the site.")


class StatsBortle(BaseModel):
    """The site's measured Bortle, by the site's own rule; null class: too few nights."""

    bortle: int | None
    nights: int
    months: int
    propose: bool = Field(description="The site has another class, or none: Settings offers it.")


class StatisticsOut(BaseModel):
    """Statistics of a site; without nights only `choices`, empty."""

    choices: StatsChoices
    chosen: StatsChosen | None = None
    measured: bool = Field(default=False, description="Some frame of the site is measured.")
    glance: StatsGlance | None = None
    calendar: StatsCalendar | None = None
    volumes: StatsVolumes | None = None
    filters: StatsFilters | None = None
    rigs: list[StatsRigUse] = Field(default_factory=list)
    sky: StatsSky | None = None
    bortle: StatsBortle | None = None
