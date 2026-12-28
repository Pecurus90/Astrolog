"""I conti di Statistiche senza database (docs/domini/statistiche.md): le notti si danno a mano, e
ogni funzione risponde per intero. Le rotte e cio' che leggono stanno in `test_statistics.py`."""

import datetime as dt

import pytest

from astrolog.measure_list import RigMeasure
from astrolog.spine import stats_facts, stats_quality, stats_seasons, stats_year
from astrolog.spine.stats_facts import (
    Clock,
    Facts,
    Measure,
    Period,
    Shot,
    StatsAxis,
    StatsRig,
    StatsSite,
    StatsSpot,
    Weather,
)
from astrolog.spine.stats_quality import (
    Asked,
    StatsLegend,
    StatsLine,
    StatsPoint,
    StatsSkyMonth,
)
from astrolog.spine.stats_seasons import Empty, SeasonMeasure, StatsCell
from astrolog.spine.stats_year import (
    DayKind,
    StatsBar,
    StatsDay,
    StatsDifference,
    StatsFilterBar,
    StatsFilterPart,
    StatsGlance,
    StatsNewRig,
    StatsRigUse,
    StatsRunning,
    StatsTotals,
)

H = 3600
OGGI = dt.date(2026, 9, 30)
FWHM = RigMeasure.FWHM


def shot(date, hours, *, rig=1, obj=1, flt=1, frames=10, dark=8.0):
    dark_s = None if dark is None else round(dark * H)
    return Shot(date, rig, obj, flt, frames, hours * H, dark_s)


def measure(date, median, *, rig=1, key=FWHM, n=10, q1=None, q3=None, lost=0):
    return Measure(date, rig, key, n, median, q1 or median, q3 or median, lost)


def facts(shots, measures=(), *, weather=None, today=OGGI, opens=None, **more):
    """Un sito con le sue notti; il primo setup ha 2 secondi d'arco per pixel, il secondo 1."""
    settled = (today - dt.timedelta(days=6)).isoformat()
    first = opens or min(s.date for s in shots)
    return Facts(
        site=StatsSite(1, "Casa", True, len(shots), first),
        clock=Clock(today, settled),
        shots=list(shots),
        measures=list(measures),
        weather=weather or {},
        refused=more.get("refused", set()),
        seeing=more.get("seeing", {}),
        elsewhere=more.get("elsewhere", set()),
        rigs=[StatsRig(1, "A", 0, 2.0), StatsRig(2, "B", 1, 1.0), StatsRig(None, None, 2, None)],
    )


def sky(first, last, *good):
    """Ogni notte da `first` a `last` col suo meteo: brutta, tranne le `good`."""
    days = Period(dt.date.fromisoformat(first), dt.date.fromisoformat(last), None).days()
    return {d: Weather(90, True) if d in good else Weather(10, False) for d in days}


# -- le notti e gli assi ------------------------------------------------------------------------


def test_setups_go_by_hours_then_by_age_and_the_unknown_is_last():
    shots = [
        shot("2026-01-01", 9, rig=None),
        shot("2026-01-02", 1, rig=3),
        shot("2026-01-03", 3, rig=2),
        shot("2026-01-04", 3, rig=1),
        shot("2026-01-05", 3, rig=3),
    ]
    assert stats_facts.by_use(shots, lambda s: s.rig) == [3, 1, 2, None]


def test_the_first_night_and_the_last_due_are_both_waited_for():
    f = facts([shot("2026-09-20", 1)])
    days = [f"2026-09-{d}" for d in range(18, 30)]
    assert f.waiting(days) == 5  # from the 20th to the 24th
    assert f.waiting(["2025-09-21"]) == 0


def test_a_setup_without_a_scale_has_none():
    f = facts([shot("2026-01-01", 1)])
    assert [f.scale_of(r) for r in (1, 2, None, 9)] == [2.0, 1.0, None, None]


