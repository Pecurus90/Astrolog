"""Il giudizio di ogni misura, ora per ora e per la notte: la parola, da che ora e quante ore, la
media sui numeri veri, il picco, e l'ordine in cui la pagina le mostra.

Ogni soglia ha la sua prova di confine: se qualcuno sposta un numero, cade la prova che dice da
dove veniva. Il semaforo lo decidono solo le nuvole; le altre misure pesano accanto.
"""

import pytest

from astrolog.levels import MoonRule
from astrolog.weather import judge, score
from test_weather_verdict import notte, ora


def livello(misura, **valori):
    """Il giudizio di un'ora sola con questi valori."""
    return judge.hour_levels(ora("2026-09-25T22:00:00+02:00", **valori), MoonRule()).get(misura)


def misure(ore):
    return {m.code: m for m in judge.measures(ore, score.assess(ore), MoonRule())}


@pytest.mark.parametrize(
    ("misura", "campo", "valori"),
    [
        # okta WMO 2700 come classi METAR: FEW fino a 2/8, SCT fino a 4/8
        (
            "cloud_low",
            "cloud_low_pct",
            [(25.0, "go"), (25.1, "marginal"), (50.0, "marginal"), (50.1, "nogo")],
        ),
        # qualunque pioggia
        ("rain", "precip_mm", [(0.0, "go"), (0.1, "nogo")]),
        # iTelescope chiude con raffiche oltre 25 km/h
        ("gust", "wind_gust_kmh", [(25.0, "go"), (25.1, "nogo")]),
        # Beaufort 4 da 20 km/h, 5 da 29
        (
            "wind",
            "wind_kmh",
            [(19.9, "go"), (20.0, "marginal"), (28.9, "marginal"), (29.0, "nogo")],
        ),
        # meteoblue: oltre 35 m/s (126 km/h) seeing cattivo
        ("jet", "wind_250hpa_kmh", [(125.9, "go"), (126.0, "nogo")]),
        # Canadian Meteorological Centre: fino a 2" discreto, 2-4" moderato, oltre 4" scarso
        (
            "seeing",
            "seeing_arcsec",
            [(2.0, "go"), (2.1, "marginal"), (4.0, "marginal"), (4.1, "nogo")],
        ),
        # NASA Earth Observatory: sotto 0,1 limpido, 1 molto fosco; in mezzo nessuna parola
        (
            "aerosol",
            "aerosol_optical_depth",
            [(0.09, "go"), (0.1, None), (0.99, None), (1.0, "nogo")],
        ),
        # ING: buio sotto 0,25 illuminata, grigio fino a 0,65, poi chiaro; il calendario conta
        # buona la notte sotto il 25 %, la stessa scala
        (
            "moon",
            "moon_illumination_pct",
            [(24.9, "go"), (25.0, "marginal"), (64.9, "marginal"), (65.0, "nogo")],
        ),
        # WMO: nebbia sotto 1 km di visibilita', foschia da 1 km in su
        ("visibility", "visibility_km", [(1.0, "go"), (0.9, "nogo")]),
    ],
)
def test_each_measure_judges_an_hour_at_the_edges_of_its_source(misura, campo, valori):
    for valore, atteso in valori:
        assert livello(misura, **{campo: valore}) == atteso, (misura, valore)


def test_condensation_comes_when_the_spread_falls_under_the_hours_dew_threshold():
    """Beysens 2016, Eq. 25: rugiada se la resa e' positiva, cioe' scarto sotto la soglia
    dell'ora; sulla soglia la resa e' zero, niente rugiada. Incerta, mai niente: serve la fascia,
    la nebbia la dice la visibilita'."""
    soglia = {"dew_threshold_c": 4.0}
    assert livello("condensation", temperature_c=10.0, dew_point_c=6.0, **soglia) == "go"
    assert livello("condensation", temperature_c=10.0, dew_point_c=6.1, **soglia) == "marginal"
    assert livello("condensation", temperature_c=10.0, dew_point_c=10.0, **soglia) == "marginal"
    assert livello("condensation", temperature_c=10.0, dew_point_c=None, **soglia) is None
    assert (
        livello("condensation", temperature_c=10.0, dew_point_c=6.0, dew_threshold_c=None) is None
    )


def test_a_clear_calm_night_has_dew_at_a_spread_the_old_three_degrees_called_dry():
    """Sereno e calmo, rugiada a 4 gradi: soglia di Beysens 5,1; i vecchi 3 gradi dicevano asciutto.
    Coperto, la stessa aria resta asciutta."""
    assert livello("condensation", temperature_c=8.0, dew_point_c=4.0) == "marginal"
    assert livello("condensation", temperature_c=9.2, dew_point_c=4.0) == "go"
    assert (
        livello("condensation", temperature_c=5.0, dew_point_c=4.0, cloud_total_pct=100.0) == "go"
    )


