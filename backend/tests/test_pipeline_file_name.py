"""File name as hint (ADR 0026, step 41.1): whole ASIAIR form only. Names from other users:
pixls.us t/36633 (M101, dedicated camera), AstroBin forum 62638 (M42 DSLR, `Stacked`)."""

import pytest

from astrolog.frame_type import FrameType
from astrolog.pipeline.card import frame_type, read_card
from astrolog.pipeline.file_name import kind, target
from astrolog.pipeline.software import Software
from astrolog.pipeline.values import Value

M101 = "Light_M101_600.0s_Bin1_2600MC_gain100_20230404-224402_-10.0C_0008.fit"
M42 = "Light_M42_240.0s_Bin1_ISO1600_20230212-195555_0001.FIT"
STACK = "Stacked21_M 27_30.0s_Bin1_183MC_20250813-232938.fit"
NINA_NAME = "M 97_B_2025-04-28_22-48-14_180.00s_-9.90C_G100_B1x1_0001.fits"


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        (M101, "M101"),
        (M42, "M42"),
        ("Light_M 27_30.0s_Bin1_183MC_20250813-232938_0001.fit", "M 27"),  # spazio dentro
        ("Light_Sh2_101_Tulip_300.0s_Bin1_533MC_0001.fit", "Sh2_101_Tulip"),  # `_` dentro
        ("Light_12P_30.0s_Bin1_ISO800_20240311-191123_0001.fit", "12P"),
        # firmware del 2020, il binning e' `1x1` (free-astro.org/download/colmic, #185)
        ("Light_M20_180s_1x1_gain100_20200818-222530_-9.8C_0001.fit", "M20"),
        # pannello di un mosaico: resta, lo toglie chi ha il catalogo (#185)
        ("Light_M16_1-1_300.0s_Bin1_183MC_gain0_20240701-034951_-10.0C_0001.fit", "M16_1-1"),
    ],
)
def test_the_asiair_light_names_its_target(name, expected):
    assert target(name) == expected


@pytest.mark.parametrize(
    "name",
    [
        STACK,  # una pila non e' un frame
        NINA_NAME,  # N.I.N.A. sceglie il suo schema: niente regola su di lui
        "Dark_300.0s_Bin1_2600MC_gain100_-10.0C_0001.fit",  # una calibrazione non ha oggetto
        "Light_M101.fit",  # senza esposizione e binning non e' la forma ASIAIR
        "Light__600.0s_Bin1_2600MC_0001.fit",  # nome vuoto
        "Light_ _600.0s_Bin1_2600MC_0001.fit",  # nome di soli spazi
        "IMG_0001.CR2",
    ],
)
def test_anything_else_names_no_target(name):
    assert target(name) is None


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        (M101, FrameType.LIGHT),
        (M42, FrameType.LIGHT),
        ("Dark_300.0s_Bin1_2600MC_gain100_-10.0C_0001.fit", FrameType.DARK),
        ("Flat_1.0ms_Bin1_2600MC_gain100_0001.fit", FrameType.FLAT),
        ("Bias_1.0ms_Bin1_2600MC_gain100_0001.fit", FrameType.BIAS),
        ("light_M101_600.0s_bin1_2600MC_0001.fit", FrameType.LIGHT),  # senza maiuscole
        ("Dark_180s_1x1_gain100_20200710-015333_-9.8C_0001.fit", FrameType.DARK),
        ("Bias_250.0us_Bin1_ISO800_20220916-150458_36.0C_0001.fit", FrameType.BIAS),
    ],
)
def test_the_asiair_prefix_gives_the_type(name, expected):
    assert kind(name) == expected
    assert frame_type(Software.ASIAIR, {}, file_name=name) is expected


@pytest.mark.parametrize(
    "name",
    [
        STACK,
        NINA_NAME,
        "Dark_Nebula_LDN1234.fit",  # un oggetto che si chiama Dark, non una calibrazione
        "Flat.fit",
        "Lights_M101_600.0s_Bin1_0001.fit",
        "Dark_180s_1x_0001.fit",  # mezzo binning non e' un binning
        "Dark_180ks_Bin1_0001.fit",  # un'unita' che ASIAIR non scrive
    ],
)
def test_only_the_whole_asiair_form_gives_a_type(name):
    assert kind(name) is None


def test_the_name_types_a_file_whose_header_does_not():
    assert frame_type(Software.ASIAIR, {}, file_name=M101) is FrameType.LIGHT
    assert frame_type(Software.NINA, {"IMAGETYP": "science"}, file_name=M101) is FrameType.LIGHT


def test_the_header_beats_the_name():
    dark = "Dark_300.0s_Bin1_2600MC_gain100_-10.0C_0001.fit"
    assert frame_type(Software.ASIAIR, {"IMAGETYP": "Light"}, file_name=dark) is FrameType.LIGHT


def test_a_header_that_disagrees_with_itself_still_asks():
    # IMAGETYP e OBJECT in disaccordo: la domanda resta, il nome non fa da arbitro
    values: dict[str, Value] = {"IMAGETYP": "Light", "OBJECT": "Dark"}
    assert frame_type(Software.ASIAIR, values, file_name=M101) is FrameType.UNKNOWN


def test_the_card_carries_the_target_of_its_name_apart_from_object():
    card = read_card(Software.ASIAIR, {"IMAGETYP": "Light"}, file_name=M101)
    assert (card.object_name, card.file_object) == (None, "M101")
    assert read_card(Software.NINA, {"OBJECT": "M 97"}, file_name=NINA_NAME).file_object is None