def test_a_night_falls_on_the_day_of_the_year_or_along_all_of_them():
    year = Period(dt.date(2026, 1, 1), dt.date(2026, 12, 31), 2026)
    assert (year.x("2026-01-01"), year.x("2026-12-31")) == (0.00137, 0.9959)
    every = Period(dt.date(2026, 1, 1), dt.date(2026, 1, 4), None)
    assert [every.x(d) for d in every.days()] == [0.0, 0.33333, 0.66667, 1.0]
    two = Period(dt.date(2026, 1, 1), dt.date(2026, 1, 2), None)
    assert two.x("2026-01-02") == 1.0
    one = Period(dt.date(2026, 1, 1), dt.date(2026, 1, 1), None)
    assert one.x("2026-01-01") == 0.0
    assert ["2025-12-31" in one, "2026-01-01" in one, "2026-01-02" in one] == [False, True, False]


def test_a_period_ends_tonight_or_with_its_year():
    f = facts([shot("2024-05-01", 1), shot("2026-01-01", 1)])
    assert stats_facts.period(f, None) == Period(dt.date(2024, 1, 1), OGGI, None)
    assert stats_facts.period(f, 2026) == Period(dt.date(2026, 1, 1), OGGI, 2026)
    assert stats_facts.period(f, 2024) == Period(dt.date(2024, 1, 1), dt.date(2024, 12, 31), 2024)
    until = dt.date(2024, 3, 1)
    assert stats_facts.period(f, 2024, until) == Period(dt.date(2024, 1, 1), until, 2024)


@pytest.mark.parametrize(
    ("values", "parts", "zero", "ticks"),
    [
        ([1.0, 9.0], 4, False, [0.0, 2.0, 4.0, 6.0, 8.0, 10.0]),
        ([2.0, 10.0], 4, False, [2.0, 4.0, 6.0, 8.0, 10.0]),
        ([0.0, 10.0], 4, False, [0.0, 2.5, 5.0, 7.5, 10.0]),
        ([3.0, 11.0], 2, False, [0.0, 5.0, 10.0, 15.0]),
        ([19.4, 21.6], 3, False, [19.0, 20.0, 21.0, 22.0]),
        ([700.0], 4, True, [0.0, 200.0, 400.0, 600.0, 800.0]),
        ([0.0], 4, True, [0.0, 0.25, 0.5, 0.75, 1.0]),
        ([5.0, 40.0], 4, True, [0.0, 10.0, 20.0, 30.0, 40.0]),
    ],
)
def test_an_axis_takes_the_nearest_round_step(values, parts, zero, ticks):
    axis = stats_facts.axis_of(values, parts, zero=zero)
    assert axis == StatsAxis(ticks[0], ticks[-1], ticks)


def test_sizes_in_pixels_go_night_by_night_on_their_own_scale():
    f = facts([shot("2026-01-01", 1)])
    mine = [measure("2026-01-01", 4.0), measure("2026-01-01", 6.0, rig=2)]
    unknown = measure("2026-01-02", 9.0, rig=None)
    assert stats_facts.in_pixels(f, [*mine, unknown]) == 4.0  # median of 2 and 6
    assert stats_facts.in_pixels(f, [unknown]) is None


# -- l'anno -------------------------------------------------------------------------------------


def test_a_year_and_the_one_beside_it_in_full():
    f = facts(
        [
            shot("2025-02-01", 4, frames=40),
            shot("2025-10-10", 9, frames=90),
            shot("2026-02-01", 6, frames=60),
            shot("2026-02-01", 2, rig=2, frames=20),
            shot("2026-06-21", 1, frames=5, dark=0),
        ],
        weather=sky("2025-02-01", "2025-12-31", "2025-02-01", "2025-03-03")
        | sky("2026-01-01", "2026-09-22", "2026-02-01", "2026-02-02", "2026-06-21"),
    )
    now = StatsTotals(3, 2, 265, 2, 2, 9.0 * H, 85, 50)
    before = StatsTotals(2, 1, 242, 0, 1, 4.0 * H, 40, 50)
    more = StatsDifference(1, 5, 45, 0)
    assert stats_year.glance(f, 2026, 2025, None) == StatsGlance(
        now, before, more, "2026-09-30", True
    )
    alone = stats_year.glance(f, 2026, None, 2)
    assert (alone.now.nights, alone.now.integration_s, alone.before, alone.more) == (
        1,
        2 * H,
        None,
        None,
    )
    assert alone.same_day is False
    every = stats_year.glance(f, None, 2025, None)
    assert (every.now.nights, every.before, every.same_day) == (4, None, False)
    whole = stats_year.glance(f, 2025, 2026, None)
    assert (whole.now.nights, whole.same_day, whole.until) == (2, False, "2025-12-31")
    assert whole.before is not None and whole.before.nights == 2


