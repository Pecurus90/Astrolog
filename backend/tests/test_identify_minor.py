"""**La cometa puntata** (passo 41.4, ADR 0026): con le orbite scaricate, una cometa o un asteroide
al centro del campo risolto all'ora del frame e' l'oggetto, col nome completo del MPC; un oggetto
di catalogo piu' vicino al centro lo batte, e un asteroide di passaggio non ruba la galassia (Marco,
2/12/2026). Senza orbite tutto resta come prima.

Il cielo dei test e' vero: 12P/Pons-Brooks l'11/3/2024 alle 18:10:50 UTC sta, per JPL Horizons
(JPL#K242/85), a 8,296967 +32,666335; il campo e' quello di un frame di Marco, 2,29 x 1,53 gradi.
"""

import pytest

from astrolog import units
from astrolog.ephemeris.minor import MinorSeen
from astrolog.ephemeris.mpc import Kind
from astrolog.spine import identify, object_answer
from astrolog.spine import identify_bodies as corpi
from astrolog.spine import identify_decide as decide
from astrolog.spine.declarations import UnknownTargetError
from astrolog.vocab import bodies as chiavi
from astrolog.vocab.moving import designation_of
from identify_bench import corri, nomi_di, oggetto_di, posa
from test_ephemeris_minor import DODICI_P, VESTA
from test_identify_decide import voce

QUANDO = "2024-03-11T18:10:50"
DODICI_P_IN_CIELO = (8.296967265, 32.666335348)
CAMPO = (2.29, 1.53)
WCS = {"ra_deg": 8.2607, "dec_deg": 32.6922, "width_deg": 2.29, "height_deg": 1.53,
       "rotation_deg": 0.0, "scale_arcsec_px": 1.58}  # fmt: skip


def _orbite(conn, *righe):
    for riga, nome, tipo in righe:
        des = designation_of(nome) or nome
        conn.execute(
            "INSERT INTO minor_bodies(designation, name, kind, line, updated_at)"
            " VALUES(?, ?, ?, ?, 'now')",
            (des, nome, tipo, riga),
        )


def _dodici_p(conn):
    _orbite(conn, (DODICI_P, "12P/Pons-Brooks", "comet"))


# --- il vocabolario: dalla sigla scritta alla designazione del MPC ------------------------


@pytest.mark.parametrize(
    ("scritto", "designazione"),
    [("12P", "12P"), ("12P/Pons-Brooks", "12P"), ("12p_Pons-Brooks", "12P"), ("73P-C", "73P-C"),
     ("C/2023 A3 (Tsuchinshan-ATLAS)", "C/2023 A3"), ("C_2023_A3", "C/2023 A3"),
     ("c/2020 f3", "C/2020 F3"), ("(4) Vesta", "4"), ("2023 DZ2", "2023 DZ2"),
     ("M 31", None), ("433 Eros", None), ("", None), (None, None)],
)  # fmt: skip
def test_a_written_designation_becomes_the_mpc_one(scritto, designazione):
    assert designation_of(scritto) == designazione


def test_the_key_of_a_minor_body_is_its_designation():
    assert chiavi.minor_slug("C/2023 A3") == "minor:C/2023 A3"
    assert chiavi.minor_of_slug("minor:12P") == "12P"
    assert chiavi.is_builtin_slug("minor:12P") and chiavi.is_builtin_slug("body:moon")
    assert not chiavi.is_builtin_slug("m-31") and not chiavi.is_builtin_slug("body:pluto")


# --- puntato al centro, puro --------------------------------------------------------------


def _visto(ra=8.2607, dec=32.6922, des="12P", mag: float | None = 6.6, kind=Kind.COMET):
    return MinorSeen(des, ra, dec, mag, kind)


def test_the_cone_is_a_quarter_of_the_short_side_and_never_past_fifteen_arcmin():
    assert corpi.pointed_radius_deg(WCS) == pytest.approx(0.25)  # 1,53 / 4 = 0,38: tetto 15'
    stretto = {**WCS, "width_deg": 0.6, "height_deg": 0.4}
    assert corpi.pointed_radius_deg(stretto) == pytest.approx(0.1)
    assert corpi.pointed_radius_deg({**WCS, "width_deg": None}) is None


def test_a_comet_at_the_centre_is_pointed_and_says_how_far():
    p = corpi.minor_pointed(WCS, [_visto(*DODICI_P_IN_CIELO)])
    assert p is not None
    assert p.designation == "12P"
    assert p.off_deg == pytest.approx(2.6 / 60, abs=0.2 / 60)


def test_a_comet_past_the_cone_is_not_pointed():
    assert corpi.minor_pointed(WCS, [_visto(dec=32.6922 + 0.3)]) is None


def test_an_asteroid_fainter_than_twelve_is_not_pointed():
    assert corpi.minor_pointed(WCS, [_visto(des="4", mag=12.4, kind=Kind.ASTEROID)]) is None
    assert corpi.minor_pointed(WCS, [_visto(des="4", mag=7.9, kind=Kind.ASTEROID)]) is not None


