"""Shapes of the night plan's routes: the plugin's in its contract's Italian words (aliases,
notte-col-plugin.md par. 6), the page's and the settings' in the API's English."""

from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from ..spine.night_plan import Action, NightKind
from ..spine.night_setup import FLIP_FIELDS, PROFILE_FIELDS, EndEvent, StartEvent
from ..spine.night_sky import LeftOut
from .models_nights import MoonThatNight
from .models_weather import SkyBandOut

# The plugin's words are its contract (par. 6): the code reads English, the wire Italian.
_WIRE = ConfigDict(populate_by_name=True, serialize_by_alias=True)
# Seconds and minutes of a step, never negative; a written 0 says "this setup has no such step".
# Past an hour a step, three the flip, a day between two autofocus: a typo that empties the plan.
_LONGEST_S, _LONGEST_MIN, _DAY_H = 3600, 180, 24  # [T] guards against typos
# seconds of a step of the night
_TIME = Field(default=None, ge=0, le=_LONGEST_S)
# minutes around the meridian flip
_MINUTES = Field(default=None, ge=0, le=_LONGEST_MIN)
# An offset past three hours would move the night to another event: the event is the choice.
_OFFSET = Field(default=None, ge=-180, le=180)  # [D notte-col-plugin.md par. 5: within 3 h]
# Camera temperature, wide against typos: a TEC cools at most ~45 C under the air, -50 needs a
# -5 frost; above +30 nothing cools. [C ZWO ASI183 manual v1.4: Delta T 40-45 C at 30 C ambient]
_COLDEST_C, _WARMEST_C = -50, 30
# Lowest Sun for dawn sky flats: the plugin's range (its SkyFlatsReader.cs).
_SUN_LOWEST_DEG = -20  # [D notte-col-plugin.md par. 6: -20 <= sole_deg < 0]

# Guide RMS the plugin takes, arcsec: outside it refuses the whole plan (its GuideLimitReader.cs).
_GUIDE_LOWEST, _GUIDE_HIGHEST = 0.5, 3.0  # [D notte-col-plugin.md par. 6: limite_guida]


class NightSetupIn(BaseModel):
    """A setup's night, written whole: a field not sent is cleared. Null: not written."""

    start_event: Literal["sunset", "civil", "nautical", "astronomical"] | None = Field(
        default=None, description="Avvio: tramonto, fine del civile, del nautico, dell'astronomico."
    )
    start_offset_min: int | None = _OFFSET
    end_event: Literal["astronomical", "nautical", "civil", "sunrise"] | None = Field(
        default=None, description="Fine: alba astronomica, nautica, civile, levata."
    )
    end_offset_min: int | None = _OFFSET
    cool_s: float | None = _TIME
    unpark_s: float | None = _TIME
    open_s: float | None = _TIME
    park_s: float | None = _TIME
    close_s: float | None = _TIME
    warm_s: float | None = _TIME
    slew_s: float | None = Field(
        default=None, ge=0, le=_LONGEST_S, description="Puntamento e centratura."
    )
    focus_s: float | None = _TIME
    filter_s: float | None = _TIME
    dither_s: float | None = Field(
        default=None, ge=0, le=_LONGEST_S, description="Dither col settle."
    )
    download_s: float | None = _TIME
    focus_every_h: float | None = Field(
        default=None, ge=0, le=_DAY_H, description="Un autofocus ogni; 0: mai."
    )
    flip_s: float | None = _TIME
    panel_s: float | None = _TIME
    flat_s: float | None = Field(
        default=None, ge=0, le=_LONGEST_S, description="Flat di un filtro."
    )
    flat_on: bool | None = Field(default=None, description="'Flat a fine notte'.")
    flip_pause_min: float | None = _MINUTES
    flip_after_min: float | None = _MINUTES
    flip_max_min: float | None = _MINUTES
    winter_temp_c: float | None = Field(
        default=None,
        ge=_COLDEST_C,
        le=_WARMEST_C,
        description="Temperatura della camera, dicembre-febbraio (sud: giugno-agosto).",
    )
    spring_temp_c: float | None = Field(
        default=None,
        ge=_COLDEST_C,
        le=_WARMEST_C,
        description="Temperatura della camera, marzo-maggio (sud: settembre-novembre).",
    )
    summer_temp_c: float | None = Field(
        default=None,
        ge=_COLDEST_C,
        le=_WARMEST_C,
        description="Temperatura della camera, giugno-agosto (sud: dicembre-febbraio).",
    )
    autumn_temp_c: float | None = Field(
        default=None,
        ge=_COLDEST_C,
        le=_WARMEST_C,
        description="Temperatura della camera, settembre-novembre (sud: marzo-maggio).",
    )
    sky_flat_sun_deg: float | None = Field(
        default=None,
        ge=_SUN_LOWEST_DEG,
        lt=0,
        description="Sole dei flat al cielo all'alba, gradi; null: -10.",
    )
    flat_panel: bool | None = Field(default=None, description="'Pannello flat', scritto a mano.")
    streak_px: int | None = Field(
        default=None,
        ge=1,
        le=50,  # [T] wide against typos
        description="NEO e comete: scia ammessa su un frame, pixel; null: automatica.",
    )
    field_pct: int | None = Field(
        default=None,
        ge=10,  # [T] under it no block is left
        le=100,  # [T] the whole of it
        description="NEO e comete: parte del lato corto del campo che possono attraversare.",
    )
    research_flip: bool | None = Field(
        default=None,
        description="'Flip al meridiano durante le serie di Ricerca'; null: No.",
    )
    guide_loss_pct: float | None = Field(
        default=None,
        ge=5,  # [T] under it the limit is the guiding of a perfect night
        le=100,  # [T] stars twice as wide
        description="Quanto la guida puo' allargare le stelle, per cento; null: 30.",
    )
    guide_limit_arcsec: float | None = Field(
        default=None,
        ge=_GUIDE_LOWEST,
        le=_GUIDE_HIGHEST,
        description="RMS totale della guida che ferma il frame, secondi d'arco; null: automatico.",
    )


