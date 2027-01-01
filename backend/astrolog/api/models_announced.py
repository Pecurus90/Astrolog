"""The plugin's announce of a saved light frame (notte-col-plugin.md par. 8)."""

from pydantic import BaseModel, ConfigDict, Field

from ..clock import now_iso
from ..spine.announced_frames import Shot
from .plugin_values import Exposure, Flag, Id, Instant, Number, Positive, Text, Whole


class AnnouncedFrame(BaseModel):
    """Body of `POST /stanotte/pose`: what N.I.N.A. knows of a light frame it has just saved."""

    model_config = ConfigDict(populate_by_name=True)

    id: Id = Field(description="The plugin's uuid: sent twice, the frame counts once.")
    setup_id: Whole = None
    night_id: Text = Field(default=None, description="The plan's; null out of a plan.")
    project_id: Whole = Field(default=None, alias="progetto_id", description="The plan's.")
    block: Text = Field(
        default=None,
        alias="blocco",
        description="The block's `tipo`: any text is kept; `stelle` stays out of the hours.",
    )
    file: Text = Field(default=None, description="The path on N.I.N.A.'s computer.")
    file_name: Text = Field(default=None, alias="nome_file")
    object_name: Text = Field(default=None, alias="oggetto")
    ra_deg: Number = Field(default=None, description="The target's, J2000.")
    dec_deg: Number = None
    filter: Text = Field(default=None, alias="filtro", description="The wheel's position name.")
    exposure_s: Exposure = Field(default=None, alias="posa_s")
    binning: Whole = None
    gain: Number = None
    offset: Number = None
    start_utc: Instant = Field(default=None, alias="inizio_utc", description="As DATE-OBS.")
    mid_utc: Instant = Field(default=None, alias="meta_posa_utc", description="As DATE-AVG.")
    width_px: Whole = Field(default=None, alias="larghezza_px")
    height_px: Whole = Field(default=None, alias="altezza_px")
    sensor_temp_c: Number = Field(default=None, alias="temperatura_camera_c")
    hfr_px: Positive = Field(default=None, alias="hfr")
    star_count: Whole = Field(default=None, alias="stelle")
    guide_rms_arcsec: Positive = Field(default=None, alias="guida_rms_arcsec")
    guide_ra_arcsec: Positive = Field(default=None, alias="guida_rms_ra_arcsec")
    guide_dec_arcsec: Positive = Field(default=None, alias="guida_rms_dec_arcsec")

    median_adu: Positive = Field(default=None, alias="mediana_adu", description="Background.")
    defocused: Flag = Field(
        default=None, alias="sfocata", description="Put out of focus on purpose, for a bright star."
    )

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
            guide_ra_arcsec=self.guide_ra_arcsec,
            guide_dec_arcsec=self.guide_dec_arcsec,
            median_adu=self.median_adu,
            defocused=self.defocused,
            arrived_at=now_iso(),
        )