def test_a_comet_fainter_than_fourteen_or_without_magnitude_is_not_pointed():
    """C/2001 W5 (SOHO), radente distrutta nel 2001, sta nel 2025 a 46 au senza H: nell'archivio di
    Marco cadeva a 12' dal centro di 21 frame di galassie."""
    assert corpi.minor_pointed(WCS, [_visto(mag=14.5)]) is None
    assert corpi.minor_pointed(WCS, [_visto(mag=None)]) is None
    assert corpi.minor_pointed(WCS, [_visto(mag=13.9)]) is not None


def test_the_edges_are_inside_the_cone_and_the_magnitude_limit():
    """Al limite esatto si e' dentro: il cono e la magnitudine sono "fino a"."""
    sul_bordo = units.angular_separation_deg(8.2607, 32.6922, 8.2607, 32.8922)
    stretto = {**WCS, "width_deg": sul_bordo * 4, "height_deg": sul_bordo * 4}
    assert corpi.pointed_radius_deg(stretto) == sul_bordo
    assert corpi.minor_pointed(stretto, [_visto(dec=32.8922)]) is not None
    asteroide = _visto(des="4", mag=12.0, kind=Kind.ASTEROID)
    assert corpi.minor_pointed(WCS, [asteroide]) is not None


def test_of_two_the_nearest_to_the_centre():
    p = corpi.minor_pointed(WCS, [_visto(dec=32.6922 + 0.1, des="A"), _visto(des="B")])
    assert p is not None
    assert p.designation == "B"


# --- la decisione, pura -------------------------------------------------------------------


def _puntata(des="12P", off=0.04):
    return corpi.MinorPointed(des, off)


def _galassia(sep, in_frame=True):
    """Una voce del cono, come in `test_identify_decide.voce`: conta solo dove sta."""
    return voce("m-31", sep=sep, in_frame=in_frame)


def test_a_pointed_comet_alone_is_the_object_with_certainty():
    d = decide.decide(raw_name=None, hit=None, cands=[], fov_radius_deg=1.4, body=_puntata())
    assert (d.branch, d.slug, d.name) == (decide.Branch.MOVING, "minor:12P", None)
    assert (d.method, d.confidence, d.review) == ("ephemeris", "certain", False)


def test_a_galaxy_nearer_the_centre_keeps_its_frame():
    d = decide.decide(raw_name=None, hit=None, cands=[_galassia(0.02)], fov_radius_deg=1.4,
                      body=_puntata(off=0.1))  # fmt: skip
    assert d.slug == "m-31"


def test_a_galaxy_as_far_as_the_comet_lets_the_comet_win_but_asks():
    d = decide.decide(raw_name=None, hit=None, cands=[_galassia(0.1)], fov_radius_deg=1.4,
                      body=_puntata(off=0.1))  # fmt: skip
    assert (d.slug, d.confidence, d.review) == ("minor:12P", "low", True)


def test_a_galaxy_farther_out_lets_the_comet_win_but_asks():
    d = decide.decide(raw_name=None, hit=None, cands=[_galassia(0.5)], fov_radius_deg=1.4,
                      body=_puntata(off=0.05))  # fmt: skip
    assert (d.slug, d.confidence, d.review) == ("minor:12P", "low", True)


def test_the_file_naming_the_pointed_comet_makes_it_certain_even_beside_a_galaxy():
    d = decide.decide(raw_name="12P", hit=None, cands=[_galassia(0.5)], fov_radius_deg=1.4,
                      body=_puntata(off=0.05))  # fmt: skip
    assert (d.slug, d.confidence, d.review) == ("minor:12P", "certain", False)


def test_a_planet_in_the_field_beats_a_comet(archivio, monkeypatch):
    """Il cielo da' un corpo solo: il pianeta, se c'e', poi la cometa (`identify._one_frame`)."""
    _dodici_p(archivio)
    giove = corpi.InField("jupiter", sure=True)
    monkeypatch.setattr(
        identify,
        "_bodies_placed",
        lambda _c, ids: ({i: giove for i in ids}, {i: _puntata() for i in ids}),
    )
    frame = posa(archivio, cielo=DODICI_P_IN_CIELO, quando=QUANDO, campo=CAMPO)
    corri(archivio)
    assert oggetto_di(archivio, frame)["catalog_slug"] == "body:jupiter"


# --- con l'archivio -----------------------------------------------------------------------


def test_a_designation_the_orbits_hold_becomes_the_key_and_drops_the_free_name(archivio):
    _dodici_p(archivio)
    libero = decide.Decision(decide.Branch.MOVING, name="12P/Pons-Brooks")
    d = identify._to_minor_key(archivio, libero)
    assert (d.slug, d.name) == ("minor:12P", None)


