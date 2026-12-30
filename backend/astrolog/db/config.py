"""User preferences and factory defaults over closed keys. The type belongs to the key, not to the
look of the value: a user named "2024" stays text."""

import sqlite3
from dataclasses import dataclass
from datetime import date
from typing import Any, NamedTuple

from ..clock import now_iso
from ..levels import MOON_BRIGHT_PCT, MOON_GREY_PCT, MoonRule
from ..twilight import RISESET_DEG


class Key(NamedTuple):
    """One preference key: the type of its value, the factory value and where that value comes
    from."""

    kind: type
    factory: str | int | None
    # where the factory value comes from: a public convention or a product choice
    source: str


def _fraction(pct: float) -> str:
    """ING writes the Moon as a lit fraction: 25 -> "0,25", Italian comma."""
    return f"{pct / 100:.2f}".replace(".", ",")


_SPOT = "Sky & Telescope, da JUPOS"  # where the Red Spot's place comes from
_YOURS = "nessuna convenzione: scegli tu"  # source of a factory value no convention fixes
# Frames shot beyond each hundred asked, the rejects' margin.
# [C Target Scheduler, Exposure Throttle: 125% of the desired exposures are taken]
_MARGIN_PCT = 125 - 100
# Every preference key: its type, factory value and where that value comes from.
KEYS: dict[str, Key] = {
    "user_name": Key(str, None, "lo dice l'utente nel wizard"),
    "language": Key(str, "it", "la lingua in cui l'app si costruisce; l'inglese e' la seconda"),
    "onboarding_done_at": Key(str, None, "il timbro del primo avvio: un fatto, non un'euristica"),
    "offers_later_at": Key(
        str, None, "il timbro di 'Decido dopo' sulla domanda dei progetti finiti: un fatto"
    ),
    "astap_path": Key(
        str,
        None,
        "dove sta il solver, quando l'app non lo trova da sola. Lo dichiara l'utente nel primo"
        " avvio o nelle Impostazioni, e vince sulla ricerca automatica: e' la via d'uscita"
        " quando quella sbaglia (una copia vecchia, un nome diverso)",
    ),
    "sky_service_key": Key(
        str,
        None,
        "la chiave personale del servizio che stima il cielo: gratuita, chiesta con una email"
        " all'autore. Senza, la luminosita' si misura o si sceglie: l'app funziona uguale",
    ),
    "meteoblue_key": Key(
        str,
        None,
        "la chiave personale di Meteoblue, per il seeing ora per ora: gratuita, chiesta sul loro"
        " sito. Senza, il seeing non c'e': il resto del meteo funziona uguale",
    ),
    "campaigns_key": Key(
        str,
        None,
        "la chiave personale del Target Tool dell'AAVSO, per le campagne della Ricerca: gratuita,"
        " sul loro sito. Senza, le campagne non ci sono: gli altri tipi funzionano uguale",
    ),
    "weather_model": Key(
        str,
        "best_match",
        "il modello della previsione: di fabbrica quello che Open-Meteo sceglie per il posto",
    ),
    "weather_opens": Key(str, "deep_sky", "la prima delle due viste del Meteo nella tavola v139"),
    "moon_good_pct": Key(
        int,
        int(MOON_GREY_PCT),
        "banda larga buona con la Luna sotto questa percentuale, come il buio dell'osservatorio"
        f" ING (illuminata sotto lo {_fraction(MOON_GREY_PCT)})",
    ),
    "moon_limit_pct": Key(
        int,
        int(MOON_BRIGHT_PCT),
        "banda larga al limite fino a questa percentuale, poi consigliata banda stretta:"
        f" il grigio di ING (fino allo {_fraction(MOON_BRIGHT_PCT)})",
    ),
    "moon_above_deg": Key(
        int,
        0,  # [C USNO RST_defs: rise and set at -0.833 degrees]
        "la Luna conta da questa altezza: 0 e' quando sorge (ADR 0034); -5 la rete TESS, che"
        " sotto non la sente; 5 e 10 nessuna convenzione",
    ),
    # [C AAVSO, IRAF: airmass 2, 30 degrees]
    "planner_alt_deg": Key(int, 30, "massa d'aria 2 (AAVSO, IRAF)"),
    # [P docs/domini/planner.md] one hour
    "planner_min_min": Key(int, 60, "nessuna convenzione: scegli tu"),
    # [P docs/domini/planner.md] two thirds
    "planner_season_pct": Key(int, 67, "nessuna convenzione: scegli tu (due terzi)"),
    # [P docs/domini/planner.md] three hours on the 15th
    "planner_month_min": Key(int, 180, "nessuna convenzione: scegli tu"),
    "planner_twilight": Key(
        str,
        "astronomical",
        "banda stretta: buio astronomico o crepuscolo nautico, come Target Scheduler; la banda"
        " larga resta al buio astronomico",
    ),
    # Crea's start (planner.md, "Crea"; tavola v84 Impostazioni:610-616): hours of a new project,
    # poses, the scheme's weights, Frame per le stelle.
    "planner_new_min": Key(int, 600, _YOURS),  # [P docs/domini/planner.md]
    "planner_broad_s": Key(int, 120, _YOURS),  # [P docs/domini/planner.md]
    "planner_narrow_s": Key(int, 300, _YOURS),  # [P docs/domini/planner.md]
    "planner_lrgb_l": Key(int, 4, _YOURS),  # [P docs/domini/planner.md]
    "planner_lrgb_rgb": Key(int, 1, _YOURS),  # [P docs/domini/planner.md]
    "planner_sho_ha": Key(int, 4, _YOURS),  # [P docs/domini/planner.md]
    "planner_sho_oiii": Key(int, 3, _YOURS),  # [P docs/domini/planner.md]
    "planner_sho_sii": Key(int, 3, _YOURS),  # [P docs/domini/planner.md]
    "planner_hoo_ha": Key(int, 1, _YOURS),  # [P docs/domini/planner.md]
    "planner_hoo_oiii": Key(int, 1, _YOURS),  # [P docs/domini/planner.md]
    "planner_stars_frames": Key(int, 20, _YOURS),  # [P docs/domini/planner.md] per filter
    "planner_stars_s": Key(int, 30, _YOURS),  # [P docs/domini/planner.md]
    # Margine per gli scarti (notte-col-plugin.md par. 2): hours to shoot = missing x (1 + it).
    "planner_margin_pct": Key(int, _MARGIN_PCT, "Target Scheduler, Exposure Throttle"),
    # Adatti al mio setup (carta.md): under this share of the short side an object is lost in it.
    "planner_small_pct": Key(int, 10, _YOURS),  # [P docs/domini/planner.md]
    # The Solar system (sistema-solare.md): the lowest altitude, the corrector.
    # [C airmass 2, 30 degrees, as a low object: ADR 0022]
    "planner_solar_alt_deg": Key(int, 30, "massa d'aria 2"),
    "planner_adc_deg": Key(int, 35, "BAA, M. Lewis 2021"),  # [U M. Lewis, JBAA 131(5), 2021]
    # The Red Spot, System II: where, on what day, its drift in hundredths of a degree a month.
    "planner_spot_deg": Key(int, 91, _SPOT),  # [U Sky & Telescope, from JUPOS]
    "planner_spot_on": Key(str, "2026-06-01", _SPOT),
    "planner_spot_drift": Key(int, 175, _SPOT),  # [U Sky & Telescope, from JUPOS]
    # Events (eventi.md): two bodies nearer than this meet, about what binoculars hold.
    "planner_meeting_deg": Key(int, 5, _YOURS),  # [P docs/domini/eventi.md]
    # The Moon per object (planner.md, "Luna per oggetto"): distance at full Moon, half of it
    # so many days away from full. [C Target Scheduler GetMoonAvoidanceLorentzianSeparation]
    "moon_broad_deg": Key(int, 120, "ACP e Telescopius"),  # [U ACP, Telescopius]
    "moon_broad_days": Key(int, 10, "nessuna convenzione: scegli tu"),  # [P docs/domini/planner.md]
    "moon_oiii_deg": Key(int, 90, "Telescopius"),  # [U Telescopius]
    "moon_oiii_days": Key(int, 10, "nessuna convenzione: scegli tu"),  # [P docs/domini/planner.md]
    "moon_narrow_deg": Key(int, 60, "Target Scheduler"),  # [C Target Scheduler]
    "moon_narrow_days": Key(int, 7, "Target Scheduler"),  # [C Target Scheduler]
    # Impostazioni > N.I.N.A. (piano-della-notte.md): frames between two dithers.
    # [C N.I.N.A. DitherAfterExposures.cs: AfterExposures = 1]
    "nina_dither_every": Key(int, 1, "N.I.N.A., Dither after exposures"),
    "orbits_auto": Key(
        int,
        0,
        "le orbite di comete e asteroidi dal Minor Planet Center, riscaricate ogni mese: spente"
        " di fabbrica, l'app scarica da sola solo cio' che l'utente accende (ADR 0003)",
    ),
    "research_on": Key(int, 1, "la voce Ricerca nel menu, accesa finche' non la si spegne"),
    "notify_nina": Key(
        int,
        1,
        "gli avvisi di N.I.N.A. sui dispositivi che hanno detto si': quel si' e' gia' la scelta",
    ),
    **{
        f"notify_{alert}": Key(int, 1, f"notifiche: {what}. Accesa: il si' e' del dispositivo")
        for alert, what in (
            ("scan", "scansione finita con file nuovi"),
            ("scan_failed", "scansione fallita o cartella irraggiungibile"),
            ("lost", "frame annunciati e mai trovati"),
            ("night", "stanotte e' buona, o peggiora"),
            ("goal", "obiettivo raggiunto"),
            ("season", "un progetto entra nei mesi buoni"),
            ("backup", "backup fallito"),
            ("key", "chiave di un servizio rifiutata"),
            ("disk", "disco di AstroLog quasi pieno"),
            ("neo", "NEO nuovo da confermare che si riprende stanotte"),
            ("comet", "cometa nuova che si riprende stanotte"),
            ("supernova", "supernova nuova che si riprende stanotte"),
            ("campaign", "campagna AAVSO nuova che si riprende stanotte"),
            ("tonight", "transiti e minimi di stanotte, la sera"),
            ("followed", "supernova seguita classificata, campagna seguita finita"),
            ("measures", "misure confermate o rifiutate"),
            ("mpec", "MPEC su un oggetto misurato o con le proprie misure"),
        )
    },
    "research_moon_deg": Key(
        int,
        20,  # [U MPC WhatsUp: the default least distance from the Moon]
        "la distanza minima dalla Luna di NEO e comete, quella di partenza di WhatsUp (MPC)",
    ),
    "theme_mode": Key(str, "scuro", "il modo di partenza del foglio v58: scuro, per la notte"),
    "theme_accent": Key(str, "ambra", "l'accento di partenza del foglio v58 (AL.PREDEFINITO)"),
}


