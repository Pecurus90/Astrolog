"""A PARSER, not an existence test: it says a name looks like `NGC 224`, not that the entry
exists. Whoever queries the database checks that."""

import re

_FLAGS = re.IGNORECASE | re.ASCII  # regex flags of every designation pattern

# Star cluster lists, each written one way or with its short form.
_CLUSTERS: list[tuple[str, tuple[str, ...]]] = [
    ("Cr", ("Collinder", "Cr")),
    ("Tr", ("Trumpler", "Tr")),
    ("Ru", ("Ruprecht", "Ru")),
    ("Pal", ("Palomar", "Pal")),
    *((name, (name,)) for name in (
        "Alessi", "Antalova", "Basel", "Berkeley", "Biurakan", "Bochum", "Czernik", "Danks",
        "Dolidze", "Feinstein", "Haffner", "Harvard", "Hogg", "King", "Kronberger", "Lynga",
        "Markarian", "Mayer", "Moffat", "Pismis", "Platais", "Roslund", "Sher", "Skiff",
        "Stephenson", "Stock", "Terzan", "Teutsch", "Tombaugh", "Turner", "Waterloo", "Westerlund",
    )),
]  # fmt: skip
# Radio lists whose number is what a photographer writes for a supernova remnant.
REMNANT_CODES = ("CTA", "CTB", "HB", "W")
# The amateurs' own lists, by discoverers' initials (Le Du et al. 2022); `Objet` is a second list.
# `St` alone is Stock for some: like Lynds it stays unread, and theirs is `PN St`, as in SIMBAD.
_DISCOVERERS = (
    "Bea", "Bic", "Bl", "CA", "CaVa", "Ch", "DeGaPe", "DeGaPeKn", "DoS", "Dr", "DrBl", "DrSti",
    "EMol", "Fe", "FoGl", "Ga", "Hu", "Jo", "Kan", "KanFe", "KanPre", "KnFe", "LDu", "LDu-IR",
    "LDuPa", "Mo", "MoMi", "Mul", "Mul-IR", "MulLDu", "MulPa", "MulPre", "MulPreLDu", "Mur", "Or",
    "Ou", "Pa", "PaGo", "PaMo", "PaMor", "PaRasMoMi", "PaStDr", "Pre", "PreDr", "PreFe", "PreMo",
    "PrePa", "PreRa", "PreRo", "Ra", "RaBel", "RaEMol", "RaMul", "RaMulMo", "RaPas", "RaStDr",
    "Rai", "Ras", "Ro", "SDSO", "PN St", "StDr", "StDrBl", "StRas", "StRo", "Su", "SuFe", "Tan",
    "TanMul", "Za", "Zol",
    *(f"{name} Objet" for name in (
        "DeGaPe", "DoS", "Dr", "Fe", "Gar", "Hu", "LDu", "Ma", "Mo", "Mul", "Mur", "Or", "Pa",
        "Pre", "PreMo", "Ra", "Ras", "Ro", "St", "StDr", "Su", "Za",
    )),
)  # fmt: skip

# The planetary nebulae's lists (V/84, `Name`), with the discoverers in full where people write
# them. Their numbers may be in two parts: `He 2-10`.
_PLANETARY: list[tuple[str, tuple[str, ...]]] = [
    ("DeHt", ("Dengel-Hartl", "DeHt")),
    ("HFG", ("Heckathorn-Fesen-Gull", "HFG")),
    ("He", ("Henize", "Hen", "He")),
    ("Hu", ("Humason", "Hu")),
    ("Jn", ("Jones", "Jn")),
    ("JnEr", ("Jones-Emberson", "JnEr")),
    ("Lo", ("Longmore", "Lo")),
    ("LoTr", ("Longmore-Tritton", "LoTr")),
    ("Me", ("Merrill", "Me")),
    ("Mz", ("Menzel", "Mz")),
    ("PuWe", ("Purgathofer-Weinberger", "PuWe")),
    ("Vy", ("Vyssotsky", "Vy")),
    *((name, (name,)) for name in (
        "Al", "Ap", "BV", "Ba", "Bl", "BlDz", "BoBn", "CRBB", "CTIO", "CTSS", "Cn", "DS", "Dd",
        "DdDm", "DuRe", "EGB", "Fg", "GJJC", "HBDS", "HDW", "HaTr", "HaWe", "Hf", "IsWe", "KFL",
        "KjPn", "KoRe", "LSA", "MA", "MGP", "MaC", "MeWe", "My", "MyCn", "Na", "Ns", "PB", "PBOZ",
        "PC", "PHL", "PM", "PRMG", "PRTM", "Pe", "Ps", "Pu", "Sa", "SaSt", "SaWe", "Sd", "ShWi",
        "Sn", "Sp", "StWr", "Ste", "SuWt", "SwSt", "TDC", "Tc", "Te", "TeJu", "Th", "TrBr", "Trz",
        "VBRC", "VBe", "Vd", "Ve", "Vo", "We", "WeDe", "WeSb", "WhMe", "Wray", "YM",
    )),
]  # fmt: skip
# Lists whose short form is also another one's (`Abell 31`, `M 1-92`, `HB 5`): written with PN.
_SHARED: list[tuple[str, tuple[str, ...]]] = [
    ("PN Abell", ("PN Abell", "PN A66", "PN A")),
    ("PN H", ("PN H", "Haro")),
    ("PN Hb", ("PN Hubble", "PN Hb")),
    ("PN J", ("PN J", "Jonckheere")),
    ("PN K", ("PN K", "Kohoutek")),
    ("PN M", ("PN M", "Minkowski")),
]

