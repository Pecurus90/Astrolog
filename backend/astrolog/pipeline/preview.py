"""The frame's preview (ADR 0051): pixels already read made into a stretched picture, written by
who measures. The autostretch of ADR 0051, channels unlinked: one curve per channel."""

import io
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
from PIL import Image

from ..units import sigma_from_mad
from .stars import _channels

# Shadows at the median minus 2.8 sigma, background to 0.25, a curve per channel unless -linked.
# [P docs/adr/0051-anteprima-del-frame.md] the autostretch it cites, its two defaults
SHADOWS_CLIP = -2.8
# Level the stretch brings the sky background to, on [0, 1].
TARGET_BACKGROUND = 0.25  # [P docs/adr/0051-anteprima-del-frame.md]
LONG_SIDE_PX = 1200  # [P docs/adr/0051-anteprima-del-frame.md] the board's side, 26 KB in WebP
TILE_PX = (600, 400)  # [P docs/adr/0051-anteprima-del-frame.md] 3:2 as the board, at 100 %
QUALITY = 80  # [P docs/adr/0051-anteprima-del-frame.md] WebP, a quarter of JPEG 85 measured
SAMPLE_STEP = 4  # [T] median and MAD on one pixel in 16 a side: the curve, not a measure
IDENTITY = 0.5  # [T] MTF at 0.5 leaves x as it is: a flat frame gets no curve


@dataclass(frozen=True)
class Curve:
    """Shadows and midtone on x = ADU / the type's top: the same curve fits any frame of the
    group (same camera), as the "same for all" stretch needs."""

    shadows: float
    midtone: float


def mtf(midtone: float, x: np.ndarray) -> np.ndarray:
    """Midtones transfer function: 0 -> 0, midtone -> 0.5, 1 -> 1 (ADR 0051)."""
    return ((midtone - 1) * x) / ((2 * midtone - 1) * x - midtone)


def planes_of(data: np.ndarray, pattern: str | None) -> list[np.ndarray]:
    """R, G, B at half size from the Bayer matrix (superpixel, as measure), or the mono plane."""
    return _channels(data, pattern) if pattern else [data]


def curve_of(plane: np.ndarray, top: float) -> Curve:
    """A plane's autostretch: shadows below the sampled median, midtone that lifts it to the
    target background; identity when flat."""
    sample = np.clip(plane[::SAMPLE_STEP, ::SAMPLE_STEP] / top, 0.0, 1.0)
    median = float(np.median(sample))
    madn = sigma_from_mad(float(np.median(np.abs(sample - median))))
    shadows = max(median + SHADOWS_CLIP * madn, 0.0)
    if madn == 0 or median <= shadows:
        return Curve(0.0, IDENTITY)
    # midtone that sends the median to the target background: MTF(target, median - shadows)
    lifted = (median - shadows) / (1 - shadows)
    return Curve(shadows, float(mtf(TARGET_BACKGROUND, np.array([lifted]))[0]))


def curves_of(planes: Sequence[np.ndarray], top: float) -> tuple[Curve, ...]:
    """The autostretch curve of each plane, unlinked."""
    return tuple(curve_of(p, top) for p in planes)


def _stretched(planes: Sequence[np.ndarray], curves: Sequence[Curve], top: float) -> np.ndarray:
    """The planes through their curves, stacked as 8-bit channels (rows, cols, planes)."""
    out = []
    for plane, c in zip(planes, curves, strict=True):
        x = np.clip((plane / top - c.shadows) / (1 - c.shadows), 0.0, 1.0)
        out.append(mtf(c.midtone, x))
    picture = np.stack(out, axis=-1)
    return np.rint(picture * 255).astype(np.uint8)


def _oriented(plane: np.ndarray, top_down: bool) -> np.ndarray:
    """First stored row on top only when ROWORDER says TOP-DOWN (as N.I.N.A. writes it);
    else bottom-up, as FITS viewers draw it."""
    return plane if top_down else plane[::-1]


def _shrunk(plane: np.ndarray) -> np.ndarray:
    """Block means down to no less than LONG_SIDE_PX a side: the picture then fits it exactly."""
    step = max(plane.shape) // LONG_SIDE_PX
    if step <= 1:
        return plane
    rows, cols = plane.shape[0] // step, plane.shape[1] // step
    blocks = plane[: rows * step, : cols * step].reshape(rows, step, cols, step)
    return blocks.mean(axis=(1, 3), dtype=np.float32)


def _webp(picture: np.ndarray, fit: int | None = None) -> bytes:
    """An 8-bit grey or RGB picture as WebP bytes, shrunk to fit a `fit` pixel square if given."""
    image = Image.fromarray(picture[..., 0] if picture.shape[-1] == 1 else picture)
    if fit is not None:
        image.thumbnail((fit, fit), Image.Resampling.LANCZOS)  # shrinks only
    buffer = io.BytesIO()
    image.save(buffer, "WEBP", quality=QUALITY)
    return buffer.getvalue()


def thumbnail(planes: Sequence[np.ndarray], curves: Sequence[Curve], top: float,
              top_down: bool) -> bytes:  # fmt: skip
    """The whole frame, long side LONG_SIDE_PX at most, stretched with `curves`."""
    small = [_shrunk(_oriented(p, top_down)) for p in planes]
    return _webp(_stretched(small, curves, top), fit=LONG_SIDE_PX)


def tile_size(height: int, width: int) -> tuple[int, int]:
    """(width, height) of one tile: TILE_PX, or a third of the side when the frame is small."""
    return min(TILE_PX[0], width // 3), min(TILE_PX[1], height // 3)


def tile_sheet(planes: Sequence[np.ndarray], curves: Sequence[Curve], top: float,
               top_down: bool) -> bytes:  # fmt: skip
    """Corners, edges and centre at 100 % in one 3 x 3 sheet, rows top to bottom as shown
    (the 3 x 3 mosaic of ADR 0051)."""
    shown = [_oriented(p, top_down) for p in planes]
    height, width = shown[0].shape
    tile_w, tile_h = tile_size(height, width)
    ys = (0, (height - tile_h) // 2, height - tile_h)
    xs = (0, (width - tile_w) // 2, width - tile_w)
    rows = [
        np.concatenate(
            [np.stack([p[y : y + tile_h, x : x + tile_w] for p in shown], -1) for x in xs], axis=1
        )  # fmt: skip
        for y in ys
    ]
    sheet = np.concatenate(rows, axis=0)
    planes_out = [sheet[..., i] for i in range(sheet.shape[-1])]
    return _webp(_stretched(planes_out, curves, top))
