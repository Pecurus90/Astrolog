"""What a Ricerca plan tells the plugin (notte-col-plugin.md par. 4-6): the kinds asked, and the
ready Italian sentences N.I.N.A. shows."""

from collections.abc import Sequence
from dataclasses import replace

from .night_plan import Night, Saved
from .night_view import Planned
from .research_exposure import START_S
from .research_minima import KIND, Gap

# Every kind the plugin may ask (par. 4), with the word the user reads.
KINDS = {
    "transito": "transiti",
    KIND: "minimi",
    "variabile": "variabili",
    "campagna": "campagne AAVSO",
    "supernova": "supernove",
    "neo": "NEO",
    "cometa": "comete",
}
# Why nothing was looked for.
_GAPS = {
    Gap.NO_LIST: "Manca l'elenco delle binarie a eclisse: scaricalo in AstroLog, Ricerca.",
    Gap.NO_FILTER: "Niente minimi: serve un filtro V, L, G o R nella ruota del setup.",
    Gap.WAITING: "Niente minimi: serve un filtro V, L, G o R, e nella ruota c'e' un posto da"
    " confermare in Attrezzatura.",
}


def asked(
    n: Night, saved: Saved, types: Sequence[str] | None, notes: list[str]
) -> tuple[Night, Saved]:
    """The night and its plan with the kinds asked alone; unknown ones, doubles, those not composed
    yet and an empty ask are said in `notes`, never refused."""
    if types is None:
        return n, saved
    if not types:
        notes.append("Nessun tipo di Ricerca scelto: il piano non ha blocchi.")
    known = [t for i, t in enumerate(types) if t in KINDS and t not in types[:i]]
    wrong = [t for i, t in enumerate(types) if t not in KINDS or t in types[:i]]
    notes += [f"Tipo di Ricerca sconosciuto: {t}." for t in dict.fromkeys(wrong)]
    later = [KINDS[t] for t in known if t != KIND]
    if later:
        notes.append(f"Non ancora pronti in AstroLog: {', '.join(later)}.")
    if KIND not in known:
        n = replace(n, gap=Gap.NOT_ASKED)
    return n, replace(saved, blocks=tuple(b for b in saved.blocks if b.kind in known))


def warnings(n: Night, blocks: Sequence[Planned], dropped: Sequence) -> list[str]:
    """Why there is no event, those dropped since the plan was saved, exposures not computed."""
    out = []
    if n.gap == Gap.NOT_ASKED:
        return out
    if n.gap is not None:
        out.append(_GAPS[n.gap])
    elif not n.candidates:
        out.append("Niente minimi: stanotte nessuno si riprende per intero.")
    elif not n.offered and not blocks:
        out.append("Niente minimi: quelli di stanotte sono gia' fatti.")
    if dropped:
        out.append(f"Blocchi tolti: {len(dropped)}, il minimo non si riprende per intero.")
    if any(
        p.cand.event is not None and not p.cand.event.computed and p.block.exposure_s is None
        for p in blocks
    ):
        out.append(
            f"Posa di partenza di {START_S} s al massimo, non calcolata: AstroLog non ha ancora"
            " misurato abbastanza frame di questo setup con quel filtro. Prova la stella."
        )
    return out
