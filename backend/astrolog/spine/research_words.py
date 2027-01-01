"""What a Ricerca plan tells the plugin (notte-col-plugin.md par. 4-6): the kinds asked, and the
ready Italian sentences N.I.N.A. shows."""

from collections.abc import Sequence
from dataclasses import replace

from . import research_campaigns as campaigns
from . import research_moving as moving
from . import research_supernovae as supernovae
from . import research_visits as visits
from .night_plan import Night, Saved
from .night_view import Planned
from .research_events import MINIMUM, TRANSIT, Gap
from .research_exposure import START_S

# Every kind the plugin may ask (par. 4), with the word the user reads.
KINDS = {
    TRANSIT: "transiti",
    MINIMUM: "minimi",
    visits.KIND: "variabili",
    campaigns.KIND: "campagne AAVSO",
    supernovae.KIND: "supernove",
    "neo": "NEO",
    "cometa": "comete",
}
# The saved plan has none of the kinds asked, and "Rifai" with them alone would place some.
NONE_ASKED = (
    "Il piano di stanotte non ha blocchi dei tipi chiesti: in AstroLog, Ricerca, lascia accesi"
    " solo quelli e premi Rifai il piano, poi rigenera la sequenza."
)
# Why nothing was looked for.
_GAPS = {
    Gap.NO_LIST: "Manca l'elenco delle binarie a eclisse: scaricalo in AstroLog, Ricerca.",
    Gap.NO_FILTER: "Niente minimi: serve un filtro V, L, G o R nella ruota del setup.",
    Gap.WAITING: "Niente minimi: serve un filtro V, L, G o R, e nella ruota c'e' un posto da"
    " confermare in Attrezzatura.",
}
# The same for the transits.
_TRANSIT_GAPS = {
    Gap.NO_LIST: "Manca l'elenco degli esopianeti: scaricalo in AstroLog, Ricerca.",
    Gap.NO_FILTER: "Niente transiti: serve un filtro R o L nella ruota del setup.",
    Gap.WAITING: "Niente transiti: serve un filtro R o L, e nella ruota c'e' un posto da"
    " confermare in Attrezzatura.",
}
# The same for the pulsating variables.
_VISIT_GAPS = {
    Gap.NO_LIST: "Manca l'elenco delle variabili: scaricalo in AstroLog, Ricerca.",
    Gap.NO_FILTER: "Niente variabili: serve un filtro V, L, G, B, R o I nella ruota del setup.",
    Gap.WAITING: "Niente variabili: serve un filtro V, L, G, B, R o I, e nella ruota c'e' un posto"
    " da confermare in Attrezzatura.",
}
# The same for the campaigns.
_CAMPAIGN_GAPS = {
    Gap.NO_KEY: "Niente campagne AAVSO: serve la chiave del Target Tool, in AstroLog, Impostazioni,"
    " Servizi.",
    Gap.NO_LIST: "Mancano le campagne AAVSO: scaricale in AstroLog, Ricerca.",
    Gap.NO_FILTER: "Niente campagne AAVSO: serve un filtro V, G, B, R, I o U nella ruota del"
    " setup.",
    Gap.WAITING: "Niente campagne AAVSO: serve un filtro V, G, B, R, I o U, e nella ruota c'e'"
    " un posto da confermare in Attrezzatura.",
}
# The same for the supernovae.
_SUPERNOVA_GAPS = {
    Gap.NO_LIST: "Manca l'elenco delle supernove: scaricalo in AstroLog, Ricerca.",
    Gap.NO_FILTER: "Niente supernove: serve un filtro V, G, B, R o I nella ruota del setup.",
    Gap.WAITING: "Niente supernove: serve un filtro V, G, B, R o I, e nella ruota c'e' un posto"
    " da confermare in Attrezzatura.",
}
# The same for NEOs and comets.
_MOVING_GAPS = {
    moving.Gap.NO_LIST: "Mancano NEO e comete: scaricali in AstroLog, Ricerca.",
    moving.Gap.NO_FILTER: "Niente NEO ne' comete: serve un filtro V, L, G o R nella ruota del"
    " setup.",
    moving.Gap.NO_FIELD: "Niente NEO ne' comete: mancano focale o camera del setup in"
    " Attrezzatura.",
}