class NightStepTime(BaseModel):
    """How long a step of the setup's night takes, measured by the plugin."""

    seconds: int = Field(description="What 9 of its last nights in 10 stay within.")
    nights: int = Field(description="The real nights behind it; 0: only the trial's sequence.")
    propose: bool = Field(description="The written number is far from it: the page offers it.")


class NightSetupOut(NightSetupIn):
    """The setup's night as written, and what its N.I.N.A. profile says beside it."""

    rig_id: int
    from_profile: dict[str, float | bool] = Field(
        description="The flip's fields and the flat panel the plugin has sent: they win over the "
        "written, read only."
    )
    auto: dict[str, float] = Field(
        description="What an empty field stands for, measured or else from the profile: "
        "'automatico (value)'. A field not here has no automatic value."
    )
    measured: dict[str, NightStepTime] = Field(
        description="The fields whose time the plugin has measured on this setup."
    )
    guide_at_least: bool = Field(
        description="The automatic guiding limit is its lowest, 1.5 times the usual guiding or "
        "0.8: the loss asked for less."
    )


class NightLimit(BaseModel):
    """A number's bounds as the PUT checks them; null: no bound on that side."""

    min: float | None
    min_in: bool = Field(description="True: the minimum itself is allowed.")
    max: float | None
    max_in: bool = Field(description="True: the maximum itself is allowed.")


class NightSetupRow(BaseModel):
    """A setup of Impostazioni > N.I.N.A.: id for the night routes, name, its line."""

    id: int
    name: str = Field(description="The setup's name as Attrezzatura titles it.")
    sub_line: str = Field(description="'mono / ruota 7 filtri', as the night plan's dropdown.")


class NightAuto(BaseModel):
    """What an empty field stands for: shown as 'automatico (value)' (plugin's accord 14/12)."""

    start_event: StartEvent
    end_event: EndEvent
    sky_flat_sun_deg: float


class NightSetups(BaseModel):
    """Answer of `/settings/setup/night`: every setup, the numbers' bounds, the empty fields."""

    setups: list[NightSetupRow] = Field(description="Every setup by name, open project or not.")
    limits: dict[str, NightLimit] = Field(description="Bounds of each bounded number field.")
    auto: NightAuto


class FilterTint(BaseModel):
    """A filter's colour in the app, `#rrggbb`."""

    model_config = _WIRE
    dark: str = Field(alias="scuro", description="On a dark ground.")
    light: str = Field(alias="chiaro", description="On a light ground.")


