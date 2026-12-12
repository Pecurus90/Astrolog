"""The group judgments per frame (ADR 0050): focus and SNR in the night, SNR and
HFD for the object, FWHM at the setup's floor. Rewritten whole; pages read, never recompute."""

import sqlite3
from collections import defaultdict
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, fields
from enum import StrEnum
from typing import Any, NamedTuple

from ..db.replace_table import replace_rows
from ..db.transaction import transaction
from ..frame_type import FrameType
from ..group_key import GroupKey
from ..optics_limits import seeing_floor_arcsec
from ..units import EXPOSURE_MS, in_arcsec
from .setup_rules import at_setup_limit, focus_worse, over_high_bound, under_low_bound

# measured originals of an object, not deleted (as the Selezione, #141); few stars: no HFD or SNR
_FRAMES = f"""
SELECT f.id, f.night_id, f.object_id, f.rig_id, f.filter_id,
       {EXPOSURE_MS}, f.gain, f."offset",
       f.binning, m.hfd_px, m.psf_snr, m.fwhm_px, s.scale_arcsec_px, i.aperture_mm
FROM frames AS f JOIN pipeline_measures AS m ON m.frame_id = f.id
JOIN rigs AS g ON g.id = f.rig_id
LEFT JOIN instruments AS i ON i.id = g.optics_id
LEFT JOIN pipeline_solutions AS s ON s.frame_id = f.id AND s.outcome = 'solved'
WHERE f.image_type = '{FrameType.LIGHT}' AND f.copy_of IS NULL AND f.object_id IS NOT NULL
  AND f.set_aside IS NOT 'deleted'
  AND m.outcome = 'measured'
ORDER BY f.id
"""  # noqa: S608 - our constant


class Judgment(StrEnum):
    """`pipeline_frame_judgments.judgment`."""

    FOCUS_WORSE = "focus_worse"
    SNR_LOW_NIGHT = "snr_low_night"
    SNR_LOW_OBJECT = "snr_low_object"
    HFD_HIGH_OBJECT = "hfd_high_object"
    AT_SETUP_LIMIT = "at_setup_limit"


class _Group(NamedTuple):
    """An object's group (ADR 0050) in one night; `night` None for the object's judgments over
    every night. Two setups in one night never mix."""

    key: GroupKey
    night_id: int | None


@dataclass(frozen=True)
class _Shot:
    """A row of `_FRAMES`, by name once (mutmut upper-cases keys written in functions)."""

    id: int
    night_id: int | None
    object_id: int
    rig_id: int
    filter_id: int | None
    exposure_ms: int | None
    gain: Any
    offset: Any
    binning: Any
    hfd_px: float | None
    psf_snr: float | None
    fwhm_px: float | None
    scale_arcsec_px: float | None
    aperture_mm: float | None

    @classmethod
    def of(cls, row: sqlite3.Row) -> "_Shot":
        """Reads one frame row of the judgments query into a shot, field by field."""
        return cls(**{f.name: row[f.name] for f in fields(cls)})

    def group(self, night: int | None) -> _Group:
        """The frame's group: object, rig, filter, exposure, gain, offset and binning, in the
        night given; None groups it across all nights."""
        return _Group(GroupKey(self.object_id, self.rig_id, self.filter_id, self.exposure_ms,
                               self.gain, self.offset, self.binning), night)  # fmt: skip


type _Rule = tuple[Judgment, Callable[[_Shot], float | None], Callable[[Sequence[float]], set[int]]]
# Judgments within one night's group: focus worse by HFD, SNR under the low bound.
_IN_THE_NIGHT: tuple[_Rule, ...] = (
    (Judgment.FOCUS_WORSE, lambda s: s.hfd_px, focus_worse),
    (Judgment.SNR_LOW_NIGHT, lambda s: s.psf_snr, under_low_bound),
)
# Judgments over the object's group across all nights: SNR under, HFD over the bounds.
_FOR_THE_OBJECT: tuple[_Rule, ...] = (
    (Judgment.SNR_LOW_OBJECT, lambda s: s.psf_snr, under_low_bound),
    (Judgment.HFD_HIGH_OBJECT, lambda s: s.hfd_px, over_high_bound),
)

# module level: mutmut upper-cases SQL names in functions, and SQLite ignores case

_TABLE = "pipeline_frame_judgments"  # Table the frame judgments are rewritten into.
_COLUMNS = ("frame_id", "judgment")  # Columns of pipeline_frame_judgments written by rebuild.


def rebuild(conn: sqlite3.Connection) -> None:
    """Every judgment again, in one transaction: a group is judged on all its frames."""
    with transaction(conn):
        shots = [_Shot.of(r) for r in conn.execute(_FRAMES)]
        rows = set(_floor(shots))
        nightly = [s for s in shots if s.night_id is not None]
        rows |= _judged(_by(nightly, lambda s: s.group(s.night_id)), _IN_THE_NIGHT)
        rows |= _judged(_by(shots, lambda s: s.group(None)), _FOR_THE_OBJECT)
        replace_rows(conn, _TABLE, _COLUMNS, sorted(rows))


def _by(shots: Iterable[_Shot], key: Callable[[_Shot], _Group]) -> dict[_Group, list[_Shot]]:
    """Shots grouped by the key's group, in their order."""
    groups: dict[_Group, list[_Shot]] = defaultdict(list)
    for s in shots:
        groups[key(s)].append(s)
    return groups


def _judged(groups: dict[_Group, list[_Shot]], rules: Iterable[_Rule]) -> set[tuple[int, str]]:
    """(frame id, judgment) for each shot a rule flags among its group's measured values."""
    out: set[tuple[int, str]] = set()
    for rule, measure, flagged in rules:
        for group in groups.values():
            known = [(s.id, v) for s in group if (v := measure(s)) is not None]
            out |= {(known[i][0], rule.value) for i in flagged([v for _, v in known])}
    return out


def _floor(shots: Iterable[_Shot]) -> Iterable[tuple[int, str]]:
    """FWHM and F on the frame's solved scale: the same ruler on both sides."""
    for s in shots:
        fwhm = in_arcsec(s.fwhm_px, s.scale_arcsec_px)
        if fwhm is None or s.scale_arcsec_px is None or not s.aperture_mm:
            continue
        floor = seeing_floor_arcsec(s.aperture_mm, s.scale_arcsec_px)
        if at_setup_limit(fwhm, floor):
            yield s.id, Judgment.AT_SETUP_LIMIT.value
