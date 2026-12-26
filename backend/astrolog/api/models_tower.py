"""The control tower's answers (notte-col-plugin.md par. 8): every instant in the site's zone, codes
where the page writes a sentence."""

from pydantic import BaseModel, ConfigDict, Field

from ..spine.tower import State, TowerObject


class TowerEntry(BaseModel):
    """A line of the diary, or a card's last error: the plugin's words as they came."""

    model_config = ConfigDict(from_attributes=True)

    at: str
    kind: str | None = Field(description="The plugin's `tipo`, or `object`: a new one began.")
    level: str | None
    object: str | None
    instruction: str | None
    reason: str | None = Field(description="N.I.N.A.'s own message.")
    device: str | None
    outcome: str | None


class DiaryEntry(TowerEntry):
    """A diary line with whose it is."""

    setup_id: int


class TowerFrame(BaseModel):
    """A frame's measures as N.I.N.A. took them; null: it did not say."""

    at: str
    filter: str | None
    passband: str | None
    exposure_s: float | None
    hfr_px: float | None
    star_count: int | None
    guide_rms_arcsec: float | None
    guide_ra_arcsec: float | None
    guide_dec_arcsec: float | None
    sensor_temp_c: float | None


class TowerRow(BaseModel):
    """A filter of the block going on."""

    filter: str | None = Field(description="Null: no wheel, or a row without its filter.")
    passband: str | None
    exposure_s: float
    done: int = Field(description="Frames announced since the block began.")
    frames: int = Field(description="Frames that fit the block.")
    percent: float = Field(description="0 to 100, done of `frames`.")


class TowerPlan(BaseModel):
    """The block going on, as N.I.N.A. asked it."""

    ends_at: str
    rows: list[TowerRow]
    done_s: float
    planned_s: float
    percent: int = Field(description="0 to 100.")


class TowerNext(BaseModel):
    """What comes next."""

    at: str
    kind: str = Field(description="`flip`, `block` or `end`.")
    object: str | None


class TowerCard(BaseModel):
    """A setup's last night with news."""

    setup_id: int
    name: str
    site: str | None = Field(description="Null: no plan asked for that night.")
    night: str
    tonight: bool
    state: State
    since: str | None = Field(description="When it paused or ended; null in the other states.")
    heard_at: str | None = Field(description="Its last news: a frame, an event, the plan's ask.")
    silent_min: int | None = Field(description="Minutes without news; null unless `silent`.")
    kind: str | None = Field(description="The `tipo` of the block going on.")
    object: str | None
    plan: TowerPlan | None
    altitude_deg: float | None
    flip_at: str | None = Field(description="The flip of the block going on, if still to come.")
    frames: int
    last_frame: TowerFrame | None
    next: list[TowerNext]
    objects: list[TowerObject]
    exposure_s: float = Field(description="All the night's frames together.")
    last_error: TowerEntry | None
    last_warning: TowerEntry | None


class Tower(BaseModel):
    """The page."""

    now: str
    night: str | None = Field(description="The latest night told; null without cards.")
    tonight: bool = Field(description="A card is tonight's.")
    shooting: int
    cards: list[TowerCard]
    diary: list[DiaryEntry] = Field(description="Of `night`, all setups, the latest first.")


class TowerHead(BaseModel):
    """The round mark in the frame."""

    connected: bool = Field(description="A computer with the plugin is on, or has called.")
    working: int = Field(description="Setups shooting now.")