# Code -> spellings, tried in order (it matters where one prefixes another). Written out: `Sh2`
# carries a digit, and `Lynds` is left out because it could be LBN or LDN.
_CATALOGS: list[tuple[str, tuple[str, ...]]] = [
    ("M", ("Messier", "M")),
    ("NGC", ("NGC",)),
    ("IC", ("IC",)),
    ("Sh2", ("Sharpless", "Sh2")),
    ("LBN", ("LBN",)),
    ("LDN", ("LDN",)),
    ("vdB", ("van den Bergh", "vdB")),
    ("Arp", ("Arp",)),
    ("HCG", ("Hickson", "HCG")),
    ("RCW", ("RCW",)),
    ("Caldwell", ("Caldwell",)),
    ("Mel", ("Melotte", "Mel")),
    ("Cl", ("Cl",)),
    ("Barnard", ("Barnard",)),
    ("Abell", ("Abell",)),
    ("WR", ("Wolf-Rayet", "WR")),
    ("Ced", ("Cederblad", "Ced")),
    ("DWB", ("DWB",)),
    ("Gum", ("Gum",)),
    ("Simeis", ("Simeis", "Simeiz")),
    ("Mandel-Wilson", ("Mandel-Wilson",)),
    ("C", ("C",)),
    ("B", ("B",)),
    *_CLUSTERS,
    *((name, (name,)) for name in (*REMNANT_CODES, *_DISCOVERERS)),
]

# Leading zeros do not count (`NGC 0224`); up to two trailing letters do (`NGC 7331A` is another).
# The number starts at a non-zero digit: `0*(\d+)` splits zeros many ways, quadratic backtracking.
_DIGITS = r"0*([1-9]\d*|0)([A-Za-z]{0,2})$"
_NUMBER = r"[\s-]*" + _DIGITS  # the number after a catalogue code, spaces or hyphens between


# A planetary's number, in one part or two: `1`, `2-10`, `2- 10`.
_PARTS = r"[\s-]*0*([1-9]\d*)(?:\s*-\s*0*([1-9]\d*))?([A-Za-z]?)$"


def _pattern(forms: tuple[str, ...], number: str = _NUMBER) -> re.Pattern[str]:
    """Inside an extended form space and hyphen are the same and may be missing: `Wolf-Rayet`,
    `Wolf Rayet` and `WolfRayet` are one catalogue."""
    alternative = "|".join(r"[\s-]*".join(re.split(r"[\s-]+", f)) for f in forms)
    return re.compile(f"^(?:{alternative}){number}", _FLAGS)


_PATTERNS = [(code, _pattern(forms)) for code, forms in _CATALOGS]  # code, compiled name pattern
# SIMBAD writes `PN` before any of them.
_PLANETARY_PATTERNS = [
    *((code, _pattern(forms, _PARTS)) for code, forms in _SHARED),
    *(
        (code, _pattern((*forms, *(f"PN {f}" for f in forms)), _PARTS))
        for code, forms in _PLANETARY
    ),
]

# Perek-Kohoutek has no number but a galactic coordinate (`PK 205+14.1`).
_PK = re.compile(r"^(?:Perek[\s-]*Kohoutek|PK)[\s-]*(\d+[+-]\d+(?:\.\d+)?)$", _FLAGS)