def test_a_missing_value_has_no_judgement_and_a_neutral_measure_never_has_one():
    assert livello("seeing", seeing_arcsec=None) is None
    assert "dust" not in judge.hour_levels(ora("2026-09-25T22:00:00+02:00"), MoonRule())
    assert "cloud" in judge.hour_levels(ora("2026-09-25T22:00:00+02:00"), MoonRule())


def test_the_moon_down_has_no_judgement():
    """La Luna pesa solo sopra l'orizzonte: sotto, l'ora non porta la sua percentuale."""
    assert livello("moon", moon_illumination_pct=None) is None


def test_a_measure_takes_the_worst_hour_of_the_night_and_says_its_hours():
    """Vento incerto alle 20, niente alle 21 e alle 23: la notte e' "niente", dalle 21 alle 24,
    due ore -- quelle con quella parola, e il conto dice che in mezzo ce n'e' una diversa."""
    detto = misure(notte({"wind_kmh": 22.0}, {"wind_kmh": 30.0}, {}, {"wind_kmh": 31.0}))["wind"]
    assert detto.level == "nogo"
    assert (detto.since, detto.until, detto.hours) == (
        "2026-09-25T21:00:00+02:00",
        "2026-09-26T00:00:00+02:00",
        2,
    )
    assert detto.weighs


def test_the_night_value_is_the_mean_of_the_true_numbers_and_rain_is_a_total():
    ore = notte({"wind_kmh": 10.0, "precip_mm": 0.5}, {"wind_kmh": 20.0, "precip_mm": 1.0})
    detto = misure(ore)
    assert detto["wind"].value == 15.0
    assert detto["rain"].value == 1.5


def test_the_night_value_and_the_peak_are_whole_numbers_where_the_board_shows_them_whole():
    """Nuvole, vento, jet stream, temperatura, polvere: interi, come nelle tavole v37. Pioggia e
    seeing tengono un decimale, l'aerosol due."""
    ore = notte(
        {"cloud_total_pct": 31.0, "wind_kmh": 1.4, "wind_250hpa_kmh": 101.8, "dust_ugm3": 2.4},
        {"cloud_total_pct": 31.7, "wind_kmh": 2.5, "wind_250hpa_kmh": 113.8, "dust_ugm3": 2.4},
    )
    fini = misure(notte({"precip_mm": 0.26, "seeing_arcsec": 1.44, "aerosol_optical_depth": 0.137}))
    detto = misure(ore)
    assert (detto["cloud"].value, detto["wind"].value, detto["dust"].value) == (31.0, 2.0, 2.0)
    assert (detto["jet"].value, detto["jet"].peak) == (108.0, 114.0)
    assert (fini["rain"].value, fini["seeing"].value, fini["aerosol"].value) == (0.3, 1.4, 0.14)


def test_the_spread_is_written_to_the_tenth_the_service_gives():
    """La soglia cambia ogni ora: lo scarto si scrive al decimale, come arriva, e la soglia
    dell'ora si scrive dalla sua parte (`dew.shown_threshold`)."""
    fredda, tiepida = (
        {"temperature_c": 6.6, "dew_point_c": 4.0},
        {"temperature_c": 9.0, "dew_point_c": 4.0},
    )
    detto = misure(notte(fredda, tiepida))
    assert detto["condensation"].value == 2.6
    assert detto["condensation"].level == "marginal"
    # the temperature has no threshold: it rounds as a number does
    assert detto["temperature"].value == 7.0


def test_a_shown_number_never_crosses_the_threshold_its_word_did_not_cross():
    """Un jet a 125,6 e' "buona" (non adatta da 126): scritto "126" starebbe sulla soglia tracciata.
    Vale in salita e in discesa, per il valore e per il picco, con la soglia stretta e non."""
    ore = notte(
        {"cloud_low_pct": 50.4, "wind_kmh": 19.6, "wind_gust_kmh": 25.4, "wind_250hpa_kmh": 125.6},
        {"cloud_low_pct": 50.4, "wind_kmh": 19.6, "wind_gust_kmh": 25.4, "wind_250hpa_kmh": 125.6},
    )
    detto = misure(ore)
    assert (detto["jet"].level, detto["jet"].value, detto["jet"].peak) == ("go", 125.0, 125.0)
    # over 25 the gust is no-go: 25.4 written "25" would deny it, the number goes up
    assert (detto["gust"].level, detto["gust"].peak) == ("nogo", 26.0)
    assert (detto["wind"].level, detto["wind"].value) == ("go", 19.0)
    # over 50 the low clouds are no-go, and 50 itself is not: the number goes up
    assert (detto["cloud_low"].level, detto["cloud_low"].value) == ("nogo", 51.0)