def test_the_year_beside_is_of_the_same_setup():
    f = facts([shot("2025-01-01", 1), shot("2025-01-02", 1, rig=2), shot("2026-01-01", 1)])
    seen = stats_year.glance(f, 2026, 2025, 1)
    assert seen.before is not None and seen.before.nights == 1


def test_frames_of_no_known_setup_bring_no_new_setup():
    f = facts([shot("2026-01-01", 1, rig=None)])
    assert stats_year.volumes(f, 2026, None, None).new_rigs == []


def test_without_a_dark_there_is_no_yield_to_compare():
    f = facts([shot("2025-01-01", 1, dark=None), shot("2026-01-01", 1)])
    seen = stats_year.glance(f, 2026, 2025, None)
    assert seen.before is not None and seen.more is not None
    assert (seen.now.dark_yield_pct, seen.before.dark_yield_pct) == (12, None)
    assert seen.more == StatsDifference(0, 0, 0, None)


def test_every_square_of_the_calendar():
    f = facts(
        [
            shot("2026-01-02", 1),
            shot("2026-01-02", 1),
            shot("2026-01-03", 5),
            shot("2026-01-04", 7, rig=2),
        ],
        weather=sky("2026-01-01", "2026-01-07", "2026-01-01", "2026-01-05", "2026-01-06"),
        elsewhere={"2026-01-06"},
        today=dt.date(2026, 1, 8),
    )
    c = stats_year.calendar_of(f, 2026, 1)
    assert c.days[:9] == [
        StatsDay("2026-01-01", DayKind.QUIET, 0.0, None, 90),  # before the first night
        StatsDay("2026-01-02", DayKind.OUT, 2.0 * H, 1, 10),
        StatsDay("2026-01-03", DayKind.OUT, 5.0 * H, 2, 10),
        StatsDay("2026-01-04", DayKind.OTHER_SETUP, 0.0, None, 10),
        StatsDay("2026-01-05", DayKind.MISSED, 0.0, None, 90),
        StatsDay("2026-01-06", DayKind.ELSEWHERE, 0.0, None, 90),
        StatsDay("2026-01-07", DayKind.QUIET, 0.0, None, 10),
        StatsDay("2026-01-08", DayKind.QUIET, 0.0, None, None),
        StatsDay("2026-01-09", DayKind.FUTURE, 0.0, None, None),
    ]
    assert (c.year, c.nights, c.missed, c.waiting, len(c.days)) == (2026, 2, 1, 0, 365)
    assert c.days[-1].date == "2026-12-31"


def test_the_calendar_counts_the_nights_still_to_come_from_the_archive():
    f = facts([shot("2026-01-01", 1)], today=dt.date(2026, 1, 10))
    assert stats_year.calendar_of(f, 2026, None).waiting == 4