# A remnant has its galactic place too (`SNR G74.0-8.5`, `G074.0-08.5`).
_SNR = re.compile(r"^(?:SNR[\s-]*G?|G)[\s0]{0,3}(\d{1,3}\.\d[+-])0?(\d{1,2}\.\d)$", _FLAGS)

# The Vermilion River Observatory's radio sources are numbered by place: `VRO 42.05.01`.
_VERMILION = re.compile(r"^VRO[\s-]*(\d{2}\.\d{2}\.\d{2})$", _FLAGS)

# SIMBAD writes `Sh 2-155`; detached from `Sh`, the 2 needs a separator after it (`Sh 21` is none).
_SH2_SPACED = re.compile(r"^Sh[\s-]+2[\s-]+" + _DIGITS, _FLAGS)

# The code the shipped file uses where the user knows the extended spelling.
_AS_WRITTEN = {"Caldwell": "C", "Barnard": "B"}

# Every catalogue code `parse` can return.
CODES = {_AS_WRITTEN.get(code, code) for code, _ in (*_CATALOGS, *_PLANETARY, *_SHARED)} | {
    "PK", "SNR", "VRO",
}  # fmt: skip
# The codes of the planetary nebulae's lists.
PLANETARY_CODES = frozenset(code for code, _ in (*_PLANETARY, *_SHARED))
# The codes of the star cluster lists, in the order that gives the main designation.
CLUSTER_CODES = tuple(code for code, _ in _CLUSTERS)
# The codes of the lists nobody but a specialist knows: one tier for all.
LESSER_CODES = frozenset({
    "SNR", "VRO", "DWB", "Gum", "Simeis", "Mandel-Wilson",
    *CLUSTER_CODES, *REMNANT_CODES, *_DISCOVERERS, *PLANETARY_CODES,
})  # fmt: skip

# What goes before a short form that may mean something else too: `Abell 31`, `A31`, `M 1-92`;
# `MW` alone may be the Milky Way.
_SHORT_FORMS = (
    (re.compile(r"^(?!PN\b)", _FLAGS), "PN "),
    (re.compile(r"^MW", _FLAGS), "Mandel-Wilson "),
)


def parse(raw: str | None) -> tuple[str, str] | None:
    """`(catalogue, number)`: `M31`, `M 31`, `M 031` and `Messier 31` are the same object."""
    if not raw or not str(raw).strip():
        return None
    name = " ".join(str(raw).split())
    pk = _PK.match(name)
    if pk:
        return "PK", pk.group(1)
    snr = _SNR.match(name)
    if snr:
        return "SNR", f"G{snr.group(1)}{snr.group(2)}"
    sh2 = _SH2_SPACED.match(name)
    if sh2:
        return "Sh2", sh2.group(1) + sh2.group(2).upper()
    river = _VERMILION.match(name)
    if river:
        return "VRO", river.group(1)
    for code, pattern in _PATTERNS:
        m = pattern.match(name)
        if m:
            return _AS_WRITTEN.get(code, code), m.group(1) + m.group(2).upper()
    return _planetary(name)


def _planetary(name: str) -> tuple[str, str] | None:
    """A planetary nebula's list and number, the number's two parts joined by a hyphen."""
    for code, pattern in _PLANETARY_PATTERNS:
        m = pattern.match(name)
        if m:
            return code, "-".join(p for p in m.group(1, 2) if p) + m.group(3).upper()
    return None


def key(raw: str | None) -> str | None:
    """`NGC 224` -> `NGC|224`: one key written at load and searched here, instead of normalising
    columns inside the query, so the index is really used."""
    parsed = parse(raw)
    return f"{parsed[0].upper()}|{parsed[1]}" if parsed else None


def other_keys(raw: str | None) -> list[str]:
    """The keys of what a short form may ALSO mean: `Abell 31` is a galaxy cluster and a planetary
    nebula. The name alone does not choose: whoever asks has the sky, or shows them all."""
    name = " ".join(str(raw or "").split())
    read = [key(form.sub(full, name)) for form, full in _SHORT_FORMS if form.match(name)]
    return [k for k in dict.fromkeys(read) if k and k != key(raw)]


def sort_key(name: str) -> tuple[str, int, str]:
    """Sort key of a designation: catalogue code, then its number by value, then the text."""
    code, _, rest = name.partition(" ")
    digits = "".join(c for c in rest if c.isdigit())
    return code, int(digits) if digits else 0, rest