class WheelPlace(BaseModel):
    """A position of the setup's wheel and its filter, which the plugin shows read only."""

    model_config = _WIRE
    position: int = Field(alias="posizione", description="From 0.")
    name: str = Field(alias="nome", description="Its name in N.I.N.A.")
    filter: str | None = Field(alias="filtro", description="Null: empty, or not known.")
    to_confirm: bool = Field(alias="da_confermare", description="The user confirms it in Gear.")
    tints: list[FilterTint] = Field(
        alias="tinte",
        description="One: plain; more: oblique stripes in order; empty: grey, no known filter.",
    )


class PlannableSetup(BaseModel):
    """One setup of the dropdown: id to send back as `setup_id`, name, the line under it."""

    model_config = _WIRE
    id: int
    name: str = Field(alias="nome", description="The setup's name as Attrezzatura titles it.")
    sub_line: str = Field(alias="sotto", description="'mono / ruota 7 filtri', for the plugin.")
    colour: bool | None = Field(alias="colore", description="Null: the camera's type is unknown.")
    wheel: bool = Field(alias="ruota", description="A wheel chosen, or seen in the setup's frames.")
    wheel_slots: int | None = Field(
        alias="ruota_posti", description="Null: no filter wheel, or its slots not known."
    )
    places: list[WheelPlace] = Field(
        alias="filtri", description="The wheel's positions as N.I.N.A. last said them."
    )


class PlannableSetups(BaseModel):
    """Answer of `/stanotte/setup`."""

    setup: list[PlannableSetup] = Field(description="Setups with an open project, by name.")


class NinaFilter(BaseModel):
    """A position of the profile's wheel (N.I.N.A.'s `FilterInfo`)."""

    model_config = _WIRE
    position: int = Field(alias="posizione", ge=0, description="From 0, as N.I.N.A. numbers them.")
    name: str = Field(alias="nome")
    focus_offset: float | None = Field(default=None, alias="offset_fuoco", description="Not used.")


class NinaProfile(BaseModel):
    """What N.I.N.A.'s profile says: where it is, the wheel's filters, and the values kept per
    setup (`night_setup.Profile`): a key not sent keeps the last one, a null clears it
    (a panel: keeps it; the flip counts only whole)."""

    model_config = _WIRE
    lat: float | None = None
    lon: float | None = None
    filters: list[NinaFilter] | None = Field(
        default=None,
        alias="filtri",
        description="The wheel's positions; empty: no wheel; null: as last said.",
    )
    flat_panel: bool | None = Field(
        default=None, alias="pannello", description="Flat panel in the profile; null: the last one."
    )
    flip_pause_min: float | None = Field(default=None, alias="flip_pausa_prima_min")
    flip_after_min: float | None = Field(default=None, alias="flip_minuti_dopo")
    flip_max_min: float | None = Field(default=None, alias="flip_minuti_max")
    focus_steps: float | None = Field(default=None, alias="af_passi_iniziali")
    focus_exposure_s: float | None = Field(default=None, alias="af_posa_s")
    solve_exposure_s: float | None = Field(default=None, alias="risoluzione_posa_s")
    guide_settle_s: float | None = Field(default=None, alias="guida_assestamento_s")
    camera_temp_c: float | None = Field(default=None, alias="camera_temperatura_c")
    camera_cool_min: float | None = Field(default=None, alias="camera_raffreddamento_min")
    camera_warm_min: float | None = Field(default=None, alias="camera_riscaldamento_min")
    focal_mm: float | None = Field(default=None, alias="focale_mm")
    focal_ratio: float | None = Field(default=None, alias="rapporto_focale")
    pixel_um: float | None = None
    camera_bit: int | None = Field(default=None, description="Bits of the files it saves.")
    camera_gain: int | None = Field(default=None, description="The camera's now.")
    camera_offset: int | None = Field(default=None, description="Not used.")
    camera_e_adu: float | None = Field(
        default=None, description="Electrons a step of the saved file, at the gain of now."
    )

    def wheel(self) -> list[str] | None:
        """The wheel's names in the order of their positions; None: not said."""
        if self.filters is None:
            return None
        return [f.name for f in sorted(self.filters, key=lambda f: f.position)]

    def said(self) -> dict[str, float | None]:
        """The setup's values this ask carries."""
        return {
            k: getattr(self, k)
            for k in (*PROFILE_FIELDS, *FLIP_FIELDS, "flat_panel")
            if k in self.model_fields_set
        }