def test_a_hazy_hour_without_a_word_is_worse_than_a_clear_one():
    """Aerosol 0,5 alle 20 e alle 21, 0,09 alle 22: la notte non e' "limpida" per un'ora sola."""
    ore = notte(
        {"aerosol_optical_depth": 0.5},
        {"aerosol_optical_depth": 0.5},
        {"aerosol_optical_depth": 0.09},
    )
    assert misure(ore)["aerosol"].level is None


def test_the_peak_is_the_worst_hour_and_says_when():
    ore = notte({"wind_gust_kmh": 12.0}, {"wind_gust_kmh": 35.0}, {"wind_gust_kmh": 20.0})
    raffica = misure(ore)["gust"]
    assert (raffica.peak, raffica.peak_at) == (35.0, "2026-09-25T21:00:00+02:00")
    freddo = misure(notte({"temperature_c": 8.0}, {"temperature_c": 3.0}))["temperature"]
    assert (freddo.peak, freddo.peak_at) == (3.0, "2026-09-25T21:00:00+02:00")


def test_a_measure_known_only_in_part_of_the_night_says_which_part():
    """Seeing fino alle 22: la media e' di quelle ore, e la pagina dice "media fino alle 22"."""
    ore = notte({"seeing_arcsec": 1.0}, {"seeing_arcsec": 2.0}, {"seeing_arcsec": None})
    seeing = misure(ore)["seeing"]
    assert seeing.value == 1.5
    assert (seeing.known_hours, seeing.known_since, seeing.known_until) == (
        2,
        "2026-09-25T20:00:00+02:00",
        "2026-09-25T22:00:00+02:00",
    )


def test_only_the_dark_is_judged_for_the_night():
    """Le raffiche del pomeriggio non pesano sulla notte."""
    ore = notte({}, prima=("day", "civil"))
    ore[0].values["wind_gust_kmh"] = 60.0
    assert misure(ore)["gust"].level == "go"


def test_the_clouds_are_the_verdict_and_never_weigh():
    """Il totale delle nuvole e' il semaforo: la sua parola e' il verdetto, e non sta fra cio' che
    pesa."""
    nuvole = misure(notte({"cloud_total_pct": 40.0}))["cloud"]
    assert nuvole.level == "marginal"
    assert not nuvole.weighs


def test_the_clouds_count_the_hours_as_bad_as_the_verdict_or_worse():
    """Nuvole 0, 0, 100, 60: media 40, incerta; nessuna ora e' incerta, ma due sono peggio: sono
    quelle le ore che il verdetto ha visto."""
    ore = notte(*({"cloud_total_pct": c} for c in (0.0, 0.0, 100.0, 60.0)))
    nuvole = misure(ore)["cloud"]
    assert (nuvole.level, nuvole.since, nuvole.hours) == (
        "marginal",
        "2026-09-25T22:00:00+02:00",
        2,
    )


def test_good_and_neutral_measures_do_not_weigh():
    detto = misure(notte({"aerosol_optical_depth": 0.05, "dust_ugm3": 99.0}))
    assert detto["aerosol"].level == "go"
    assert not detto["aerosol"].weighs
    assert detto["dust"].level is None
    assert not detto["dust"].weighs


def test_the_moon_is_left_out_when_it_is_never_up_in_the_dark():
    assert "moon" not in misure(notte({}, {}))
    assert misure(notte({}, {"moon_illumination_pct": 60.0}))["moon"].weighs


@pytest.mark.parametrize(
    ("buie", "da_subito", "fino_in_fondo"),
    [
        (
            [
                {"moon_illumination_pct": 60.0},
                {"moon_illumination_pct": 60.0},
                {"moon_illumination_pct": 60.0},
            ],
            True,
            True,
        ),
        ([{}, {"moon_illumination_pct": 60.0}, {"moon_illumination_pct": 60.0}], False, True),
        ([{"moon_illumination_pct": 60.0}, {"moon_illumination_pct": 60.0}, {}], True, False),
        ([{}, {"moon_illumination_pct": 60.0}, {}], False, False),
    ],
)
def test_a_measure_says_whether_its_known_hours_reach_the_ends_of_the_night(
    buie, da_subito, fino_in_fondo
):
    """La Luna che sorge, che tramonta, su tutta la notte, su solo a meta': la frase cambia."""
    luna = misure(notte(*buie))["moon"]
    assert (luna.known_from_start, luna.known_to_end) == (da_subito, fino_in_fondo)


