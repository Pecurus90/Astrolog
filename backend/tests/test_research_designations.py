"""Le sigle impaccate del Minor Planet Center: gli esempi sono quelli della sua pagina."""

import pytest

from astrolog.research import designations


@pytest.mark.parametrize(
    "impaccata, letta",
    [
        ("00001", "(1)"), ("03202", "(3202)"), ("50000", "(50000)"), ("A0345", "(100345)"),
        ("a0017", "(360017)"), ("K3289", "(203289)"), ("~0000", "(620000)"), ("~000z", "(620061)"),
        ("~AZaz", "(3140113)"), ("~zzzz", "(15396335)"), ("0002P", "2P"), ("0116P", "116P"),
        ("0003D", "3D"), ("0003I", "3I"), ("J013S", None), ("", None), ("0002X", None),
        ("A034", None), ("~00-0", None),
    ],
)  # fmt: skip
def test_a_permanent_number(impaccata, letta):
    assert designations.permanent(impaccata) == letta


@pytest.mark.parametrize(
    "impaccata, letta",
    [
        ("J95X00A", "1995 XA"), ("J95X01L", "1995 XL1"), ("J95F13B", "1995 FB13"),
        ("J98SA8Q", "1998 SQ108"), ("J98SC7V", "1998 SV127"), ("J98SG2S", "1998 SS162"),
        ("K99AJ3Z", "2099 AZ193"), ("K08Aa0A", "2008 AA360"), ("K07Tf8A", "2007 TA418"),
        ("I98D00A", "1898 DA"), ("PLS2040", "2040 P-L"), ("T1S3138", "3138 T-1"),
        ("T2S1010", "1010 T-2"), ("T3S4101", "4101 T-3"), ("J95A010", "1995 A1"),
        ("J94P01b", "1994 P1-B"), ("J94P010", "1994 P1"), ("K48X130", "2048 X13"),
        ("K33L89c", "2033 L89-C"), ("K88AA30", "2088 A103"), ("MIO0001", None), ("", None),
        ("J95I00A", None), ("J95X00I", None), ("L95X00A", None),
    ],
)  # fmt: skip
def test_a_provisional_designation(impaccata, letta):
    assert designations.provisional(impaccata) == letta


def test_a_comet_says_its_orbit():
    assert designations.provisional("J94P01b", "P") == "P/1994 P1-B"
    assert designations.provisional("K24S010", "C") == "C/2024 S1"
    assert designations.provisional("K05S04D", "P") == "P/2005 SD4"  # nata come asteroide