def test_the_hours_of_a_year_beside_another():
    f = facts(
        [
            shot("2025-01-01", 3),
            shot("2025-12-31", 9),
            shot("2026-01-01", 1),
            shot("2026-01-01", 2, rig=2),
            shot("2026-07-01", 4),
        ]
    )
    v = stats_year.volumes(f, 2026, 2025, None)
    assert v.bars == [
        StatsBar("2026-01-01", 0.00137, 3.0 * H, [1, 2]),
        StatsBar("2026-07-01", 0.4959, 4.0 * H, [1]),
    ]
    assert v.running == StatsRunning(
        [StatsSpot(0.00137, 3.0 * H), StatsSpot(0.4959, 7.0 * H)], 7.0 * H, 0.74454
    )
    assert v.running_before == StatsRunning(
        [StatsSpot(0.00137, 3.0 * H), StatsSpot(0.9959, 12.0 * H)], 12.0 * H, 0.9959
    )
    assert (v.monthly, v.before_same_day_s) == (False, 3.0 * H)
    assert v.new_rigs == [StatsNewRig("2026-01-01", 0.00137, 2)]
    assert v.axis == StatsAxis(0.0, 4.0, [0.0, 1.0, 2.0, 3.0, 4.0])
    assert v.running_axis == StatsAxis(0.0, 15.0, [0.0, 5.0, 10.0, 15.0])
    one = stats_year.volumes(f, 2026, 2025, 2)
    assert (one.running.total_s, one.before_same_day_s, one.new_rigs) == (2.0 * H, 0, v.new_rigs)
    assert stats_year.volumes(f, 2026, 2025, 1).new_rigs == []


def test_the_hours_of_every_year_by_month():
    f = facts([shot("2025-12-05", 3), shot("2026-09-01", 1), shot("2026-09-02", 1)])
    v = stats_year.volumes(f, None, 2025, None)
    assert v.bars == [
        StatsBar("2025-12", 0.54631, 3.0 * H, [1]),
        StatsBar("2026-09", 0.97645, 2.0 * H, [1]),
    ]
    assert (v.monthly, v.running_before, v.before_same_day_s) == (True, None, None)
    assert v.running_axis == StatsAxis(0.0, 6.0, [0.0, 2.0, 4.0, 6.0])


def test_the_filters_stack_in_the_same_order_in_every_bar():
    f = facts(
        [
            shot("2025-01-05", 1, flt=2),
            shot("2026-01-05", 2, flt=1, frames=20),
            shot("2026-01-06", 6, flt=2, frames=60),
            shot("2026-02-06", 3, flt=1, frames=30),
            shot("2026-02-06", 1, flt=1, rig=2, frames=10),
            shot("2026-12-06", 2, flt=None, frames=2),
        ]
    )
    order = [2, 1, None]
    bars = stats_year._filter_bars(f, f.shots[1:], order, 2026)
    assert bars[0] == StatsFilterBar(
        1, 8.0 * H, [StatsFilterPart(0, 6.0 * H, 0.75), StatsFilterPart(1, 2.0 * H, 0.25)]
    )
    assert bars[1] == StatsFilterBar(2, 4.0 * H, [StatsFilterPart(1, 4.0 * H, 0.5)])
    assert bars[2] == StatsFilterBar(3, 0.0, [])
    assert bars[11] == StatsFilterBar(12, 2.0 * H, [StatsFilterPart(2, 2.0 * H, 0.25)])
    assert [b.at for b in bars] == list(range(1, 13))
    years = stats_year._filter_bars(f, f.shots, order, None)
    assert [(b.at, b.integration_s / H, len(b.parts)) for b in years] == [
        (2025, 1, 1),
        (2026, 14, 3),
    ]
    thirds = stats_year._filter_bars(f, [shot("2026-01-01", 1), shot("2026-02-01", 3)], [1], 2026)
    assert thirds[0].parts[0].height == 0.3333


def test_no_hours_is_no_height():
    """Un filtro senza una posa scritta: niente ore, e nessuna divisione per zero."""
    f = facts([shot("2026-01-05", 0)])
    assert stats_year._filter_bars(f, f.shots, [1], 2026)[0] == StatsFilterBar(1, 0.0, [])
    one = facts([shot("2026-01-05", 1 / H)])
    second = StatsFilterBar(1, 1.0, [StatsFilterPart(0, 1.0, 1.0)])
    assert stats_year._filter_bars(one, one.shots, [1], 2026)[0] == second