class PluginAsk(BaseModel):
    """The plugin's ask: `setup_id` from its dropdown; site and night optional."""

    model_config = _WIRE
    mode: Literal["auto"] = Field(default="auto", alias="modo")
    kind: NightKind = Field(default=NightKind.DEEPSKY, alias="notte")
    types: list[str] | None = Field(
        default=None,
        alias="tipi",
        description="Ricerca: the kinds of block wanted; absent, all; an unknown one is warned.",
    )
    setup_id: int | None = Field(default=None, ge=1)
    site_id: int | None = Field(default=None, alias="sito_id")
    night_id: str | None = Field(default=None, description="AAAA-MM-GG; absent: tonight.")
    profile: NinaProfile | None = Field(default=None, alias="nina")


class PluginRow(BaseModel):
    """A row of a band: `filtro` absent on a setup without a wheel."""

    model_config = _WIRE
    filter: str | None = Field(default=None, alias="filtro")
    exposure_s: float = Field(alias="posa_s")
    binning: int
    # The plugin's key stays Italian (notte-col-plugin.md par. 6).
    per_round: int = Field(ge=1, alias="pose_per_giro", title="Per round")  # glossario-ok


class PluginBand(BaseModel):
    """A stretch of a block with the same rows; never empty: an empty round ends at once."""

    model_config = _WIRE
    start: str = Field(alias="inizio")
    end: str = Field(alias="fine")
    rows: list[PluginRow] = Field(min_length=1, alias="righe")


class PluginBlock(BaseModel):
    """A block: `inizio` includes the change (slew, centre, focus); bands contiguous in order."""

    model_config = _WIRE
    kind: Literal[
        "oggetto",
        "stelle",
        "minimo",
        "transito",
        "variabile",
        "campagna",
        "supernova",
        "neo",
        "cometa",
    ] = Field(alias="tipo")
    project_id: int | None = Field(
        alias="progetto_id", description="The plugin sends it back; null in Ricerca."
    )
    name: str = Field(alias="nome")
    ra_deg: float
    dec_deg: float
    start: str = Field(alias="inizio")
    end: str = Field(alias="fine")
    bands: list[PluginBand] = Field(min_length=1, alias="fasce")
    guide: bool = Field(default=True, alias="guida", description="Ricerca only (par. 4).")
    flip: bool = Field(
        default=False, description="Ricerca only: the flip may fall in it, outside the event."
    )
    source: Literal["neocp", "mpc"] | None = Field(
        default=None,
        alias="sorgente",
        description="`neo` and `cometa` only: where the plugin reads the place of that instant; "
        "the coordinates here are the block's middle.",
    )
    streak_px: int | None = Field(
        default=None,
        ge=1,
        alias="strisciata_max_px",
        description="`neo` and `cometa` only: how far it may trail, pixels at the row's binning.",
    )
    dither: bool | None = Field(
        default=None,
        description="`neo` only: after each round of `pose_per_giro` frames, they are stacked.",
    )
    recentre_arcmin: int | None = Field(
        default=None,
        ge=1,  # [D notte-col-plugin.md par. 6: 1 to 10]
        le=10,  # [D notte-col-plugin.md par. 6: 1 to 10]
        alias="ricentro_arcmin",
        description="A series over two hours only: centred again past this drift.",
    )
    ready_from: str | None = Field(
        default=None,
        alias="preparazione",
        description="A series in one filter: from here the plugin points, focuses and measures the "
        "exposure; `inizio` is then the first frame's, without the change.",
    )
    exposure_most_s: int | None = Field(
        default=None,
        ge=3,  # [D notte-col-plugin.md par. 6: over an exposure of 2 s at least]
        alias="posa_max_s",
        description="A series only: the measured exposure never reaches it.",
    )
    peak_pct: int | None = Field(
        default=None,
        ge=20,  # [D notte-col-plugin.md par. 6: 20 to 80]
        le=80,  # [D notte-col-plugin.md par. 6: 20 to 80]
        alias="picco_pct",
        description="A series only: how full the star's brightest pixel is wanted.",
    )
    defocus: bool | None = Field(
        default=None,
        alias="sfocare",
        description="A series only: in focus the star fills its pixel in under 30 s, so the plugin "
        "puts it out of focus if it can. Never with `flip`; `posa_s` is safe in focus too.",
    )


