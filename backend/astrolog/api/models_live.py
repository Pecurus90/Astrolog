"""N.I.N.A.'s live status as the plugin sends it (notte-col-plugin.md par. 8): a value that cannot
be read is null, never a refusal."""

from typing import Annotated

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field

from ..spine.live_status import LiveStatus
from .plugin_values import Exposure, Flag, Instant, Number, Positive, Text, Whole, group

# How often the plugin sends when it does not say.
_EVERY_S = 15.0  # [D ACCORDO, 26/12]
# The longest interval believed: past it a silence would never be told.
_SLOWEST_S = 300.0  # [T] a guard


class _Part(BaseModel):
    """A group of fields under the plugin's Italian names."""

    model_config = ConfigDict(populate_by_name=True)


class LiveExposure(_Part):
    """The exposure going on, autofocus and centring too."""

    start_utc: Instant = Field(default=None, alias="inizio_utc")
    exposure_s: Exposure = Field(
        default=None, alias="posa_s", description="Null: not from an instruction of exposures."
    )
    filter: Text = Field(default=None, alias="filtro")
    binning: Whole = None


class LiveGuide(_Part):
    """PHD2: the mean of its last steps."""

    phase: Text = Field(
        default=None, alias="fase", description="`guida`, `stella_persa`, `calibra`, `ferma`."
    )
    rms_arcsec: Positive = None
    rms_ra_arcsec: Positive = None
    rms_dec_arcsec: Positive = None


class LiveCamera(_Part):
    """The sensor."""

    temp_c: Number = Field(default=None, alias="temperatura_c")
    cooler_pct: Positive = Field(default=None, alias="raffreddamento_pct")


class LiveMount(_Part):
    """The mount."""

    phase: Text = Field(
        default=None,
        alias="fase",
        description="`parcheggiata`, `in_movimento`, `insegue`, `ferma`.",
    )
    side: Text = Field(
        default=None, alias="lato", description="The driver's pointing state: `est`, `ovest`."
    )


class LiveWeather(_Part):
    """A weather device in N.I.N.A."""

    temp_c: Number = Field(default=None, alias="temperatura_c")
    dew_point_c: Number = Field(default=None, alias="punto_rugiada_c")


class SentStatus(_Part):
    """Body of `POST /stanotte/vivo`: what N.I.N.A. is doing now. A null group: no such device."""

    setup_id: Whole = None
    interval_s: Positive = Field(default=None, alias="intervallo_s")
    said_at: Instant = Field(default=None, alias="quando_utc")
    night_id: Text = None
    project_id: Whole = Field(default=None, alias="progetto_id")
    block: Text = Field(default=None, alias="blocco")
    object_name: Text = Field(default=None, alias="oggetto")
    ra_deg: Number = None
    dec_deg: Number = None
    phase: Text = Field(default=None, alias="fase", description="`in_corso`, `attesa`, `ferma`.")
    wait_ends_at: Instant = Field(default=None, alias="attesa_fine_utc")
    exposure: Annotated[LiveExposure | None, BeforeValidator(group)] = Field(
        default=None, alias="posa"
    )
    guide: Annotated[LiveGuide | None, BeforeValidator(group)] = Field(default=None, alias="guida")
    camera: Annotated[LiveCamera | None, BeforeValidator(group)] = None
    mount: Annotated[LiveMount | None, BeforeValidator(group)] = Field(
        default=None, alias="montatura"
    )
    weather: Annotated[LiveWeather | None, BeforeValidator(group)] = Field(
        default=None, alias="meteo"
    )
    disk_free_gb: Positive = Field(default=None, alias="disco_libero_gb", description="GiB.")
    roof: Text = Field(
        default=None, alias="tetto", description="`aperto`, `chiuso`, `in_movimento`, `errore`."
    )
    safe: Flag = Field(default=None, alias="sicuro")
    trial: Flag = Field(
        default=None,
        alias="prova",
        description="From the sequence that only measures the times: only the equipment counts.",
    )

    def status(self, setup_id: int, now: str) -> LiveStatus:
        """The row to keep, arrived now."""
        shot, guide = self.exposure or LiveExposure(), self.guide or LiveGuide()
        camera, mount = self.camera or LiveCamera(), self.mount or LiveMount()
        air = self.weather or LiveWeather()
        said = LiveStatus(
            setup_id=setup_id,
            interval_s=min(self.interval_s or _EVERY_S, _SLOWEST_S),
            said_at=self.said_at or now,
            night_date=self.night_id,
            block=self.block,
            object_name=self.object_name,
            phase=self.phase,
            wait_ends_at=self.wait_ends_at,
            exposing=self.exposure is not None,
            exposure_start=shot.start_utc,
            exposure_s=shot.exposure_s,
            exposure_filter=shot.filter,
            exposure_binning=shot.binning,
            guide_phase=guide.phase,
            guide_rms_arcsec=guide.rms_arcsec,
            guide_ra_arcsec=guide.rms_ra_arcsec,
            guide_dec_arcsec=guide.rms_dec_arcsec,
            camera_temp_c=camera.temp_c,
            cooler_pct=camera.cooler_pct,
            mount_phase=mount.phase,
            pier_side=mount.side,
            air_temp_c=air.temp_c,
            dew_point_c=air.dew_point_c,
            disk_free_gb=self.disk_free_gb,
            roof=self.roof,
            safe=self.safe,
            arrived_at=now,
        )
        return said.of_trial() if self.trial else said


class Heard(BaseModel):
    """Answer to a status or a picture: nothing to try again, the next one counts."""

    kept: bool = Field(description="False: AstroLog has no such setup.")
