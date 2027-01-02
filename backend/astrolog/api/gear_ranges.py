"""The widest number each field of a gear card takes: past it a typo (a focal length of 5500000),
never an opinion on the gear. One table for the writes and for the form that says it."""

from typing import Annotated, Final

from pydantic import Field

# The two ends of a number, both allowed.
Ends = tuple[float, float]

# [T] guards against typos, each about ten times past the widest gear sold
_TABLE: Final[tuple[tuple[str, float, float], ...]] = (
    ("pixel_size_um", 0.3, 100),
    ("width_px", 64, 100_000),
    ("height_px", 64, 100_000),
    ("adc_bits", 8, 32),
    ("qe_pct", 1, 100),
    ("e_per_adu", 0.001, 1000),
    ("full_well_e", 100, 10_000_000),
    ("cooling_c", 1, 150),
    ("aperture_mm", 1, 20_000),
    ("focal_mm", 1, 200_000),
    ("obstruction_pct", 0, 99),
    ("image_circle_mm", 1, 1000),
    ("required_backfocus_mm", 0.1, 2000),
    ("backfocus_tolerance_mm", 0.001, 100),
    ("reducer_factor", 0.05, 20),
    ("thickness_mm", 0.01, 2000),
    ("prism_mm", 1, 200),
    ("step_um", 0.001, 10_000),
    ("total_steps", 1, 100_000_000),
    ("weight_kg", 0.001, 20_000),
    ("payload_kg", 0.01, 20_000),
    ("payload_no_cw_kg", 0.01, 20_000),
    ("slots", 1, 100),
    ("bias_adu", 0.01, 65_535),  # [D 16-bit files: no level above it]
    ("width_nm", 0.01, 2000),
)
# Each field's two ends, by its name on the card.
RANGES: Final[dict[str, Ends]] = {field: (low, high) for field, low, high in _TABLE}


def checked(field: str, value: float | None) -> float | None:
    """The value, or ValueError out of the field's range; an emptied field passes."""
    low, high = RANGES[field]
    if value is not None and not low <= value <= high:
        raise ValueError(f"must be from {low} to {high}")
    return value


def within(field: str) -> object:
    """The field's range as a pydantic constraint, for a shape with that field alone."""
    low, high = RANGES[field]
    return Field(ge=low, le=high)


FocalMm = Annotated[float, within("focal_mm")]
BiasAdu = Annotated[float, within("bias_adu")]
WidthNm = Annotated[float, within("width_nm")]
ThicknessMm = Annotated[float, within("thickness_mm")]
