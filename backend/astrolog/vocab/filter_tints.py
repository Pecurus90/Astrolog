"""The colours of a filter by its passband, for the N.I.N.A. plugin's wheel (notte-col-plugin.md
par. 5): the app's own, `--filtro-N` in its sheet; a test holds them equal."""

from .filters import Passband

# A passband's colour, `#rrggbb`, on a dark ground and on a light one.
_PLAIN: dict[str, tuple[str, str]] = {
    Passband.L: ("#dfe4ee", "#7a8291"),
    Passband.R: ("#ff7a45", "#c85a00"),
    Passband.G: ("#4fc05a", "#3a8a12"),
    Passband.B: ("#4a78f0", "#2453c8"),
    Passband.HA: ("#ff3b5c", "#c8102e"),
    Passband.HB: ("#7cc8ff", "#0a78b8"),
    Passband.OIII: ("#2fd8c4", "#00857f"),
    Passband.SII: ("#d24aa0", "#a3207a"),
    Passband.OSC_UVIR: ("#a98cff", "#7a4fd8"),
}
# The passbands drawn as stripes of others, in this order.
_STRIPES: dict[str, tuple[Passband, ...]] = {
    Passband.DUO_HAOIII: (Passband.HA, Passband.OIII),
    Passband.DUO_SIIOIII: (Passband.SII, Passband.OIII),
    Passband.TRI_NB: (Passband.HA, Passband.HB, Passband.OIII),
    Passband.MULTI_NB: (Passband.HA, Passband.HB, Passband.OIII, Passband.SII),
    Passband.OSC: (Passband.R, Passband.G, Passband.B),
}


def tints(passband: str) -> list[tuple[str, str]]:
    """Its colours, dark ground and light: one is plain, more are stripes in order, none is grey
    (no filter, or a passband not known)."""
    return [_PLAIN[b] for b in _STRIPES.get(passband, (passband,)) if b in _PLAIN]