@dataclass(frozen=True, slots=True)
class Preferences:
    """One field per key of `KEYS`, in its order: the settings page lists them so. The two without
    `None` have a factory value, and a stored NULL falls back to it."""

    user_name: str | None
    language: str
    onboarding_done_at: str | None
    offers_later_at: str | None
    astap_path: str | None
    sky_service_key: str | None
    meteoblue_key: str | None
    campaigns_key: str | None
    weather_model: str
    weather_opens: str
    moon_good_pct: int
    moon_limit_pct: int
    moon_above_deg: int
    planner_alt_deg: int
    planner_min_min: int
    planner_season_pct: int
    planner_month_min: int
    planner_twilight: str
    planner_new_min: int
    planner_broad_s: int
    planner_narrow_s: int
    planner_lrgb_l: int
    planner_lrgb_rgb: int
    planner_sho_ha: int
    planner_sho_oiii: int
    planner_sho_sii: int
    planner_hoo_ha: int
    planner_hoo_oiii: int
    planner_stars_frames: int
    planner_stars_s: int
    planner_margin_pct: int
    planner_small_pct: int
    planner_solar_alt_deg: int
    planner_adc_deg: int
    planner_spot_deg: int
    planner_spot_on: str
    planner_spot_drift: int
    planner_meeting_deg: int
    moon_broad_deg: int
    moon_broad_days: int
    moon_oiii_deg: int
    moon_oiii_days: int
    moon_narrow_deg: int
    moon_narrow_days: int
    nina_dither_every: int
    orbits_auto: int
    research_on: int
    notify_nina: int
    notify_scan: int
    notify_scan_failed: int
    notify_lost: int
    notify_night: int
    notify_goal: int
    notify_season: int
    notify_backup: int
    notify_key: int
    notify_disk: int
    notify_neo: int
    notify_comet: int
    notify_supernova: int
    notify_campaign: int
    notify_tonight: int
    notify_followed: int
    notify_measures: int
    notify_mpec: int
    research_moon_deg: int
    theme_mode: str
    theme_accent: str