def test_each_setup_of_the_year_in_full():
    f = facts(
        [
            shot("2025-01-01", 50, rig=1),
            shot("2026-01-01", 2, obj=1, frames=20),
            shot("2026-01-02", 1, obj=2, frames=10),
            shot("2026-01-02", 1, obj=None, frames=10),
            shot("2026-01-03", 9, rig=2, frames=90),
        ],
        [
            measure("2025-01-01", 9.0),
            measure("2026-01-01", 3.0),
            measure("2026-01-02", 5.0),
            measure("2026-01-02", 0.5, key=RigMeasure.ECCENTRICITY),
            measure("2026-01-01", 0.4, key=RigMeasure.ECCENTRICITY),
        ],
    )
    first = StatsRigUse(2, 9.0 * H, 90, 1, 1, None, None)
    second = StatsRigUse(1, 4.0 * H, 40, 2, 2, 4.0, 2.0)
    assert stats_year.setups(f, 2026, None) == [first, second]
    assert stats_year.setups(f, 2026, 1) == [second]


# -- la capacita' e il cielo --------------------------------------------------------------------


def test_two_years_of_a_setup_in_full():
    f = facts(
        [shot("2025-03-01", 1), shot("2026-03-01", 1), shot("2026-03-02", 2, rig=2)],
        [
            measure("2025-03-01", 5.0, n=4, q1=4.5, q3=5.5, lost=2),
            measure("2026-03-01", 3.0, n=3, q1=1.0, q3=8.0, lost=1),
            measure("2026-03-02", 4.0, rig=2, n=9, q1=3.5, q3=4.25),
            measure("2026-03-03", None, rig=2, n=0, lost=7),
            measure("2026-03-01", 0.4, key=RigMeasure.ECCENTRICITY),
        ],
    )
    q = stats_quality.quality(f, Asked(FWHM, 2026, 2025, None))
    assert q.points == [
        StatsPoint("2026-03-01", 0.16257, 1, False, 3.0, 1.5, None, None, 3),
        StatsPoint("2026-03-02", 0.1653, 2, False, 4.0, 4.0, 3.5, 4.25, 9),
        StatsPoint("2025-03-01", 0.16257, 1, True, 5.0, 2.5, 4.5, 5.5, 4),
    ]
    assert q.lines == []
    assert q.legend == [
        StatsLegend(1, 3.0, 1.5, 5.0, 2.5),
        StatsLegend(2, 4.0, 4.0, None, None),
    ]
    assert (q.no_airmass, q.rigs, q.pair) == (10, [2, 1], [])
    assert q.axis == StatsAxis(3.0, 6.0, [3.0, 4.0, 5.0, 6.0])
    one = stats_quality.quality(f, Asked(FWHM, 2026, None, 1))
    assert ([p.date for p in one.points], one.no_airmass) == (["2026-03-01"], 1)
    assert one.legend == [StatsLegend(1, 3.0, 1.5, None, None)]
    round_ = stats_quality.quality(f, Asked(RigMeasure.ECCENTRICITY, 2026, None, None))
    assert round_.points == [StatsPoint("2026-03-01", 0.16257, 1, False, 0.4, None, 0.4, 0.4, 10)]
    assert round_.legend == [StatsLegend(1, 0.4, None, None, None)]


def test_the_moving_median_takes_three_nights_on_each_side():
    values = [9.0, 1.0, 2.0, 8.0, 3.0, 7.0, 4.0, 6.0]
    f = facts(
        [shot(f"2026-01-0{i}", 1) for i in range(1, 9)],
        [measure(f"2026-01-0{i}", v) for i, v in enumerate(values, 1)],
    )
    (line,) = stats_quality.quality(f, Asked(FWHM, 2026, None, None)).lines
    assert [s.value for s in line.points] == [5.0, 3.0, 5.0, 4.0, 4.0, 5.0, 6.0, 5.0]
    assert (line.points[0].x, line.rig, line.second) == (0.00137, 1, False)


def test_a_line_crosses_twenty_six_days_and_not_twenty_seven():
    dates = ["2026-01-01", "2026-01-27", "2026-02-23", "2026-02-24"]
    f = facts([shot(d, 1) for d in dates], [measure(d, 3.0) for d in dates])
    lines = stats_quality.quality(f, Asked(FWHM, 2026, None, None)).lines
    assert [len(x.points) for x in lines] == [2, 2]


