"""The plugin's announce of a saved light frame (notte-col-plugin.md par. 8). Only `id` can refuse
it: a 4xx would lose the frame, so a value that cannot be read is null."""

from datetime import UTC
from typing import Annotated

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field

from ..clock import iso_z, now_iso, parse_iso
from ..spine.announced_frames import Shot

# Past this a number is an error of the sender, and SQLite could not keep it as an integer.
_HUGE = 1e15  # [T] a guard


def _text(value: object) -> str | None:
    """Trimmed text, a character no file can hold replaced; None when blank or not a text."""
    if not isinstance(value, str):
        return None
    return value.encode("utf-8", "replace").decode("utf-8").strip() or None


def _number(value: object) -> float | None:
    """A finite number, None for anything else."""
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    return float(value) if abs(value) < _HUGE else None  # NaN and infinite too


def _whole(value: object) -> int | None:
    """A whole number, None for anything else."""
    number = _number(value)
    return int(number) if number is not None and number.is_integer() else None


def _positive(value: object) -> float | None:
    """A number of zero or more, None for anything else."""
    number = _number(value)
    return number if number is not None and number >= 0 else None


def _instant(value: object) -> str | None:
    """An instant in the database's form; without an offset it is UTC, as DATE-OBS."""
    moment = parse_iso(value)
    if moment is None:
        return None
    try:
        return iso_z(moment if moment.tzinfo else moment.replace(tzinfo=UTC))
    except OverflowError:  # year 1 or 9999 pushed past the calendar by its offset
        return None


_Text = Annotated[str | None, BeforeValidator(_text)]
_Number = Annotated[float | None, BeforeValidator(_number)]
_Positive = Annotated[float | None, BeforeValidator(_positive)]
_Whole = Annotated[int | None, BeforeValidator(_whole)]
_Instant = Annotated[str | None, BeforeValidator(_instant)]


class AnnouncedFrame(BaseModel):
    """Body of `POST /stanotte/pose`: what N.I.N.A. knows of a light frame it has just saved."""

    model_config = ConfigDict(populate_by_name=True)

    id: Annotated[str, BeforeValidator(_text)] = Field(
        description="The plugin's uuid: sent twice, the frame counts once."
    )
    setup_id: _Whole = None
    night_id: _Text = Field(default=None, description="The plan's; null out of a plan.")
    project_id: _Whole = Field(default=None, alias="progetto_id", description="The plan's.")
    block: _Text = Field(
        default=None,
        alias="blocco",
        description="The block's `tipo`: any text is kept; `stelle` stays out of the hours.",
    )
    file: _Text = Field(default=None, description="The path on N.I.N.A.'s computer.")
    file_name: _Text = Field(default=None, alias="nome_file")
    object_name: _Text = Field(default=None, alias="oggetto")
    ra_deg: _Number = Field(default=None, description="The target's, J2000.")
    dec_deg: _Number = None
    filter: _Text = Field(default=None, alias="filtro", description="The wheel's position name.")
    exposure_s: _Positive = Field(default=None, alias="posa_s")
    binning: _Whole = None
    gain: _Number = None
    offset: _Number = None
    start_utc: _Instant = Field(default=None, alias="inizio_utc", description="As DATE-OBS.")
    mid_utc: _Instant = Field(default=None, alias="meta_posa_utc", description="As DATE-AVG.")
    width_px: _Whole = Field(default=None, alias="larghezza_px")
    height_px: _Whole = Field(default=None, alias="altezza_px")
    sensor_temp_c: _Number = Field(default=None, alias="temperatura_camera_c")
    hfr_px: _Positive = Field(default=None, alias="hfr")
    star_count: _Whole = Field(default=None, alias="stelle")
    guide_rms_arcsec: _Positive = Field(default=None, alias="guida_rms_arcsec")

    def shot(self) -> Shot:
        """The row to keep, arrived now; its filter's key is still to tell."""
        return Shot(
            id=self.id,
            setup_id=self.setup_id,
            project_id=self.project_id,
            night_date=self.night_id,
            block=self.block,
            file_path=self.file,
            file_name=self.file_name,
            object_name=self.object_name,
            ra_deg=self.ra_deg,
            dec_deg=self.dec_deg,
            filter_name=self.filter,
            filter_key="",
            exposure_s=self.exposure_s,
            binning=self.binning,
            gain=self.gain,
            offset=self.offset,
            start_utc=self.start_utc,
            mid_utc=self.mid_utc,
            width_px=self.width_px,
            height_px=self.height_px,
            sensor_temp_c=self.sensor_temp_c,
            hfr_px=self.hfr_px,
            star_count=self.star_count,
            guide_rms_arcsec=self.guide_rms_arcsec,
            arrived_at=now_iso(),
        )


class FrameTaken(BaseModel):
    """Answer of `POST /stanotte/pose`."""

    id: str
    new: bool = Field(description="False: this id had already arrived, nothing changed.")