def test_whole_night_is_said_by_the_backend_a_gap_in_the_middle_is_not_the_whole_night():
    """Issue #141: "tutta la notte" lo dice il backend. La Luna su alla prima e all'ultima ora, giu'
    in mezzo, tocca i due capi ma non copre la notte; la pagina diceva "tutta la notte"."""
    a_meta = misure(notte({"moon_illumination_pct": 60.0}, {}, {"moon_illumination_pct": 60.0}))[
        "moon"
    ]
    assert (a_meta.known_from_start, a_meta.known_to_end) == (True, True)
    assert not a_meta.known_all_night
    assert misure(notte(*[{"moon_illumination_pct": 60.0}] * 3))["moon"].known_all_night
    ventosa = misure(notte(*[{"wind_kmh": 22.0}] * 3))["wind"]
    assert (ventosa.level, ventosa.all_night) == ("marginal", True)
    a_tratti = misure(notte({"wind_kmh": 22.0}, {}, {"wind_kmh": 22.0}))["wind"]
    assert (a_tratti.level, a_tratti.all_night) == ("marginal", False)


def test_seeing_estimated_from_the_jet_has_no_known_hours_so_not_the_whole_night():
    """Revisione #141: il seeing preso dal jet non ha ore sue; non copre la notte."""
    stimato = misure(notte(*[{"wind_250hpa_kmh": 150.0}] * 3))["seeing"]
    assert (stimato.estimated_from, stimato.known_hours) == ("jet", 0)
    assert not stimato.known_all_night


def test_the_order_is_clouds_then_nogo_then_marginal_then_go_earliest_first_then_neutral():
    ore = notte(
        {"wind_kmh": 22.0},
        {"wind_gust_kmh": 30.0, "seeing_arcsec": 1.0},
        {"precip_mm": 0.2, "seeing_arcsec": 1.0},
    )
    codici = [m.code for m in judge.measures(ore, score.assess(ore), MoonRule())]
    # le nuvole e le nuvole basse aprono sempre: sono le carte del semaforo
    assert codici[:2] == ["cloud", "cloud_low"]
    assert codici[2:5] == ["gust", "rain", "wind"]
    giudicate = [c for c in codici if c in judge.SCALES]
    neutre = [c for c in codici if c not in judge.SCALES]
    assert codici == giudicate + neutre
    assert neutre == [c for c in judge.NEUTRAL if c in neutre]


def test_without_seeing_a_strong_jet_says_poor_seeing_as_an_estimate():
    """Senza il numero di Meteoblue, un jet da 126 km/h dice seeing scarso, detto come stima
    (ADR 0034; Marco, 6/11): le sue ore, nessun numero in km/h spacciato per secondi d'arco."""
    ore = notte({"wind_250hpa_kmh": 100.0}, {"wind_250hpa_kmh": 130.0}, {"wind_250hpa_kmh": 140.0})
    seeing = misure(ore)["seeing"]
    # non pesa: negli Altri fattori c'e' gia' il jet, con le stesse ore
    assert (seeing.level, seeing.estimated_from, seeing.weighs) == ("nogo", "jet", False)
    assert (seeing.since, seeing.hours) == ("2026-09-25T21:00:00+02:00", 2)
    assert (seeing.value, seeing.peak, seeing.axis_max, seeing.known_hours) == (None, None, None, 0)
    assert (seeing.peak_at, seeing.peak_until) == (None, None)


def test_the_seeing_estimated_from_the_jet_sorts_last_among_the_judged_measures():
    """Rango piu' basso, come nella tavola v82: la stima non sta fra le misure non adatte."""
    ore = notte({"wind_250hpa_kmh": 130.0, "wind_kmh": 5.0}, {"wind_250hpa_kmh": 130.0})
    codici = [m.code for m in judge.measures(ore, score.assess(ore), MoonRule())]
    assert codici.index("seeing") > codici.index("wind")


@pytest.mark.parametrize(
    "ora",
    [
        {"wind_250hpa_kmh": 125.0},  # sotto la soglia: nessun "buono" senza fonte
        {"wind_250hpa_kmh": 130.0, "seeing_arcsec": 1.5},  # col numero vale il numero
    ],
)
def test_the_jet_says_nothing_of_seeing_below_its_threshold_or_beside_the_number(ora):
    seeing = misure(notte(ora, ora))["seeing"]
    assert seeing.estimated_from is None
    assert seeing.level == (None if "seeing_arcsec" not in ora else "go")


