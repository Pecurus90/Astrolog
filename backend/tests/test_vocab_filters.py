"""Il dominio chiuso della banda di un filtro e la sola strada dalle bande dichiarate a lei. Le
grafie dei filtri non stanno piu' qui: una lista sola, `pipeline/filters.py` (ADR 0031, passo 40.6).

test-tolto: test_spellings_to_canonical -- `normalize_filter` e il vecchio vocabolario non ci
sono piu': le grafie vive sono in test_pipeline_filters.py e test_one_filter_vocabulary.py.
test-tolto: test_removed_spellings_are_no_longer_guessed -- stessa ragione.
test-tolto: test_every_form_of_the_pipeline_has_the_same_band_here -- confrontava le due liste:
ora ce n'e' una (frame_filter.STANDARD_ROWS da' la banda di ogni forma).
test-tolto: test_none_no_filter_open_are_not_a_band -- `normalize_filter` non c'e' piu'.
test-tolto: test_fallback_keeps_inner_case -- stessa ragione.
test-tolto: test_brand_and_width_are_stripped -- abbinamento esatto (ADR 0031): niente si spoglia.
test-tolto: test_brands_come_from_the_catalog_plus_the_wheel_brands -- il catalogo non c'e' piu'.
test-tolto: test_junk_is_none_but_bayer_makes_it_osc -- `normalize_filter` non c'e' piu'.
test-tolto: test_bayer_squashes_broadband_but_keeps_clip_filters_and_models -- stessa ragione.
test-tolto: test_edge_cases_and_errors -- stessa ragione.
test-tolto: test_models_and_map_do_not_contradict_each_other -- catalogo e FILTER_MAP tolti.
test-tolto: test_the_enum_and_the_file_the_frontend_reads_list_the_same_bands -- filters.json tolto.
Da test_api_vocab.py, tolto intero: la rotta /api/v1/vocab/filter-models e il catalogo non ci sono
piu' (il 404 lo prova test_one_filter_vocabulary.py::test_the_model_catalogue_is_gone).
test-tolto: test_the_filter_models_come_out_whole
test-tolto: test_a_model_says_what_the_screen_shows_and_nothing_else
test-tolto: test_the_order_is_the_one_you_search_in
test-tolto: test_it_does_not_need_the_archive
test-tolto: test_it_does_not_open_the_database
"""

import pytest

from astrolog.spine.frame_filter import STANDARD_ROWS
from astrolog.vocab.filters import BANDS, DISPLAY_ORDER, PASSBANDS, Passband, passband_from_bands


def test_every_passband_is_in_the_closed_domain_and_listed_once():
    assert not {"IR", "UV", "NB", "NII"} & PASSBANDS  # tolte con Marco
    assert "HB" in PASSBANDS
    assert set(DISPLAY_ORDER) == PASSBANDS
    assert len(DISPLAY_ORDER) == len(PASSBANDS)


def test_every_standard_row_has_a_passband_in_the_closed_domain():
    for name, passband in STANDARD_ROWS.values():
        assert passband in PASSBANDS, name


@pytest.mark.parametrize(
    "bands, expected",
    [
        (["HA"], "HA"),
        (["OIII"], "OIII"),
        (["HA", "OIII"], "DUO_HAOIII"),
        (["OIII", "HA"], "DUO_HAOIII"),  # l'ordine in cui le dichiari non conta
        (["SII", "OIII"], "DUO_SIIOIII"),
        (["HA", "SII"], "MULTI_NB"),  # una coppia senza nome suo
        (["HA", "OIII", "SII"], "TRI_NB"),
        (["HA", "OIII", "SII", "HB"], "MULTI_NB"),
        (["HA", "HA"], "HA"),  # la stessa banda due volte e' una banda
        ([], "UNKNOWN"),
        (["banda inventata"], "UNKNOWN"),  # fuori dal dominio chiuso non si conta
    ],
)
def test_passband_from_the_declared_bands(bands, expected):
    assert passband_from_bands(bands) == expected


@pytest.mark.parametrize(
    "bands, expected",
    [
        (["L", "R", "G"], "UNKNOWN"),  # tre bande larghe non hanno un'etichetta: non si inventa
        (["L", "R"], "UNKNOWN"),  # nemmeno due
        (["HA", "SII"], "MULTI_NB"),  # due strette senza un nome loro, quello si'
        (["HA", "OIII", "SII", "HB"], "MULTI_NB"),
        (["HA", "OIII", "SII"], "TRI_NB"),
        (["OSC"], "UNKNOWN"),  # "OSC" e' un'etichetta, non una banda che si dichiara
        (["NONE", "HA"], "HA"),  # "nessun filtro" non e' una banda: resta solo Ha
        (["UNKNOWN"], "UNKNOWN"),
        (["DUO_HAOIII"], "UNKNOWN"),  # nemmeno un'etichetta derivata si puo' dichiarare
    ],
)
def test_only_physical_bands_count(bands, expected):
    assert passband_from_bands(bands) == expected
    assert set(BANDS).isdisjoint({"DUO_HAOIII", "TRI_NB", "MULTI_NB", "OSC", "NONE", "UNKNOWN"})


def test_a_physical_band_is_its_own_passband():
    for band in BANDS:
        assert passband_from_bands([band]) == Passband(band)