# The languages the app is translated into (`frontend/src/i18n/lingue.ts`).
LANGUAGES = ("it", "en")
# Its change renames the Moon's and the planets' objects (`spine.body_names`).
LANGUAGE = "language"
# Automatico: dark from sunset to sunrise at the home site (`spine/theme.py`).
THEME_MODES = ("scuro", "chiaro", "automatico")
# Accent colours the theme offers.
THEME_ACCENTS = ("originale", "ambra", "turchese", "corallo", "ghiaccio")
# A weather model outside this list would give an empty page with no reason.
WEATHER_MODELS = ("best_match", "ecmwf_ifs025", "icon_seamless", "gfs_seamless")
# What the Meteo opens on: the nights for the deep sky, or the days for the Sun.
WEATHER_TARGETS = ("deep_sky", "sun")
# Altitudes the Moon may count from, degrees.
# [C Bara et al. 2021, arXiv 2104.10616: TESS, under -5 degrees the Moon is not felt]
MOON_FLOORS = (-5, 0, 5, 10)
# Darkness narrowband may start from: astronomical dark or nautical twilight.
# [C Target Scheduler: narrowband allowed from astronomical dark or nautical twilight]
TWILIGHTS = ("astronomical", "nautical")
# Keys whose value must be one of a closed list.
CHOICES: dict[str, tuple[str, ...] | tuple[int, ...]] = {
    "weather_model": WEATHER_MODELS,
    "weather_opens": WEATHER_TARGETS,
    "moon_above_deg": MOON_FLOORS,
    "language": LANGUAGES,
    "theme_mode": THEME_MODES,
    "theme_accent": THEME_ACCENTS,
    "orbits_auto": (0, 1),  # off, on: a switch, stored as the integer the key's type reads
    "research_on": (0, 1),
    **{key: (0, 1) for key in KEYS if key.startswith("notify_")},
    "planner_twilight": TWILIGHTS,
}
# A number outside its range would make every night good, or none; the planner's are the
# bounds of the board (Impostazioni.dc.html, Planner). [T]
RANGES = {
    "moon_good_pct": (0, 100),
    "moon_limit_pct": (0, 100),
    "planner_alt_deg": (0, 90),
    "planner_min_min": (15, 720),
    "planner_season_pct": (10, 100),
    "planner_month_min": (0, 720),
    "planner_new_min": (30, 6000),
    "planner_broad_s": (1, 1800),
    "planner_narrow_s": (1, 1800),
    **dict.fromkeys(
        (
            "planner_lrgb_l",
            "planner_lrgb_rgb",
            "planner_sho_ha",
            "planner_sho_oiii",
            "planner_sho_sii",
            "planner_hoo_ha",
            "planner_hoo_oiii",
        ),
        (1, 20),
    ),  # fmt: skip
    "planner_stars_frames": (1, 1000),
    "planner_stars_s": (1, 1800),
    "planner_margin_pct": (0, 100),
    "planner_small_pct": (1, 100),
    "planner_solar_alt_deg": (0, 90),
    "planner_adc_deg": (0, 90),
    "planner_spot_deg": (0, 360),
    "planner_spot_drift": (-1000, 1000),
    "planner_meeting_deg": (1, 10),
    "moon_broad_deg": (0, 180),
    "moon_broad_days": (1, 15),
    "moon_oiii_deg": (0, 180),
    "moon_oiii_days": (1, 15),
    "moon_narrow_deg": (0, 180),
    "research_moon_deg": (0, 180),
    "moon_narrow_days": (1, 15),
    "nina_dither_every": (1, 100),
}
# Keys whose text is a day, `YYYY-MM-DD`.
DAYS = frozenset({"planner_spot_on"})
# Crea splits the hours in half hours: a start off the step never sums.
STEPS = {"planner_new_min": 30}  # [D tavola v84 Planner:922]
# What a project's good months are computed from (`spine/project_seasons.py`).
SEASON_KEYS = frozenset({
    "planner_alt_deg", "planner_season_pct", "planner_month_min", "planner_twilight",
})  # fmt: skip
# What its group and next night are computed from, besides its months (`spine/project_ahead.py`).
AHEAD_KEYS = SEASON_KEYS | frozenset({
    "planner_min_min", "moon_above_deg", "moon_broad_deg", "moon_broad_days", "moon_oiii_deg",
    "moon_oiii_days", "moon_narrow_deg", "moon_narrow_days",
})  # fmt: skip
# The Moon's rule, read together: a change rewrites what it judged (`moon_rule`).
MOON_KEYS = frozenset({"moon_good_pct", "moon_limit_pct", "moon_above_deg"})
# What the forecast view is written from besides the Moon rule: a planet culminates from it.
VIEW_KEYS = frozenset({"planner_alt_deg"})
# What the selection's starts read (`selection.rules.starts_of`): a change rewrites its bounds.
SELECTION_KEYS = frozenset({"moon_limit_pct", "planner_alt_deg"})


