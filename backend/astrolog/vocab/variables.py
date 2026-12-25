"""The pulsating variables the Ricerca follows, and how often each asks to be shot again."""

# Mira stars, as the VSX writes them.
MIRAS = "M"
# Semiregular giants and supergiants. [C GCVS, VSX: SR and its subtypes; SRD are not in the table]
SEMIREGULAR = ("SR", "SRA", "SRB", "SRC")
# Every type a visit of a few frames is enough for.
SLOW = (MIRAS, *SEMIREGULAR)
# High amplitude delta Scuti and SX Phoenicis stars, a whole cycle in one to five hours, and the
# days between two series: one maximum a month draws how the period drifts.
FAST = {"HADS": 30, "SXPHE": 30}  # [T] no table says it
# Days between two visits to a Mira, by its period up to so many days; then `MIRAS_LONGEST`.
# [C AAVSO, Suggested Observing Cadences: 5-7 under 300 days, 7-10 to 400, 14 over]
MIRAS_DAYS = ((300, 7), (400, 10))
# The same for the longest periods.
MIRAS_LONGEST = 14  # [C the same table]
# The same for a semiregular, from the shortest period to the longest.
SEMIREGULAR_DAYS = (5, 40)  # [C the same table: 5-40]
# Visits in a semiregular's cycle, between those two.
VISITS_A_CYCLE = 30  # [D a Mira of 300 days every 10: the table's own pace]


def cadence_days(type_: str, period_d: float) -> int:
    """Days after which a star asks for another visit, or series."""
    if type_ in FAST:
        return FAST[type_]
    if type_ == MIRAS:
        return next((days for under, days in MIRAS_DAYS if period_d < under), MIRAS_LONGEST)
    least, most = SEMIREGULAR_DAYS
    return min(most, max(least, round(period_d / VISITS_A_CYCLE)))
