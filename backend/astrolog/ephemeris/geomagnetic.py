"""How far a place is from the Earth's magnetic poles, and the Kp that brings the aurora in sight of
it (sole.md, "L'aurora")."""

import math

# The north end of the Earth's magnetic dipole, latitude and longitude east.
# [C IAGA IGRF-14, coefficients g10, g11, h11 of 2025 carried to 2027]
POLE = (80.87, -72.84)
# The magnetic latitude from which the aurora has been seen, by Kp.
# [C NOAA Space Weather Scales, geomagnetic storms G2-G5: "typically 55, 50, 45, 40 degrees"]
SEEN_FROM = ((9, 40), (8, 45), (7, 50), (6, 55))
# The equatorward edge of the auroral oval with Kp 0, and how much each step brings it closer.
# [C NOAA SWPC, Tips on Viewing the Aurora: "approximately 66 degrees", "about 2 degrees"]
_EDGE_DEG, _EDGE_STEP_DEG = 66, 2


def latitude(latitude_deg: float, longitude_deg: float) -> float:
    """The place's latitude on the magnetic dipole, degrees, negative toward its south."""
    lat, pole = math.radians(latitude_deg), math.radians(POLE[0])
    apart = math.radians(longitude_deg - POLE[1])
    sine = math.sin(lat) * math.sin(pole) + math.cos(lat) * math.cos(pole) * math.cos(apart)
    return math.degrees(math.asin(min(1.0, max(-1.0, sine))))


def kp_for_aurora(magnetic_deg: float) -> int | None:
    """The lowest Kp that shows it: seen from afar in a storm, or the oval itself overhead. None:
    too close to the equator for any."""
    away = abs(magnetic_deg)
    storms = [kp for kp, lowest in SEEN_FROM if away >= lowest]
    if not storms:
        return None
    overhead = max(0, math.ceil((_EDGE_DEG - away) / _EDGE_STEP_DEG))
    return min(overhead, *storms)