def ahead_values(prefs: Preferences) -> list[Any]:
    """The `AHEAD_KEYS` values in key order: a project's group and its tonight are rewritten
    when they change."""
    return [getattr(prefs, k) for k in sorted(AHEAD_KEYS)]


def moon_rule_holds(prefs: Preferences) -> bool:
    """Marginal never under good, or a night would be marginal and good at once."""
    return prefs.moon_limit_pct >= prefs.moon_good_pct


def moon_avoidance(prefs: Preferences, band: str) -> tuple[int, int]:
    """(distance at full Moon, days to its half) for `vocab.filters.MoonBand`."""
    return getattr(prefs, f"moon_{band}_deg"), getattr(prefs, f"moon_{band}_days")


def moon_rule(prefs: Preferences) -> MoonRule:
    """Altitude 0 is the rise, where refraction and radius already lift the Moon: -0.833."""
    floor = RISESET_DEG if prefs.moon_above_deg == 0 else float(prefs.moon_above_deg)
    return MoonRule(prefs.moon_good_pct, prefs.moon_limit_pct, floor)


class OutOfRangeError(ValueError):
    """The right type, outside `RANGES`: the screen can say the range, not "wrong type"."""


# Service keys leave the app only as a `hint`, never whole.
SECRETS = frozenset({"sky_service_key", "meteoblue_key", "campaigns_key"})
# Written only after a check against the account, by their own route, not by the generic write.
TRIED_ELSEWHERE = SECRETS


