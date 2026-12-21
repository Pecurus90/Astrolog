"""Purity of the frontend (piano 44.3.2.7): the same rules as the delivery, on the app's code.

Sheets: every rule check; classes: `al-*` written in the code against the sheets; style= and
bare controls through ESLint; copies, dead code and texts said twice.
"""

import json
import os
import re
from itertools import combinations
from pathlib import Path

import controlli_veste
import ordine
import purezza
import purezza_css
import purezza_tavole
from doppioni_testi import I18N, I18N_ENTRY
from voce import ROOT, Entry

SRC = ROOT / "frontend" / "src"
DELIVERY_SHEET = SRC / "stili" / "consegna" / "astrolog.css"
MOVED = ROOT / "tools" / "purezza_rifatti.txt"
# Marco 20/12: the phone keeps the v58 copy and its rules until step 48, so its files stay out
# of the count until then; a finding that touches any other file counts.
TELEFONO = tuple(
    f"frontend/src/{name}"
    for name in (
        "AnnoTelefono.tsx",
        "CartaPrimaLetturaTelefono.tsx",
        "CieloFasceTelefono.tsx",
        "DashboardLunaTelefono.tsx",
        "DashboardNotteTelefono.tsx",
        "DashboardTelefono.tsx",
        "MeteoCieloTelefono.tsx",
        "MeteoEventiTelefono.tsx",
        "MeteoMisureTelefono.tsx",
        "MeteoNotteTelefono.tsx",
        "MeteoTelefono.tsx",
        "NottiTelefono.tsx",
        "PlannerInquadraTelefono.tsx",
        "PlannerInquadraTelefonoPagine.tsx",
        "PlannerInquadraTelefonoRighello.tsx",
        "PlannerInquadraTelefonoSalva.tsx",
        "ProgettiModificaTelefono.tsx",
        "ProgettiNottiTelefono.tsx",
        "ProgettiSchedaTelefono.tsx",
        "ProgettiTelefono.tsx",
        "TelaioTelefono.tsx",
        "componenti/AvanzamentoTelefono.tsx",
        "componenti/CalendarioDelProgettoTelefono.tsx",
        "componenti/CardMeteoTelefono.tsx",
        "componenti/StrisciaTelefono.tsx",
        "stili/vecchio/consegna.css",
        "stili/vecchio/telefono.css",
    )
)
# A language's table repeats the Italian keys by rule (tests/traduzioni.test.ts), and a symbol
# like "km/h" is the same in both: its texts said twice are the `testi` check's job.
TRANSLATION = re.compile(r"[a-z]{2}(-\w+)?\.ts$")
# Near texts: character trigrams, nine in ten shared, on texts long enough to have them.
NEAR_TEXT = 0.9
NEAR_TEXT_CHARACTERS = 12
# Forms of one count (`.one`, `.two`, `.many`) say the same thing on purpose.
PLURAL = re.compile(r"\.(one|two|many)$")
# Same Italian text, kept under two keys on purpose: the reason, per pair (Marco 20/12).
APART = {
    frozenset(
        {"gear.f.filter_size", "ui.word.measure"}
    ): "Size of a filter, Measure of a frame: en differ",
    frozenset(
        {"weather.refresh", "planner.save.update.short"}
    ): "Refresh a forecast, Update a plan (group 54)",
    frozenset({"planner.save.undo", "action.cancel"}): "Undo a change, Cancel a dialog (group 86)",
    frozenset({"gear.rigs", "ui.word.rig"}): "a list says Rigs, one setup says Rig (group 17)",
    frozenset(
        {"ui.word.inProgress", "scan.working"}
    ): "a project in progress, a scan running (group 38)",
    frozenset({"frame.more", "ui.word.other"}): "the menu's More, the category other: en differ",
    frozenset(
        {"nights.day.nights", "unit.nights"}
    ): "spoken one says 'una notte', the count '1 notte'",
    frozenset({"state.no", "unit.dir.nw"}): "the answer no, the compass point NO (north-west)",
    frozenset({"unit.and", "unit.dir.e"}): "the word and, the compass point E (east)",
    frozenset({"planner.crea.s", "unit.dir.s"}): "seconds' s, the compass point S (south)",
}


def sheets() -> list[Path]:
    return sorted(SRC.rglob("*.css"))


def own_sheets() -> list[Path]:
    """Our sheets: the delivery's are stylelint's references, checked by purezza consegna."""
    return [p for p in sheets() if "consegna" not in p.parts]


def own_code() -> list[Path]:
    """Code and sheets copies are looked for in: no generated or i18n table; the delivery's sheets
    are read so that a copy of them in ours is seen (`outside_delivery`)."""
    return sorted(
        p
        for p in SRC.rglob("*")
        if p.suffix in {".ts", ".tsx", ".css"}
        and p.name != "schema.d.ts"
        and not (p.parent.name == "i18n" and TRANSLATION.match(p.name))
    )


def outside_delivery(found: list[Entry]) -> list[Entry]:
    """Copies with a side of ours: one inside the delivery is Design's, purezza consegna's job."""
    return [e for e in found if not all("/stili/consegna/" in f for f in e.files)]


def rule_checks() -> list[Entry]:
    """Every rule check of purezza_css, sheet by sheet."""
    found = []
    for path in sheets():
        found += purezza_css.sheet(
            path.relative_to(ROOT).as_posix(), path.read_text(encoding="utf-8")
        )
    return found