def test_the_comets_seen_are_one_list_per_frame_pointed(archivio, monkeypatch):
    _dodici_p(archivio)
    f1 = posa(archivio, cielo=DODICI_P_IN_CIELO, quando=QUANDO, campo=CAMPO, hash_="a")
    f2 = posa(archivio, cielo=DODICI_P_IN_CIELO, quando=QUANDO, campo=CAMPO, hash_="b")
    monkeypatch.setattr(identify.minor, "minor_seen", lambda orbite, istanti, siti, coni: [[]])
    with pytest.raises(ValueError, match="zip"):
        identify._bodies_placed(archivio, [f1, f2])


def test_twelve_p_pointed_is_its_object_named_by_the_mpc(archivio):
    _dodici_p(archivio)
    frame = posa(archivio, cielo=DODICI_P_IN_CIELO, quando=QUANDO, campo=CAMPO)
    corri(archivio)
    obj = oggetto_di(archivio, frame)
    assert obj["catalog_slug"] == "minor:12P"
    assert (obj["identity_method"], obj["identity_confidence"]) == ("ephemeris", "certain")
    assert nomi_di(archivio, obj["id"]) == {"12P/Pons-Brooks": ("catalog", 1)}


def test_without_the_orbits_nothing_changes(archivio):
    frame = posa(archivio, obj="12P", cielo=DODICI_P_IN_CIELO, quando=QUANDO, campo=CAMPO)
    corri(archivio)
    obj = oggetto_di(archivio, frame)
    assert (obj["catalog_slug"], obj["identity_method"]) == (None, "exact_name")
    assert nomi_di(archivio, obj["id"]) == {"12P": ("raw", 1)}


def test_the_named_unsolved_frame_and_the_solved_one_are_one_comet(archivio):
    _dodici_p(archivio)
    cieco = posa(archivio, obj="12P", hash_="a")
    risolto = posa(archivio, obj="12P", cielo=DODICI_P_IN_CIELO, quando=QUANDO, campo=CAMPO,
                   hash_="b")  # fmt: skip
    corri(archivio)
    assert oggetto_di(archivio, cieco)["id"] == oggetto_di(archivio, risolto)["id"]
    obj = oggetto_di(archivio, risolto)
    assert obj["catalog_slug"] == "minor:12P"
    assert nomi_di(archivio, obj["id"]) == {
        "12P/Pons-Brooks": ("catalog", 1), "12P": ("raw", 0)
    }  # fmt: skip


def test_a_correction_written_as_the_designation_lands_on_the_comet(archivio):
    """La correzione libera "12P" non fa un secondo oggetto accanto a `minor:12P`."""
    _dodici_p(archivio)
    altro = posa(archivio, obj="cometa", hash_="a")
    risolto = posa(archivio, cielo=DODICI_P_IN_CIELO, quando=QUANDO, campo=CAMPO, hash_="b")
    corri(archivio)

    object_answer.declare_found(archivio, "cometa", name="12P")  # la chiave: il suo nome
    corri(archivio)
    assert oggetto_di(archivio, altro)["id"] == oggetto_di(archivio, risolto)["id"]


def test_a_bright_asteroid_pointed_at_is_named_by_the_mpc(archivio):
    """Vesta (7,9 per Horizons quella sera, sotto il 12) puntata dove Horizons la mette."""
    _orbite(archivio, (VESTA, "(4) Vesta", "asteroid"))
    frame = posa(archivio, cielo=(84.392275863, 23.928317445), quando=QUANDO, campo=CAMPO)
    corri(archivio)
    obj = oggetto_di(archivio, frame)
    assert obj["catalog_slug"] == "minor:4"
    assert nomi_di(archivio, obj["id"]) == {"(4) Vesta": ("catalog", 1)}


def test_an_answer_naming_a_minor_body_is_taken_and_an_unknown_one_refused(archivio):
    _dodici_p(archivio)
    object_answer.refuse_unknown_slug(archivio, "minor:12P")
    with pytest.raises(UnknownTargetError):
        object_answer.refuse_unknown_slug(archivio, "minor:99P")


@pytest.mark.parametrize(
    ("chiave", "nome"), [("minor:12P", "12P/Pons-Brooks"), ("body:moon", "Luna")]
)
def test_an_answer_naming_the_app_s_own_key_does_not_become_a_name(archivio, chiave, nome):
    """ "E' 12P" sulla scheda di un frame senza cielo: la regola punta alla chiave, e il frame va al
    corpo, non a un oggetto che si chiama "minor:12P" (per la Luna c'era gia' prima del 41.4)."""
    _dodici_p(archivio)
    frame = posa(archivio, obj="cometa")
    corri(archivio)
    object_answer.declare_found(archivio, "cometa", slug=chiave)
    corri(archivio)
    obj = oggetto_di(archivio, frame)
    assert obj["catalog_slug"] == chiave
    assert chiave not in nomi_di(archivio, obj["id"])
    assert nome in nomi_di(archivio, obj["id"])


def test_a_frame_naming_another_comet_asks_when_twelve_p_is_pointed():
    d = decide.decide(raw_name="C/2023 A3", hit=None, cands=[], fov_radius_deg=1.4, body=_puntata())
    assert (d.slug, d.confidence, d.review) == ("minor:12P", "low", True)