def test_a_setup_without_measures_does_not_hide_the_next():
    f = facts([shot("2026-01-01", 1)], [measure("2026-01-01", 3.0, rig=2)])
    legend = stats_quality.quality(f, Asked(FWHM, 2026, None, None)).legend
    assert legend == [StatsLegend(2, 3.0, 3.0, None, None)]


def test_two_setups_of_the_same_period():
    f = facts(
        [
            shot("2025-01-01", 99, rig=1),
            shot("2026-01-01", 5, rig=2),
            shot("2026-01-01", 1),
            shot("2026-01-02", 1, rig=None),
            shot("2026-01-03", 3, rig=3),
        ],
        [
            measure("2025-01-01", 8.0),
            measure("2026-01-01", 3.0),
            measure("2026-01-02", 3.0),
            measure("2026-01-01", 2.0, rig=2),
            measure("2026-01-01", 7.0, rig=3),
        ],
    )

    def of(**said):
        return stats_quality.quality(f, Asked(FWHM, 2026, 2025, 1, by_setup=True, **said))

    q = of(second=1)
    assert (q.rigs, q.pair) == ([2, 3, 1], [2, 1])
    assert [(p.date, p.rig, p.second) for p in q.points] == [
        ("2026-01-01", 2, False),
        ("2026-01-01", 1, True),
        ("2026-01-02", 1, True),
    ]
    assert q.lines == [
        StatsLine(1, True, [StatsSpot(0.00137, 3.0), StatsSpot(0.0041, 3.0)]),
    ]
    assert q.legend == [StatsLegend(1, 3.0, 1.5, None, None), StatsLegend(2, 2.0, 2.0, None, None)]
    assert of().pair == [2, 3]
    assert of(first=1, second=1).pair == [1, 2]
    assert of(first=3, second=1).pair == [3, 1]


def test_the_sky_of_a_month_joins_its_setups():
    dark = [
        measure("2026-02-01", 21.0, key=RigMeasure.SQM_DARK),
        measure("2026-02-01", 21.2, rig=2, key=RigMeasure.SQM_DARK),
        measure("2026-03-01", 20.0, key=RigMeasure.SQM_DARK),
    ]
    lit = [measure("2026-02-02", 19.0, key=RigMeasure.SQM_MOON)]
    assert stats_quality._sky_month(dark, lit, 2) == StatsSkyMonth(2, 21.1, 19.0, 2)
    assert stats_quality._sky_month(dark, lit, 4) == StatsSkyMonth(4, None, None, 0)


# -- le stagioni --------------------------------------------------------------------------------


def cell(value=None, nights=0, *, good=None, px=None, years=None, step=None, empty=None):
    return StatsCell(value, good, px, nights, years, step, empty)


def grid(f, measure_, rig=None):
    return stats_seasons.seasons(f, measure_, rig)


def test_the_nights_of_two_years_in_full():
    shots = [
        shot("2025-01-10", 1),
        shot("2025-03-01", 1),
        shot("2025-03-02", 1, rig=2),
        shot("2026-01-01", 1),
        shot("2026-09-01", 1),
    ]
    good = ("2025-01-10", "2025-03-03", "2025-03-04", "2026-01-01", "2026-01-02")
    weather = sky("2025-01-10", "2026-09-24", *good)
    g = grid(facts(shots, weather=weather), SeasonMeasure.NIGHTS)
    first, second = (r.months for r in g.years)
    assert [r.year for r in g.years] == [2025, 2026]
    assert first[0] == cell(1, 1, good=1, step=2)
    assert first[1] == cell(0, 0, good=0, step=0)
    assert first[2] == cell(2, 2, good=2, step=4)
    assert second[0] == cell(1, 1, good=2, step=2)
    assert second[8] == cell(1, 1, good=0, step=2)
    assert second[9] == cell(empty=Empty.FUTURE)
    assert g.means[0] == cell(1.0, 2, good=1.5, years=2, step=2)
    assert g.means[2] == cell(1.0, 2, good=1.0, years=2, step=2)
    assert g.means[8] == cell(0.0, 0, good=0.0, years=1, step=0)  # the September under way is out
    assert g.means[11] == cell(0.0, 0, good=0.0, years=1, step=0)
    # the site began inside winter 24-25: only 25-26 is whole; springs 2 and 0
    assert g.seasons[0] == cell(1.0, 1, good=2.0, years=1)
    assert g.seasons[1] == cell(1.0, 2, good=1.0, years=2)
    assert g.seasons[3] == cell(0.0, 0, good=0.0, years=1)
    assert g.axis == StatsAxis(0.0, 2.0, [0.0, 0.5, 1.0, 1.5, 2.0])
    assert (g.measure, g.seeing_since) == (SeasonMeasure.NIGHTS, None)
    assert (
        grid(facts(shots, weather=weather), SeasonMeasure.NIGHTS, 2).years[0].months[2].value == 1
    )