def classes() -> list[Entry]:
    """`al-*` classes the code writes and no sheet dresses, and code the guard cannot read."""
    defined = set()
    for path in sheets():
        defined |= purezza_css.defined_classes(path.read_text(encoding="utf-8"))
    used, unreadable = controlli_veste.classi_usate(str(ROOT), "al-")
    found = [
        Entry("classi", ("frontend/src",), f"{c}: usata, il foglio non la veste")
        for c in sorted(used - defined)
    ]
    return found + [Entry("classi", (line.split(":")[0],), line) for line in unreadable]


def control_classes(sheet_text: str) -> set[str]:
    """What dresses a control: a standard piece or one of its items, as in the boards' check."""
    return purezza_tavole.standard_bases(sheet_text) | purezza_tavole.piece_items(sheet_text)


def controls() -> list[Entry]:
    """Controls outside the components without a standard piece's class (eslint.purezza)."""
    bases = "|".join(sorted(control_classes(DELIVERY_SHEET.read_text(encoding="utf-8"))))
    command = ordine.node(
        "eslint/bin/eslint.js", "-c", "eslint.purezza.config.js", "--no-inline-config"
    )
    os.environ["PUREZZA_BASI"] = bases
    output = ordine.run(command + ["--format", "json", "src"], cwd=ordine.FRONTEND)
    found = []
    for result in json.loads(output):
        file = Path(result["filePath"]).relative_to(ROOT).as_posix()
        for message in result["messages"]:
            if not message["message"].startswith("nudi:"):
                raise RuntimeError(f"eslint: {message['message']}")
            found.append(Entry("nudi", (file,), f"riga {message['line']}"))
    return found


def _italian(root: Path = ROOT) -> list[tuple[str, str, str]]:
    found = []
    for path in sorted((root / I18N).glob("it*.ts")):
        rel = path.relative_to(root).as_posix()
        found += [
            (rel, key, " ".join(raw.split()))
            for key, raw in I18N_ENTRY.findall(path.read_text(encoding="utf-8"))
        ]
    return found


def _trigrams(text: str) -> set[str]:
    folded = text.casefold()
    return {folded[at : at + 3] for at in range(len(folded) - 2)}


def _near(text_a: str, tri_a: set[str], text_b: str, tri_b: set[str]) -> bool:
    if min(len(text_a), len(text_b)) < NEAR_TEXT_CHARACTERS or not (tri_a and tri_b):
        return False
    return len(tri_a & tri_b) / len(tri_a | tri_b) >= NEAR_TEXT


def texts(entries: list[tuple[str, str, str]]) -> list[Entry]:
    """Texts equal under two keys (any length), or near (trigrams) when long enough; a plural form
    against its count, and a pair in `APART`, are not said."""
    found = []
    shaped = [(file, key, text, _trigrams(text)) for file, key, text in entries]
    for (file_a, key_a, text_a, tri_a), (file_b, key_b, text_b, tri_b) in combinations(shaped, 2):
        same_count = PLURAL.sub("", key_a) == PLURAL.sub("", key_b)
        if same_count or frozenset({key_a, key_b}) in APART:
            continue
        if text_a.casefold() == text_b.casefold():
            found.append(Entry("testi", (file_a, file_b), f"{key_a} = {key_b}: {text_a!r}"))
        elif _near(text_a, tri_a, text_b, tri_b):
            said = f"{key_a} ~ {key_b}: {text_a!r} ~ {text_b!r}"
            found.append(Entry("testi", (file_a, file_b), said))
    return found


def moved(listed: Path = MOVED) -> set[str]:
    """Files already moved to the delivery's sheet (piano 44.3.2.5), `#` lines left out."""
    lines = listed.read_text(encoding="utf-8").splitlines()
    return {line.strip() for line in lines if line.strip() and not line.startswith("#")}


def moved_classes(files: set[str], root: Path = ROOT, sheet: Path = DELIVERY_SHEET) -> list[Entry]:
    """`al-*` classes a moved file writes that the delivery's sheet does not dress."""
    defined = purezza_css.defined_classes(sheet.read_text(encoding="utf-8"))
    found = []
    for rel in sorted(f for f in files if f.endswith((".ts", ".tsx"))):
        text = (root / rel).read_text(encoding="utf-8")
        used, unreadable = controlli_veste.classi_del_file(text, rel, "al-")
        found += [
            Entry("classi", (rel,), f"{c}: usata, il foglio della consegna non la veste")
            for c in sorted(used - defined)
        ]
        found += [Entry("classi", (rel,), line) for line in unreadable]
    return found


def on_moved(
    found: list[Entry], files: set[str], root: Path = ROOT, sheet: Path = DELIVERY_SHEET
) -> list[Entry]:
    """Zero tolerance while pages move: every finding that touches a moved file."""
    return [e for e in found if set(e.files) & files] + moved_classes(files, root, sheet)


def outside_phone(found: list[Entry]) -> list[Entry]:
    """Findings off the phone; a copy (sides `file:line`) with a phone side goes at step 48,
    when the phone's v76 markup is redone from its boards (Marco 20/12)."""
    phone = [[re.sub(r":\d+$", "", f) in TELEFONO for f in e.files] for e in found]
    return [
        e
        for e, on in zip(found, phone, strict=True)
        if not (any(on) if e.tool == "copie" else all(on))
    ]


def frontend() -> list[Entry]:
    """Every check on the frontend, outside the phone's files."""
    return outside_phone(outside_delivery(_frontend()))


def _frontend() -> list[Entry]:
    """Every check on every frontend file."""
    found = rule_checks() + purezza.stylelint(own_sheets(), ordine.FRONTEND, [DELIVERY_SHEET])
    found += classes() + controls()
    found += [Entry("stile-in-linea", e.files, e.text) for e in ordine.style()]
    found += purezza.copies(own_code(), ROOT)
    found += [Entry("knip", e.files, e.text) for e in ordine.knip()]
    return found + texts(_italian())