class PluginEdge(BaseModel):
    """One end of the night: UTC instant, event used (null: the window's edge), offset."""

    model_config = _WIRE
    at_utc: str = Field(alias="ora_utc")
    event: str | None = Field(alias="evento")
    offset_min: int = Field(alias="scarto_min")


class PluginCamera(BaseModel):
    """The night's cooling; a null field is the N.I.N.A. profile's."""

    model_config = _WIRE
    temp_c: float | None = Field(alias="temperatura_c")
    cool_min: int | None = Field(ge=0, alias="raffreddamento_min")
    warm_min: int | None = Field(ge=0, alias="riscaldamento_min")


class PluginFlatRow(BaseModel):
    """One sky flat series: `filtro` absent on a setup without a wheel."""

    model_config = _WIRE
    filter: str | None = Field(default=None, alias="filtro")
    binning: int = Field(ge=1)


class PluginFlatSky(BaseModel):
    """Dawn sky flats (par. 6): the Sun altitude they start at, where to point, broad first."""

    model_config = _WIRE
    sun_deg: float = Field(ge=_SUN_LOWEST_DEG, lt=0, alias="sole_deg")
    altitude_deg: float = Field(gt=0, le=90, alias="altezza_deg")  # [D notte-col-plugin.md par. 6]
    # [D notte-col-plugin.md par. 6: 0 <= azimut_deg < 360]
    azimuth_deg: float = Field(ge=0, lt=360, alias="azimut_deg", description="East of north.")
    series: list[PluginFlatRow] = Field(min_length=1, alias="serie")


class PluginGuideLimit(BaseModel):
    """Where a frame is stopped: total guide RMS, looked at from this many guide steps."""

    model_config = _WIRE
    rms_arcsec: float = Field(ge=_GUIDE_LOWEST, le=_GUIDE_HIGHEST)
    min_points: int = Field(ge=3, le=60, alias="punti_minimi")  # [D the plugin's GuideLimitReader]


class PluginNight(BaseModel):
    """Start and end, null for a night without dark; camera always sent, null: it does not cool."""

    model_config = _WIRE
    kind: Literal["deepsky", "ricerca"] = Field(
        alias="tipo", description="Always the ask's one (par. 6)."
    )
    night_id: str = Field(description="AAAA-MM-GG of the evening; the plugin sends it back.")
    start: PluginEdge | None = Field(alias="avvio")
    end: PluginEdge | None = Field(alias="fine")
    camera: PluginCamera | None
    guide_limit: PluginGuideLimit | None = Field(
        alias="limite_guida", description="Null: no limit, too few nights to know the setup."
    )


class PluginPlan(BaseModel):
    """The plan the plugin reads (par. 6): instants with their offset, ready Italian warnings."""

    model_config = _WIRE
    night: PluginNight = Field(alias="notte")
    blocks: list[PluginBlock] = Field(alias="blocchi")
    flat: bool = Field(description="'Flat a fine notte' of the setup.")
    flat_sky: PluginFlatSky | None = Field(alias="flat_cielo", description="Null: no sky flats.")
    warnings: list[str] = Field(alias="avvisi")


class TrialNight(BaseModel):
    """When the trial of the setup's times runs; null start and end: nothing to do tonight."""

    model_config = _WIRE
    kind: Literal["prova"] = Field(alias="tipo")
    night_id: str = Field(description="AAAA-MM-GG of the evening; the plugin sends it back.")
    start: str | None = Field(alias="inizio")
    end: str | None = Field(alias="fine", description="The last block's end; then park and roof.")
    sun_most_deg: float = Field(
        lt=0, alias="sole_max_deg", description="Nothing opens nor moves with the Sun over it."
    )
    dithers: int = Field(ge=1, le=10, alias="dither_n")  # [D notte-col-plugin.md par. 8: 1 to 10]
    camera: None = Field(description="Always null: nothing is cooled.")
    guide_limit: None = Field(alias="limite_guida", description="Always null: no frames.")


class TrialBlock(BaseModel):
    """A pointing of the trial, J2000: a place of the sky, no object."""

    model_config = _WIRE
    kind: Literal["prova"] = Field(alias="tipo")
    project_id: None = Field(alias="progetto_id", description="Always null.")
    name: str = Field(alias="nome")
    ra_deg: float
    dec_deg: float
    start: str = Field(alias="inizio")
    end: str = Field(alias="fine")
    flip: bool = Field(description="The last one's: N.I.N.A.'s flip comes minutes after the slew.")