def test_the_hours_of_a_month_and_their_axis_in_hours():
    f = facts([shot("2026-01-01", 2), shot("2026-01-01", 3), shot("2026-01-02", 1)])
    g = grid(f, SeasonMeasure.HOURS)
    assert g.years[0].months[0] == cell(6.0 * H, 2, step=2)
    assert g.years[0].months[1] == cell(empty=Empty.NOT_OUT)
    assert g.means[1] == cell(0.0, 0, years=1, step=2)
    assert g.axis == StatsAxis(0.0, 6.0, [0.0, 2.0, 4.0, 6.0])
    assert g.seasons[1] == cell(0.0, 0, years=1)


def test_only_unfinished_months_are_better_than_none():
    f = facts([shot("2026-09-10", 3)])
    g = grid(f, SeasonMeasure.HOURS)
    assert g.means[8] == cell(3.0 * H, 1, years=1, step=2)
    assert g.axis == StatsAxis(0.0, 3.0, [0.0, 1.0, 2.0, 3.0])
    assert g.means[7] == cell(empty=Empty.NO_DATA)
    assert g.years[0].months[7] == cell(empty=Empty.BEFORE)
    assert g.seasons[3] == cell(3.0 * H, 1, years=1)
    assert g.seasons[2] == cell(empty=Empty.NO_DATA)


def test_the_sizes_of_a_grid_the_lowest_is_the_best():
    f = facts(
        [*(shot(f"2026-0{m}-01", 1) for m in range(1, 7)), shot("2026-01-02", 1, rig=2)],
        [
            measure("2026-01-01", 5.0),
            measure("2026-01-02", 7.0, rig=2),
            measure("2026-02-01", 2.0),
            measure("2026-03-01", 4.0),
            measure("2026-04-01", None, n=0),
            measure("2026-05-01", 0.3, key=RigMeasure.ECCENTRICITY),
        ],
    )
    g = grid(f, SeasonMeasure.FWHM)
    months = g.years[0].months
    assert months[0] == cell(6.0, 2, px=4.75, step=0)
    assert months[1] == cell(2.0, 1, px=1.0, step=4)
    assert months[2] == cell(4.0, 1, px=2.0, step=2)
    assert months[3] == months[4] == cell(empty=Empty.NO_DATA)
    assert months[5] == cell(empty=Empty.NOT_MEASURED)
    assert g.means[0] == cell(6.0, 2, years=1, step=0)
    assert g.seasons[0] == cell(5.0, 3, px=2.5)
    assert g.seasons[2] == cell(empty=Empty.NOT_MEASURED)
    assert g.axis == StatsAxis(2.0, 6.0, [2.0, 3.0, 4.0, 5.0, 6.0])
    assert grid(f, SeasonMeasure.FWHM, 2).years[0].months[0] == cell(7.0, 1, px=7.0, step=2)
    round_ = grid(f, SeasonMeasure.ECCENTRICITY).years[0].months[4]
    assert round_ == cell(0.3, 1, step=2)


@pytest.mark.parametrize(
    ("asked", "key"),
    [
        (SeasonMeasure.HFD, RigMeasure.HFD),
        (SeasonMeasure.SQM, RigMeasure.SQM_DARK),
        (SeasonMeasure.ECCENTRICITY, RigMeasure.ECCENTRICITY),
    ],
)
def test_each_measure_reads_its_own_rows(asked, key):
    f = facts(
        [shot("2026-01-01", 1)], [measure("2026-01-01", 5.0), measure("2026-01-01", 2.0, key=key)]
    )
    assert grid(f, asked).years[0].months[0].value == 2.0