def test_every_scale_is_sent_with_its_steps():
    """Le soglie arrivano dal backend, le stesse del giudizio: la scala a destra le disegna."""
    passi = {s.code: s.steps for s in judge.scales(MoonRule())}
    assert passi["wind"] == [
        judge.Step("nogo", 29.0, strict=False),
        judge.Step("marginal", 20.0, strict=False),
    ]
    assert passi["aerosol"] == [
        judge.Step("nogo", 1.0, strict=False),
        judge.Step(None, 0.1, strict=False),
    ]
    assert set(passi) == set(judge.SCALES)


def test_each_card_says_the_night_as_it_matters():
    """Il freddo conta al minimo, la rugiada al minimo fra aria e punto di rugiada, la visibilita'
    al minimo; il resto in media, la pioggia in tutto."""
    ore = notte(
        {"temperature_c": 8.0, "dew_point_c": 4.0, "visibility_km": 12.0},
        {"temperature_c": 5.0, "dew_point_c": 4.0, "visibility_km": 0.4},
    )
    detto = misure(ore)
    assert detto["temperature"].value == 5.0
    assert detto["condensation"].value == 1.0
    assert detto["visibility"].value == 0.4


def test_the_cards_that_repeated_another_are_gone():
    """Il vento a 200 hPa ripeteva il jet stream a 250, l'umidita' la condensa."""
    assert not {"humidity", "wind_200"} & set(judge.Measure)


def test_fog_weighs_beside_the_verdict_with_its_hours():
    ore = notte({"visibility_km": 8.0}, {"visibility_km": 0.6}, {"visibility_km": 0.3})
    nebbia = misure(ore)["visibility"]
    assert (nebbia.level, nebbia.weighs, nebbia.hours) == ("nogo", True, 2)
    assert nebbia.since == "2026-09-25T21:00:00+02:00"


def test_a_measure_says_each_bad_word_with_its_hours():
    """Vento incerto alle 20 e alle 22, niente alle 21: ogni tratto continuo col suo intervallo,
    mai un intervallo di tre ore per due (tavola v82, `intervallo` unisce i tratti)."""
    ore = notte({"wind_kmh": 22.0}, {"wind_kmh": 30.0}, {"wind_kmh": 22.0})
    assert misure(ore)["wind"].spans == [
        judge.Span("marginal", "2026-09-25T20:00:00+02:00", "2026-09-25T21:00:00+02:00", 1),
        judge.Span("nogo", "2026-09-25T21:00:00+02:00", "2026-09-25T22:00:00+02:00", 1),
        judge.Span("marginal", "2026-09-25T22:00:00+02:00", "2026-09-25T23:00:00+02:00", 1),
    ]
    assert misure(notte({}))["wind"].spans == []


def test_the_peak_ends_at_the_next_hour():
    """ "Picco tra le 21 e le 22": la fine e' l'ora dopo, letta dalla notte."""
    ore = notte({"wind_gust_kmh": 12.0}, {"wind_gust_kmh": 35.0}, {})
    assert misure(ore)["gust"].peak_until == "2026-09-25T22:00:00+02:00"


def test_each_chart_has_its_axis_over_the_hours_the_page_draws():
    """Il vento sale almeno a 45 km/h, o alle raffiche se sono piu' forti; le nuvole vanno da 0 a
    100; temperatura e rugiada da quella piu' bassa a quella piu' alta."""
    calmo = misure(notte({"wind_kmh": 10.0, "wind_gust_kmh": 20.0}))
    assert (calmo["wind"].axis_min, calmo["wind"].axis_max) == (0.0, 45.0)
    raffiche = misure(notte({"wind_kmh": 10.0, "wind_gust_kmh": 60.0}))
    assert raffiche["wind"].axis_max == 60.0
    assert (calmo["cloud"].axis_min, calmo["cloud"].axis_max) == (0.0, 100.0)
    aria = misure(notte({"temperature_c": 9.0, "dew_point_c": 2.0}, {"temperature_c": 12.0}))
    assert (aria["temperature"].axis_min, aria["temperature"].axis_max) == (2.0, 12.0)


def test_the_visibility_chart_stops_at_20_km_and_squeezes_the_high_values():
    """La nebbia sta sotto 1 km: su una scala che arriva a 40 la soglia non si legge. La scala va
    da 0 a 20 anche in una notte limpida, e cresce con la radice; le altre restano lineari."""
    limpida = misure(notte({"visibility_km": 41.0, "wind_kmh": 10.0}))
    assert (limpida["visibility"].axis_min, limpida["visibility"].axis_max) == (0.0, 20.0)
    assert limpida["visibility"].axis_curve == "sqrt"
    assert limpida["wind"].axis_curve == "linear"