class TrialPlan(BaseModel):
    """The trial of the setup's times (par. 8): 2 or 3 blocks, or none and a warning says why."""

    model_config = _WIRE
    night: TrialNight = Field(alias="notte")
    blocks: list[TrialBlock] = Field(alias="blocchi")
    flat: Literal[False]
    flat_sky: None = Field(alias="flat_cielo", description="Always null.")
    warnings: list[str] = Field(alias="avvisi")


class PageAsk(BaseModel):
    """The page's ask: which plan, which action, and what the action needs."""

    setup_id: int | None = Field(default=None, ge=1)
    site_id: int | None = None
    night_id: str | None = None
    action: Action = Action.OPEN
    block_id: str | None = Field(default=None, description="put (drag, stretch), remove, rounds.")
    project_id: int | None = Field(default=None, description="put: a new block's project.")
    panel: int = 0
    start: AwareDatetime | None = Field(default=None, description="put: with its offset.")
    end: AwareDatetime | None = None
    filter_key: str | None = Field(
        default=None, description="rounds: a row the block shoots, else 422 bad_rounds."
    )
    frames: int | None = Field(default=None, ge=1, description="rounds: frames per round tonight.")


class Row(BaseModel):
    """A row of a band with its frames per round."""

    filter_key: str
    filter: str | None
    passband: str | None = Field(description="The filter's canonical passband: its colour.")
    exposure_s: float
    binning: int
    per_round: int


class Band(BaseModel):
    """A stretch of a block where the same rows shoot."""

    start: str
    end: str
    rows: list[Row]


class Times(BaseModel):
    """A count's part: how many and each one's seconds."""

    n: int
    s: float


class CountRow(BaseModel):
    """A filter's frames in the block."""

    filter: str | None
    passband: str | None = Field(description="The filter's canonical passband: its colour.")
    frames: int
    exposure_s: float
    length_s: int = Field(description="Frames by exposure: the filter's piece of the block's bar.")


class Count(BaseModel):
    """'Ha 12 x 300 s / dither 4 x 34 s / filtro 8 s / autofocus 1 x 3 min': null, not written."""

    rows: list[CountRow]
    dither: Times | None
    download: Times | None
    filter_change: Times | None
    autofocus: Times | None
    flip_s: float | None
    length_s: int = Field(description="The block's length.")
    used_s: int = Field(description="The parts' sum: the count's total.")
    idle_s: int = Field(description="What the block leaves empty: under a round in each band.")


class Why(BaseModel):
    """A reason of the block's hour; the page words it."""

    kind: Literal[
        "transit", "setting", "horizon", "ceiling", "twilight", "moon_first", "moon_after"
    ]
    at: str | None
    first: list[str]
    then: list[str]
    altitude_deg: int | None


class Conflict(BaseModel):
    """A broken rule, in red; the page words it."""

    kind: Literal["overlap", "below", "horizon", "ceiling", "moon", "flip_pause"]
    at: str | None
    other: str | None
    moon_deg: int | None
    need_deg: int | None
    altitude_deg: int | None


class Flip(BaseModel):
    """The flip zone: the pause before the transit to the latest flip after it."""

    transit: str
    start: str
    end: str
    length_s: float | None


class AltitudePoint(BaseModel):
    """The block's object at one instant of its curve."""

    at: str
    deg: float


class Block(BaseModel):
    """A planned block with all it holds."""

    id: str
    kind: Literal["oggetto", "stelle"]
    project_id: int
    panel: int
    panels: int
    name: str
    start: str
    end: str
    by_hand: bool
    colour: int = Field(description="Its project's, as `Proposal.colour`.")
    rounds_changed: bool = Field(
        description="'cambiati per stanotte': a row's frames per round written for tonight unlike "
        "the project's."
    )
    transit: str | None = Field(description="The meridian, only when it falls inside the block.")
    bands: list[Band]
    count: Count
    why: list[Why]
    conflicts: list[Conflict]
    flip: Flip | None
    altitude: list[AltitudePoint] = Field(description="On the night's grid, start to end.")


class ToShoot(BaseModel):
    """A filter's seconds still to shoot, margin included."""

    filter_key: str
    filter: str | None
    passband: str | None = Field(description="The filter's canonical passband: its colour.")
    s: int