def test_tonight_counts_already():
    f = facts([shot("2026-09-01", 1), shot("2026-09-30", 2)])
    assert grid(f, SeasonMeasure.HOURS).years[0].months[8].value == 3.0 * H


def test_a_season_never_lived_has_no_data():
    f = facts([shot("2026-09-10", 3)], [measure("2026-09-10", 3.0)])
    assert grid(f, SeasonMeasure.FWHM).seasons[1] == cell(empty=Empty.NO_DATA)


def test_the_steps_split_the_range_in_five():
    values = [0.0, 1.9, 2.0, 3.9, 4.0, 6.0, 8.0, 10.0]
    up = stats_seasons._shade(values, lower=False)
    down = stats_seasons._shade(values, lower=True)
    assert [up(cell(v)).step for v in values] == [0, 0, 1, 1, 2, 3, 4, 4]
    assert [down(cell(v)).step for v in (0.0, 1.9, 5.0, 8.5, 10.0)] == [4, 4, 2, 0, 0]
    # a mean of several years stays inside the grid's own range
    assert [up(cell(v)).step for v in (-5.0, 20.0)] == [0, 4]
    assert [down(cell(v)).step for v in (-5.0, 20.0)] == [4, 0]
    assert up(cell()).step is None


def test_the_sky_s_transparency_and_why_it_misses():
    weather = {
        "2026-01-01": Weather(10, False),
        "2026-01-02": Weather(30, False),
        "2026-02-01": Weather(None, False),
    }
    f = facts([shot("2026-01-01", 1)], weather=weather, refused={"2026-02-28"})
    months = grid(f, SeasonMeasure.TRANSPARENCY).years[0].months
    assert months[0] == cell(20.0, 2, step=2)
    assert months[1] == months[2] == cell(empty=Empty.WAITING)
    whole = {f"2026-03-{d:02}": Weather(None, False) for d in range(1, 32)}
    f = facts([shot("2026-03-01", 1)], weather=whole)
    assert grid(f, SeasonMeasure.TRANSPARENCY).years[0].months[2] == cell(empty=Empty.NO_DATA)


def test_the_seeing_kept_and_not():
    f = facts([shot("2026-01-01", 1)], seeing={"2026-02-28": 2.0, "2026-04-01": 3.0})
    g = grid(f, SeasonMeasure.SEEING)
    months = g.years[0].months
    assert months[0] == cell(empty=Empty.NOT_ARCHIVED)
    assert months[1] == cell(2.0, 1, step=4)
    assert months[2] == cell(empty=Empty.NO_DATA)
    assert months[3] == cell(3.0, 1, step=0)
    assert g.seeing_since == "2026-02-28"
    # the night it began on is not before it
    on_the_day = facts([shot("2026-01-01", 1)], seeing={"2026-02-01": 1.0})
    assert stats_seasons._of_seeing(on_the_day, ["2026-01-31", "2026-02-01"]).value == 1.0
    assert stats_seasons._of_seeing(on_the_day, ["2026-01-31"]).empty == Empty.NOT_ARCHIVED
    assert stats_seasons._of_seeing(on_the_day, ["2026-02-02"]).empty == Empty.NO_DATA


def test_a_month_is_whole_the_day_after_it_ends():
    october = dt.date(2026, 10, 1)
    shots = [shot("2025-09-01", 1), shot("2026-09-01", 1), shot("2026-09-02", 1)]
    assert grid(facts(shots, today=october), SeasonMeasure.NIGHTS).means[8].value == 1.5
    assert grid(facts(shots), SeasonMeasure.NIGHTS).means[8].value == 1.0
    # the site began on the month's last night: that month counts
    late = [shot("2025-01-31", 1), shot("2026-01-01", 1), shot("2026-01-02", 1)]
    assert grid(facts(late), SeasonMeasure.NIGHTS).means[0].value == 1.5
