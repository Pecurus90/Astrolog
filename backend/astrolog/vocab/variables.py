"""The pulsating variables the Ricerca follows, and how often each asks to be shot again."""

import re

# Mira stars, as the VSX writes them.
MIRAS = "M"
# Semiregular giants and supergiants. [C GCVS, VSX: SR and its subtypes; SRD are not in the table]
SEMIREGULAR = ("SR", "SRA", "SRB", "SRC")
# Those that change by magnitudes in months, and keep no strict pace.
RED = (MIRAS, *SEMIREGULAR)
# Every type with a cold giant in it, the followed ones and those a campaign may name.
# [C VSX types: SRD, SRS; L, LB, LC irregular, of late type; ZAND, NR: a giant with a companion]
COLD = frozenset({*RED, "SRD", "SRS", "L", "LB", "LC", "ZAND", "NR"})
# What joins or qualifies the types of one star: 'ZAND+SR', 'M:', 'SRB|LB'. [C VSX types]
_JOINTS = re.compile(r"[+|/:\s]+")
# Cepheids, classical and of population II. [C GCVS, VSX types]
CEPHEIDS = ("DCEP", "DCEPS", "CEP", "CWA", "CWB", "CW")
# RV Tauri supergiants, between Cepheids and semiregulars. [C GCVS, VSX types]
RVT = ("RV", "RVA", "RVB")
# Every type a visit of a few frames is enough for.
SLOW = (*RED, *CEPHEIDS, *RVT)
# RR Lyrae stars, a cycle in six to seventeen hours: only their maximum fits a night.
# [C GCVS, VSX types]
PEAKED = ("RRAB", "RRC")
# Every type shot in one long series, with the high amplitude delta Scuti and SX Phoenicis stars.
FAST = ("HADS", "SXPHE", *PEAKED)
# Days between two series of one: a time of maximum every few years says how the period drifts.
# [C AAVSO, Short Period Pulsator section: so for those that do not change their own curve]
FAST_DAYS = dict.fromkeys(FAST, 730)  # [T] two years for its "every few"
# Days between two visits to a Mira, by its period up to so many days; then `MIRAS_LONGEST`.
# [C AAVSO, Suggested Observing Cadences: 5-7 under 300 days, 7-10 to 400, 14 over]
MIRAS_DAYS = ((300, 7), (400, 10))
# The same for the longest periods.
MIRAS_LONGEST = 14  # [C the same table]
# The same for a semiregular, from the shortest period to the longest.
SEMIREGULAR_DAYS = (5, 40)  # [C the same table: 5-40]
# Visits in a semiregular's cycle, between those two.
VISITS_A_CYCLE = 30  # [D a Mira of 300 days every 10: the table's own pace]

# Days between two visits to an RV Tauri, from the shortest period to the longest.
RVT_DAYS = (2, 5)  # [C the same table: 2-5]
# The same for a Cepheid: a night apart at least.
CEPHEID_DAYS = (1, 5)  # [T] no table says it


def is_cold(type_: str) -> bool:
    """Whether any of the types a star is written with is a cold giant's."""
    return not COLD.isdisjoint(_JOINTS.split(type_.upper()))


def cadence_days(type_: str, period_d: float) -> int:
    """Days after which a star asks for another visit, or series."""
    if type_ in FAST:
        return FAST_DAYS[type_]
    if type_ == MIRAS:
        return next((days for under, days in MIRAS_DAYS if period_d < under), MIRAS_LONGEST)
    least, most = SEMIREGULAR_DAYS
    if type_ in CEPHEIDS:
        least, most = CEPHEID_DAYS
    elif type_ in RVT:
        least, most = RVT_DAYS
    return min(most, max(least, round(period_d / VISITS_A_CYCLE)))