class MoonBandSpan(BaseModel):
    """A Moon band's seconds it may shoot tonight, from and to; bands in the rows' order."""

    band: str
    filter: str | None = Field(
        description="The narrow band's first filter, the pill's 'Ha si''; null: broad, OIII."
    )
    exposure_s: int | None = Field(
        description="Ore di posa of the band's rows (ADR 0034); `null` without a forecast for "
        "every second they may shoot: `PagePlan.forecast` says whether the night has one."
    )
    start: str | None
    end: str | None
    moon_deg: int | None = Field(
        description="'Luna a 74 gradi': nearest while the Moon counts in the night; null: never."
    )
    need_deg: int = Field(description="'servono 45 gradi': the band's Moon distance tonight.")
    moon_ok: bool = Field(description="The green sign: far enough, or the Moon never counts.")


class Proposal(BaseModel):
    """'Cosa si fa stanotte': one project, in the proposals' order."""

    project_id: int
    name: str
    closes_weeks: int | None = Field(
        description="'ultime 3 settimane nei mesi buoni': weeks left in its last good month, "
        "rounded up; null: tonight's month is not its last."
    )
    colour: int = Field(description="Index in the page's project palette, in the proposals' order.")
    exposure_s: int | None = Field(
        description="Ore di posa: the seconds it may shoot, each by the forecast's transparency "
        "(ADR 0034); `null` where a second has no forecast ('ore di posa senza previsione')."
    )
    to_shoot: list[ToShoot]
    drop_s: int = Field(description="Dropped on the timeline it lasts this: to shoot, 2 h at most.")
    moon_bands: list[MoonBandSpan]
    planned: bool
    panels: int
    panels_planned: int
    moon_ok: bool = Field(description="The Moon pill's sign: every band far enough from it.")
    moon_deg: int | None = Field(description="Its nearest Moon in the dark; null, Moon down.")
    narrow_from: str | None = Field(
        description="'dalle 23:43 consigliata banda stretta': the first dark instant it is up and "
        "its broadband rows may not shoot; null without broadband rows or when they may all night."
    )
    narrow_all_night: bool = Field(description="'tutta la notte consigliata banda stretta'.")


class SetupBlocks(BaseModel):
    """A setup of the dropdown: 'FRA400, 4 blocchi' and its line 'mono, ruota 7 filtri'; with
    no open project every setup is listed (board v100, nessun progetto)."""

    setup_id: int
    name: str = Field(description="The setup's name, as the plugin's dropdown.")
    sub_line: str = Field(description="'mono / ruota 7 filtri': the line under the dropdown.")
    blocks: int | None = Field(description="Its saved plan's blocks that night; null: none saved.")


class WeatherStretch(BaseModel):
    """One stretch of the timeline's Meteo row: unbroken hours with one word."""

    start: str
    end: str
    verdict: Literal["go", "marginal", "nogo", "unknown"] = Field(
        description="The hours' word on the night's thresholds (ADR 0034); `unknown` without "
        "their clouds."
    )


class Totals(BaseModel):
    """Seconds of the night by part."""

    dark_s: int
    planned_s: int
    overhead_s: int = Field(description="Start, a change per block, closing and flats; 0 empty.")
    free_s: int = Field(description="The dark left: dark less planned less overhead, never < 0.")
    flat: bool


class Edge(BaseModel):
    """One end of the night: the event asked, the one used (null: the window's edge)."""

    asked: str
    event: str | None
    offset_min: int
    at: str
    flat_cut: bool = Field(description="The end moved up to the dawn sky flats.")


class NightVerdict(BaseModel):
    """'notte buona, 6 h 10 di posa su 9 h di buio': the Meteo's summary of the night."""

    verdict: Literal["go", "marginal", "nogo"] | None
    exposure_s: int | None
    dark_s: int


class Span(BaseModel):
    """From and to, in the site's zone."""

    start: str
    end: str


class MoonPoint(BaseModel):
    """The Moon at one instant; `counts` above the Moon rule's floor: dashed on the page."""

    at: str
    alt_deg: float
    counts: bool


class PlanMoon(MoonThatNight):
    """The Moon row: lit at midnight as the Nights' Moon (one shape for one fact), and its curve
    on the axis."""

    track: list[MoonPoint]