def hint(value: str | None) -> str | None:
    """The last four characters: enough to answer "is it the one I entered?"."""
    if not value:
        return None
    # a key of four characters or fewer would be shown whole: only say that there is one
    return "..." + value[-4:] if len(value) > 4 else "..."


def defaults() -> dict[str, Any]:
    """Factory value of every preference key."""
    return {k: key.factory for k, key in KEYS.items()}


def read(conn: sqlite3.Connection) -> Preferences:
    """Every key: the saved value in the key's type, or the factory one."""
    values = defaults()
    for row in conn.execute("SELECT key, value FROM config"):
        key = row["key"]
        if key in KEYS and row["value"] is not None:
            values[key] = KEYS[key].kind(row["value"])
    return Preferences(**values)


def write(conn: sqlite3.Connection, key: str, value: object) -> None:
    """`KeyError` for an unknown key, `ValueError` for a value of the wrong type: rejected here,
    where the API can answer 422, not on read."""
    if key not in KEYS:
        raise KeyError(f"chiave di configurazione sconosciuta: {key}")
    kind = KEYS[key].kind
    if value is not None and (isinstance(value, bool) or not isinstance(value, kind)):
        raise ValueError(f"{key} vuole {kind.__name__}, non {value!r}")
    if value is not None and key in CHOICES and value not in CHOICES[key]:
        raise ValueError(f"{key} vuole uno di {CHOICES[key]}, non {value!r}")
    if value is not None and key in DAYS and date.fromisoformat(str(value)).isoformat() != value:
        raise ValueError(f"{key} vuole YYYY-MM-DD, non {value!r}")
    if isinstance(value, int) and key in RANGES and not RANGES[key][0] <= value <= RANGES[key][1]:
        raise OutOfRangeError(key)
    if isinstance(value, int) and key in STEPS and value % STEPS[key]:
        raise ValueError(f"{key} vuole un multiplo di {STEPS[key]}, non {value!r}")
    conn.execute(
        "INSERT INTO config(key, value, updated_at) VALUES(?, ?, ?)"
        " ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at",
        (key, None if value is None else str(value), now_iso()),
    )