# The setup's numbers an exposure had to guess (`research_formula.read`).
_NUMBERS = {
    "focal_mm": "la focale",
    "aperture_mm": "l'apertura",
    "obstruction_pct": "l'ostruzione",
    "pixel_size_um": "il pixel",
    "adc_bits": "i bit del convertitore",
    "qe_pct": "l'efficienza della camera",
    "e_per_adu": "gli elettroni per ADU al guadagno {}",
    "full_well_e": "il pozzo pieno",
}

# Every family of kinds: its kinds, the night's word for why it has nobody, that word's own list.
_FAMILIES = (
    ((MINIMUM,), "gap", Gap),
    ((TRANSIT,), "transit_gap", Gap),
    ((visits.KIND,), "visit_gap", Gap),
    ((campaigns.KIND,), "campaign_gap", Gap),
    ((supernovae.KIND,), "supernova_gap", Gap),
    (moving.KINDS, "moving_gap", moving.Gap),
)


def _silent(n: Night, known: Sequence[str] | None) -> Night:
    """The night without a word on the kinds nobody asked; with no choice made, on the lists never
    downloaded but the first."""
    quiet = {}
    for kinds, field, gaps in _FAMILIES:
        never = field != "gap" and getattr(n, field) in (gaps.NO_LIST, Gap.NO_KEY)
        if never if known is None else not set(known) & set(kinds):
            quiet[field] = gaps.NOT_ASKED
    return replace(n, **quiet)


def asked(
    n: Night, saved: Saved, types: Sequence[str] | None, notes: list[str]
) -> tuple[Night, Saved]:
    """The night and its plan with the kinds asked alone; what cannot be served is said in `notes`,
    never refused. A list never downloaded is said only to who names its kinds."""
    if types is None:
        return _silent(n, None), saved
    if not types:
        notes.append("Nessun tipo di Ricerca scelto: il piano non ha blocchi.")
    wrong = [t for i, t in enumerate(types) if t not in KINDS or t in types[:i]]
    notes += [f"Tipo di Ricerca sconosciuto: {t}." for t in dict.fromkeys(wrong)]
    n = _silent(n, types)
    blocks = tuple(b for b in saved.blocks if b.kind in types)
    if not blocks and n.fill([c for c in n.automatic if c.kind in types], []):
        notes.append(NONE_ASKED)
    return n, replace(saved, blocks=blocks)


def warnings(n: Night, blocks: Sequence[Planned], dropped: Sequence) -> list[str]:
    """Why a kind has nobody, those dropped since the plan was saved, exposures not computed."""
    lost = sum(1 for b in dropped if b.kind in moving.KINDS)
    unvisited = sum(1 for b in dropped if b.kind == visits.KIND)
    over = sum(1 for b in dropped if b.kind == campaigns.KIND)
    faded = sum(1 for b in dropped if b.kind == supernovae.KIND)
    events = len(dropped) - lost - unvisited - over - faded
    out = _no_minimum(n, blocks) + _no_transit(n, blocks)
    if events:
        out.append(f"Blocchi tolti: {events}, l'evento non si riprende per intero.")
    out += _no_visit(n) + _no_campaign(n) + _no_supernova(n) + _no_moving(n)
    if unvisited and n.visit_gap is None:  # what the kind lacks says why it is empty
        out.append(f"Blocchi tolti: {unvisited}, variabili che non sono piu' da riprendere.")
    if over and n.campaign_gap is None:
        out.append(f"Blocchi tolti: {over}, campagne che non sono piu' da riprendere.")
    if faded and n.supernova_gap is None:
        out.append(f"Blocchi tolti: {faded}, supernove che non sono piu' da riprendere.")
    if lost and n.moving_gap is None:
        out.append(f"Blocchi tolti: {lost}, NEO o comete che a quell'ora non si riprendono piu'.")
    if _from_cards(blocks):
        out.append(
            f"Posa dai dati del setup, {START_S} s al massimo: AstroLog non ha ancora misurato"
            " abbastanza frame di questo setup con quel filtro."
        )
    if lacks := unwritten(n, blocks):
        out.append(
            "Posa corta per sicurezza, e le stelle luminose restano fuori. Da scrivere in"
            f" Attrezzatura: {_listed(lacks, n.gain)}."
        )
    return out