class ShootingSpan(BaseModel):
    """A stretch of the dark by the Moon rule (ADR 0034): the strip under the axis."""

    start: str
    end: str
    kind: Literal["broad", "marginal", "narrow"] = Field(
        description="'banda larga', 'banda larga al limite', 'consigliata banda stretta'."
    )


class PartStep(BaseModel):
    """A step of a part; `n` the filters for the flats."""

    step: Literal["cool", "unpark", "open", "slew", "focus", "park", "close", "flat", "warm"]
    s: float | None = Field(description="Seconds. Null: not written, said without a time.")
    n: int | None


class Part(BaseModel):
    """Start, a change before a block, closing: drawn dashed, with its steps."""

    kind: Literal["start", "change", "close"]
    start: str
    end: str
    written: bool = Field(description="Some step has minutes: drawn; else only said.")
    steps: list[PartStep]


class SharedPlan(BaseModel):
    """What the Deep sky and the Ricerca page both show: setup, site, night, timeline, stamps."""

    setup_id: int | None = Field(
        description="The plan's setup: the one asked, else the dropdown's first; null without "
        "any setup."
    )
    setups: list[SetupBlocks] = Field(
        description="The dropdown. Deep sky: the setups with open projects, with none every "
        "setup; Ricerca: every setup."
    )
    other_site_id: int | None = Field(
        description="The site where the same setup and night have blocks in the other plan too, "
        "Deep sky or Ricerca, this site first: the telescope is one. Null without, and on the "
        "Deep sky page with Ricerca switched off."
    )
    site_id: int
    site: str = Field(description="The site's name for the night's line.")
    night: str
    nights: list[str] = Field(description="The strip: tonight and the Meteo's nights after.")
    verdict: NightVerdict | None = Field(description="Null without the night's forecast.")
    start: Edge | None
    end: Edge | None
    dark_returns: str | None
    axis: Span | None = Field(description="The timeline: the app's night chart; null, no night.")
    sky_bands: list[SkyBandOut] = Field(description="The Sun's bands cut to the axis.")
    moon: PlanMoon | None
    shooting: list[ShootingSpan] = Field(description="The dark only; none without a night.")
    parts: list[Part] = Field(description="Steps not zero, unwritten without minutes; none empty.")
    has_dark: bool = Field(
        description="Whether the night has dark: no proposal says 'niente buio' or 'nessuno alto'."
    )
    can_compose: bool = Field(
        description="Whether 'Rifai' and 'Completa il piano' do anything: dark and proposals."
    )
    forecast: Literal["known", "no_forecast"] = Field(
        description="Whether the site has a forecast for the night: without, the Meteo row says "
        "'Previsione non disponibile' and no proposal has Ore di posa."
    )
    weather: list[WeatherStretch] = Field(
        description="The Meteo row, noon to noon; the page draws the part on its timeline. "
        "Never a conflict, and never in the plugin's plan."
    )
    totals: Totals
    missing_times: list[str] = Field(description="Setup fields not written: 'Scrivi i tempi'.")
    revertible: bool
    changed_at: str | None
    requested_at: str | None = Field(
        description="'Chiesto dal plugin alle', in the site's zone as every instant of the plan."
    )
    changed_after_request: bool = Field(description="'Cambiato dopo la richiesta'.")


class PagePlan(SharedPlan):
    """The whole Deep sky plan for the page; without open projects the night alone (sky, Moon,
    axis, bands, verdict) with the setups' dropdown, nothing saved."""

    has_projects: bool = Field(
        description="The plan's setup has open projects; false: 'Nessun progetto ancora'."
    )
    blocks: list[Block]
    proposals: list[Proposal]
    rounds_min: int = Field(description="Where the editor's - stops; less is `bad_rounds`.")
    rounds_max: int = Field(description="Where the editor's + stops; more is `bad_rounds`.")
    dropped: int = Field(
        description="Saved blocks of projects finished or done, or past the night's end."
    )
    left_out: list[LeftOut] = Field(
        description="A word per project, said by the page: `no_goal`, `no_framing` are out of the "
        "plan, `no_filter` is in it with a row without filter on a setup with a wheel."
    )
    idle: Literal["no_dark", "no_hours", "none_high", "covered", "too_short"] | None = Field(
        description="Why there is no proposal, as the plugin's plan says it; null: there is one, "
        "or every project is in `left_out`."
    )
