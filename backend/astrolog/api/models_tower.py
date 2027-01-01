"""The control tower's answers (notte-col-plugin.md par. 8): every instant in the site's zone, codes
where the page writes a sentence."""

from pydantic import BaseModel, ConfigDict, Field

from ..spine.tower import State, TowerObject
from ..spine.tower_live import TowerExposure, TowerGuide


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
    hfr_px: float | None = Field(description="Of an autofocus: the curve's at its position.")
    position: float | None = Field(description="Of an autofocus: the position chosen.")
    clock_error_s: float | None = Field(
        description="Of N.I.N.A.'s clock: the computer's hour less the server's; null: unmeasured."
    )
    clock_precision_s: float | None
    clock_vote: str | None = Field(description="The plugin's `voto` of the clock.")
    clock_unreliable: list[str] = Field(
        description="The night's objects whose hour this clock makes unreliable."
    )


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
    background_adu: float | None = Field(description="N.I.N.A.'s median.")


class TowerFocus(BaseModel):
    """The night's last autofocus, from N.I.N.A.'s report."""

    at: str
    position: float | None
    hfr_px: float | None
    r2: float | None = Field(description="Null: its method has none.")
    filter: str | None
    temp_c: float | None


class TowerGear(BaseModel):
    """The equipment; null: no such device, or it does not say. The codes are the plugin's."""

    model_config = ConfigDict(from_attributes=True)

    camera_temp_c: float | None
    cooler_pct: float | None
    mount: str | None
    side: str | None = Field(description="The driver's pointing state, not the tube's side.")
    dew_margin_c: float | None = Field(description="Air less dew point.")
    dew_risk: bool = Field(
        default=False, description="Dew forms at this margin under a clear, still sky."
    )
    disk_free_gb: float | None = Field(description="GiB, as Windows says GB.")
    disk_short: bool = Field(description="The frames still planned tonight do not fit.")
    roof: str | None
    safe: bool | None


class TowerPicture(BaseModel):
    """The last frame's picture, at `/tower/{setup_id}/picture`."""

    frame_id: str = Field(description="Changes with the picture.")
    at: str
    filter: str | None
    exposure_s: float | None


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
    since: str | None = Field(
        description="When it paused, ended or went offline; null in the other states."
    )
    heard_at: str | None = Field(description="Its last news: a frame, an event, the plan's ask.")
    silent_min: int | None = Field(
        description="Minutes without news; null unless `silent` or `offline`."
    )
    kind: str | None = Field(description="The `tipo` of the block going on.")
    object: str | None
    plan: TowerPlan | None
    altitude_deg: float | None
    flip_at: str | None = Field(description="The flip of the block going on, if still to come.")
    frames: int
    last_frame: TowerFrame | None
    live: bool = Field(description="A status arrived within the last three it may send.")
    closed_at: str | None = Field(description="N.I.N.A. closed by its user, nothing after.")
    waits_until: str | None = Field(description="The end of an instruction that waits.")
    star_lost_at: str | None = Field(description="Null unless the guide star is lost now.")
    exposure: TowerExposure | None = Field(description="Going on now.")
    guide: TowerGuide | None = Field(description="Now; null: no guider, or no live status.")
    focus: TowerFocus | None
    gear: TowerGear | None = Field(description="Now, or as last told that night.")
    gear_at: str | None
    picture: TowerPicture | None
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
    offline_min: int | None = Field(
        description="Two setups or more and none answers: minutes since the last one did."
    )
    cards: list[TowerCard]
    diary: list[DiaryEntry] = Field(description="Of `night`, all setups, the latest first.")


class TowerHead(BaseModel):
    """The round mark in the frame."""

    connected: bool = Field(description="A computer with the plugin is on, or has called.")
    working: int = Field(description="Setups shooting now.")


class DiarySetup(BaseModel):
    """A setup of a night's diary."""

    setup_id: int
    name: str


class NightDiary(BaseModel):
    """A saved night's diary."""

    setups: list[DiarySetup]
    entries: list[DiaryEntry] = Field(description="All setups, the latest first.")