def _from_cards(blocks: Sequence[Planned]) -> bool:
    """Whether a block's exposure comes from the cards: not measured, nor the user's."""
    asked = [(p.cand.event or p.cand.free, p.block.exposure_s) for p in blocks]
    return any(x is not None and not x.computed and by_hand is None for x, by_hand in asked)


def unwritten(n: Night, blocks: Sequence[Planned]) -> tuple[str, ...]:
    """The numbers of the setup somebody has to write: some exposure had to guess them, or of
    those looked for nobody is left, maybe because of them."""
    looked = any(getattr(n, field) is None for _, field, _ in _FAMILIES)
    measured = any(x.computed for c in n.candidates if (x := c.event or c.free))
    empty = looked and not (blocks or measured)
    return n.unwritten if _from_cards(blocks) or empty else ()


def _listed(lacks: Sequence[str], gain: int | None) -> str:
    """'la focale, l'apertura e l'efficienza della camera'."""
    at_gain = "che usi" if gain is None else str(gain)
    *first, last = [_NUMBERS[k].format(at_gain) for k in lacks]
    return f"{', '.join(first)} e {last}" if first else last


def _no_minimum(n: Night, blocks: Sequence[Planned]) -> list[str]:
    """Why there is no minimum; nothing when some can be shot, or nobody asked."""
    if n.gap == Gap.NOT_ASKED:
        return []
    if n.gap is not None:
        return [_GAPS[n.gap]]
    if not any(c.kind == MINIMUM for c in n.candidates):
        return ["Niente minimi: stanotte nessuno si riprende per intero."]
    planned = any(p.block.kind == MINIMUM for p in blocks)
    if not planned and not any(c.kind == MINIMUM for c in n.offered):
        return ["Niente minimi: quelli di stanotte sono gia' fatti."]
    return []


def _no_transit(n: Night, blocks: Sequence[Planned]) -> list[str]:
    """Why there is no transit; nothing when some can be shot, or nobody asked."""
    if n.transit_gap == Gap.NOT_ASKED:
        return []
    if n.transit_gap is not None:
        return [_TRANSIT_GAPS[n.transit_gap]]
    if not any(c.kind == TRANSIT for c in n.candidates):
        return ["Niente transiti: stanotte nessuno si riprende per intero."]
    chosen = any(p.block.kind == TRANSIT for p in blocks)
    if not chosen and not any(c.kind == TRANSIT for c in n.automatic):
        return [
            "Niente transiti nel piano: scrivi il diametro del telescopio in Attrezzatura, o"
            " aggiungili a mano in AstroLog, Ricerca."
        ]
    return []


def _no_visit(n: Night) -> list[str]:
    """Why no pulsating variable is due; nothing when one is, or nobody asked."""
    if n.visit_gap == Gap.NOT_ASKED:
        return []
    if n.visit_gap is not None:
        return [_VISIT_GAPS[n.visit_gap]]
    if not any(c.visit for c in n.candidates):
        return ["Niente variabili: stanotte nessuna aspetta una visita da questo setup."]
    return []


def _no_supernova(n: Night) -> list[str]:
    """Why no supernova is due; nothing when one is, or nobody asked."""
    if n.supernova_gap == Gap.NOT_ASKED:
        return []
    if n.supernova_gap is not None:
        return [_SUPERNOVA_GAPS[n.supernova_gap]]
    if not any(c.supernova for c in n.candidates):
        return ["Niente supernove: stanotte nessuna e' alla portata di questo setup."]
    return []


def _no_campaign(n: Night) -> list[str]:
    """Why no campaign is due; nothing when one is, or nobody asked."""
    if n.campaign_gap == Gap.NOT_ASKED:
        return []
    if n.campaign_gap is not None:
        return [_CAMPAIGN_GAPS[n.campaign_gap]]
    if not any(c.campaign for c in n.candidates):
        return ["Niente campagne AAVSO: stanotte nessuna e' alla portata di questo setup."]
    return []


def _no_moving(n: Night) -> list[str]:
    """Why there is no NEO nor comet; nothing when some can be shot, or nobody asked."""
    if n.moving_gap == moving.Gap.NOT_ASKED:
        return []
    if n.moving_gap is not None:
        return [_MOVING_GAPS[n.moving_gap]]
    if not any(c.moving for c in n.candidates):
        return ["Niente NEO ne' comete: stanotte nessuno e' alla portata del setup."]
    return []
