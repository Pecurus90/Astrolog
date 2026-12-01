"""The frame's preview pictures (ADR 0051): the autostretch per channel, thumbnail and the
3 x 3 sheet, on synthetic planes of known median and MAD."""

import io

import numpy as np
import pytest
from PIL import Image

from astrolog.pipeline import preview
from astrolog.pipeline.preview import Curve, curve_of, curves_of, mtf, planes_of

TOP = 65535.0


def _sky(level: float, noise: float, shape=(300, 450), seed=1) -> np.ndarray:
    rng = np.random.default_rng(seed)
    return (level + noise * rng.standard_normal(shape)).astype(np.float32)


def _picture(webp: bytes, grey: bool = True) -> np.ndarray:
    return np.asarray(Image.open(io.BytesIO(webp)).convert("L" if grey else "RGB"))


def test_mtf_sends_the_midtone_to_half_and_keeps_the_ends():
    x = np.array([0.0, 0.1, 1.0])
    assert mtf(0.1, x) == pytest.approx([0.0, 0.5, 1.0])


def test_the_curve_clips_shadows_at_2_8_sigma_and_lifts_the_median_to_a_quarter():
    plane = _sky(1000, 20)
    c = curve_of(plane, TOP)
    median, sigma = 1000 / TOP, 20 / TOP
    assert c.shadows == pytest.approx(median - 2.8 * sigma, rel=0.01)
    lifted = (median - c.shadows) / (1 - c.shadows)
    assert float(mtf(c.midtone, np.array([lifted]))[0]) == pytest.approx(0.25, abs=0.005)


def test_a_flat_frame_gets_no_curve():
    assert curve_of(np.full((90, 90), 500, np.float32), TOP) == Curve(0.0, 0.5)


def test_colour_channels_get_a_curve_each_and_the_sky_comes_out_grey():
    # a raw OSC sky: green twice as bright as red and blue, as a sensor without white balance
    rng = np.random.default_rng(3)
    raw = np.empty((300, 450), np.float32)
    raw[0::2, 0::2] = 800 + 10 * rng.standard_normal((150, 225))  # R
    raw[0::2, 1::2] = 1600 + 10 * rng.standard_normal((150, 225))  # G
    raw[1::2, 0::2] = 1600 + 10 * rng.standard_normal((150, 225))  # G
    raw[1::2, 1::2] = 700 + 10 * rng.standard_normal((150, 225))  # B
    planes = planes_of(raw, "RGGB")
    sky = _picture(
        preview.thumbnail(planes, curves_of(planes, TOP), TOP, top_down=True), grey=False
    )
    r, g, b = (float(np.median(sky[..., i])) for i in range(3))
    assert sky.shape == (150, 225, 3)
    assert max(r, g, b) - min(r, g, b) <= 3
    assert g == pytest.approx(0.25 * 255, abs=4)


def test_the_thumbnail_is_shrunk_to_1200_and_a_small_frame_is_never_enlarged():
    big = [_sky(1000, 20, shape=(2400, 3601))]
    small = [_sky(1000, 20, shape=(300, 450))]
    curves = curves_of(big, TOP)
    assert _picture(preview.thumbnail(big, curves, TOP, top_down=True)).shape == (800, 1200)
    assert _picture(preview.thumbnail(small, curves, TOP, top_down=True)).shape == (300, 450)


def test_rows_stored_bottom_up_are_turned_and_top_down_ones_are_not():
    plane = np.zeros((300, 450), np.float32)
    plane[:30] = 60000  # the first stored row: bright
    curve = (Curve(0.0, 0.5),)
    top_down = _picture(preview.thumbnail([plane], curve, TOP, top_down=True))
    bottom_up = _picture(preview.thumbnail([plane], curve, TOP, top_down=False))
    assert top_down[0, 0] > 200 and top_down[-1, 0] < 10
    assert bottom_up[0, 0] < 10 and bottom_up[-1, 0] > 200


def test_the_sheet_holds_nine_tiles_of_600_by_400_at_full_scale():
    plane = _sky(1000, 20, shape=(3000, 4500))
    plane[1300:1700, 1950:2550] = 50000  # the centre tile, exactly
    sheet = _picture(preview.tile_sheet([plane], curves_of([plane], TOP), TOP, top_down=True))
    assert sheet.shape == (1200, 1800)
    assert sheet[400:800, 600:1200].min() > 240  # the centre is the middle tile
    assert sheet[:400, :600].max() < 240


def test_a_small_frame_gets_tiles_of_a_third_of_its_side():
    assert preview.tile_size(900, 1200) == (400, 300)
    assert preview.tile_size(3000, 4500) == (600, 400)
