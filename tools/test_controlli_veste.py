"""Le classi della veste, e il foglio della consegna.

Una classe sbagliata non rompe niente -- non si applica, e la pagina resta nuda in quel punto senza
che nessuna prova cada. Per questo si guardano a macchina.
"""

import os
import shutil
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import controlli_veste

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_every_sheet_guard_is_green_on_the_real_sheet():
    # tutti() is the list the gate runs: run it on the real repo.
    assert [(what, bad) for what, bad in controlli_veste.tutti(ROOT) if bad] == []


def test_no_al_class_in_the_code_is_missing_from_the_new_sheet():
    """Every `al-*` written in the app exists in the sheets (the v58 copy dresses the phone)."""
    assert controlli_veste.classi_al_inventate(ROOT) == []


def _radice_col_foglio_nuovo(tmp_path, foglio, codice):
    """A fake root with the new sheet in `stili/consegna/` and one code file."""
    consegna = tmp_path / "frontend" / "src" / "stili" / "consegna"
    consegna.mkdir(parents=True)
    (consegna / "astrolog.css").write_text(foglio, encoding="utf-8")
    (tmp_path / "frontend" / "src" / "Pezzo.tsx").write_text(codice, encoding="utf-8")
    return str(tmp_path)


def test_an_al_class_that_does_not_exist_is_caught(tmp_path):
    """**The guard seen red** on the new sheet: an invented `al-*`, in a map or composed, is red;
    a block whose elements the sheet dresses exists; a class named only in a comment does not."""
    radice = _radice_col_foglio_nuovo(
        tmp_path,
        "/* .al-finta non vale */\n.al-carta { color: red; }\n.al-scheda__titolo { color: red; }\n",
        'export const x = <p className="al-carta al-scheda al-cartina" />\n'
        'const M = { a: "al-finta" }\n'
        "export const y = <p className={`al-carta al-carta--${tono}`} />\n",
    )
    assert controlli_veste.classi_al_inventate(radice) == [
        "al-carta--${tono}",
        "al-cartina",
        "al-finta",
    ]


def test_an_al_class_built_in_pieces_is_said_not_skipped(tmp_path):
    """**The guard seen red**: a `className={...}` with no written class cannot be read, so it is
    said; a guard silent where it cannot reach looks as if it had looked."""
    radice = _radice_col_foglio_nuovo(
        tmp_path,
        ".al-carta { color: red; }\n",
        "export const x = <p className={classeDi(stato)} />\n",
    )
    assert controlli_veste.classi_al_inventate(radice) == [
        "frontend/src/Pezzo.tsx: una classe che non so leggere (classeDi(stato))"
    ]


def test_a_missing_new_sheet_is_said_not_ignored(tmp_path):
    """Without the new sheet nothing was looked at: red, not an empty green."""
    (tmp_path / "frontend" / "src").mkdir(parents=True)
    colpe = controlli_veste.classi_al_inventate(str(tmp_path))
    assert colpe == [
        "frontend/src/stili/consegna/astrolog.css: non c'e', e allora non si e' guardato niente"
    ]


def test_no_alert_is_written_by_hand():
    """Ogni avviso dell'app passa da `Avviso`, che porta il segno non cromatico.

    Non e' solo un doppione: un `<p role="alert">` scritto a mano dice il suo esito **col colore
    soltanto**, e chi non distingue verde e rosso non lo legge (WCAG 2.2, 1.4.1). La regola stava
    scritta in prosa da quando `Avviso` e' nato, e si e' rotta dodici volte in nove file."""
    assert controlli_veste.avvisi_a_mano(ROOT) == []


@pytest.mark.parametrize(
    "come",
    [
        '<p role="alert">rotto</p>',
        "<p role='status'>fatto</p>",
        '<div role={"alert"}>rotto</div>',
        '<p role = "alert">rotto</p>',
        '<p role={rotto ? "alert" : "status"}>rotto</p>',
    ],
    ids=["alert", "status", "fra graffe", "con gli spazi", "ternario"],
)
def test_an_alert_written_by_hand_is_caught(tmp_path, come):
    """**La guardia vista rossa.** I due ruoli che `Avviso` sa fare sono i due che si cercano: chi
    ne scrive uno a mano si sta scrivendo un avviso, comunque lo chiami -- e le forme che contano
    sono quelle in cui una copia nasce davvero, cioe' quelle del mattone stesso."""
    fatto = tmp_path / "frontend" / "src"
    fatto.mkdir(parents=True)
    (fatto / "Pagina.tsx").write_text(f"export const x = {come}\n", encoding="utf-8")
    colpe = controlli_veste.avvisi_a_mano(str(tmp_path))
    assert colpe == ["frontend/src/Pagina.tsx: un avviso a mano (usa Avviso)"], colpe


def test_a_role_it_cannot_read_is_said_not_skipped(tmp_path):
    """**La forma del mattone.** `Avviso` scrive `role={ruolo}`: chi lo ricopia parte da li', e una
    guardia che vedesse solo le stringhe direbbe verde proprio sulla copia che conta. Dove non si
    legge nessun ruolo, si **dice** -- come fa `classi_inventate` con le classi."""
    fatto = tmp_path / "frontend" / "src"
    fatto.mkdir(parents=True)
    copia = "export const x = <p role={ruolo}>ciao</p>\n"
    (fatto / "Copia.tsx").write_text(copia, encoding="utf-8")
    colpe = controlli_veste.avvisi_a_mano(str(tmp_path))
    assert colpe == ["frontend/src/Copia.tsx: un ruolo che non so leggere (role={ruolo})"], colpe


def test_the_alert_brick_is_the_one_place_it_may_be_written(tmp_path):
    """`componenti/Avviso.tsx` scrive il ruolo: e' il suo mestiere. L'esenzione va per
    **percorso**, come per le classi, o un file che si chiama come lui si esenterebbe da solo."""
    fatto = tmp_path / "frontend" / "src"
    for cartella in ("pagine", "componenti"):
        (fatto / cartella).mkdir(parents=True)
    for percorso in ("componenti/Avviso.tsx", "pagine/Avviso.tsx"):
        (fatto / percorso).write_text('export const x = <p role="alert" />\n', encoding="utf-8")
    colpe = controlli_veste.avvisi_a_mano(str(tmp_path))
    assert colpe == ["frontend/src/pagine/Avviso.tsx: un avviso a mano (usa Avviso)"], colpe


def test_other_roles_are_not_alerts(tmp_path):
    """Un `role` qualunque non e' un avviso: la barra ha `group`, una sezione ha `region`. Una
    guardia che gridasse su quelli verrebbe spenta, e con lei la parte che serve."""
    fatto = tmp_path / "frontend" / "src"
    fatto.mkdir(parents=True)
    (fatto / "Pagina.tsx").write_text(
        'export const x = <nav role="group"><section role="region" /></nav>\n', encoding="utf-8"
    )
    assert controlli_veste.avvisi_a_mano(str(tmp_path)) == []


def test_a_prop_ending_in_role_is_not_a_role(tmp_path):
    """`parole={{...}}` finisce in `role=` ma non e' un ruolo: il nome intero, non la sua coda."""
    fatto = tmp_path / "frontend" / "src"
    fatto.mkdir(parents=True)
    (fatto / "Pagina.tsx").write_text(
        'export const x = <Riga parole={{ a: t("x") }} data-role={y} />\n', encoding="utf-8"
    )
    assert controlli_veste.avvisi_a_mano(str(tmp_path)) == []


def test_the_sheets_are_the_ones_delivered():
    """L'impronta: il foglio e' quello della consegna, non una sua modifica."""
    assert controlli_veste.fogli_cambiati(ROOT) == []


def test_the_new_sheet_is_watched_too():
    """The new sheet and its fonts sheet carry a fingerprint: byte for byte like the old one."""
    assert {"consegna/astrolog.css", "consegna/caratteri.css"} <= set(controlli_veste.IMPRONTE)


def test_a_sheet_touched_by_hand_is_caught(tmp_path):
    """**La guardia vista rossa**, l'altra meta': una riga aggiunta al foglio si vede."""
    finto = tmp_path / "frontend" / "src" / "stili"
    finto.mkdir(parents=True)
    for nome in controlli_veste.IMPRONTE:
        # copia **binaria**: rileggere e riscrivere il testo su Windows cambia i fine riga, e
        # l'impronta cambierebbe per quello invece che per la modifica che si vuole provare
        (finto / nome).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(os.path.join(ROOT, "frontend", "src", "stili", nome), finto / nome)
    with open(finto / controlli_veste.CONSEGNA, "ab") as h:
        h.write(b"\n.al-bottone { background: red; }\n")
    assert controlli_veste.fogli_cambiati(str(tmp_path)) == [
        "frontend/src/stili/consegna/astrolog.css"
    ]


def test_rewritten_line_endings_say_so(tmp_path):
    """Un foglio identico ma con i fine riga di Windows: e' un rosso -- l'impronta e' sui byte --
    e deve **dire perche'**, o chi lo vede cerca una modifica che non c'e'."""
    finto = tmp_path / "frontend" / "src" / "stili"
    finto.mkdir(parents=True)
    for nome in controlli_veste.IMPRONTE:
        origine = os.path.join(ROOT, "frontend", "src", "stili", nome)
        (finto / nome).parent.mkdir(parents=True, exist_ok=True)
        with open(origine, "rb") as h:
            (finto / nome).write_bytes(h.read().replace(b"\n", b"\r\n"))
    colpe = controlli_veste.fogli_cambiati(str(tmp_path))
    # quanti sono lo dice l'elenco delle impronte, non un numero scritto qui, o un conto a mano
    # si romperebbe il giorno che la consegna cambia il numero dei fogli invece che per un
    # difetto. E **almeno uno**: con l'elenco vuoto il conteggio tornerebbe vero a vuoto.
    assert colpe, "nessun foglio guardato: l'elenco delle impronte e' vuoto"
    assert len(colpe) == len(controlli_veste.IMPRONTE), colpe
    assert all("fine riga" in c for c in colpe), colpe


@pytest.mark.parametrize("mancante", list(controlli_veste.IMPRONTE))
def test_a_missing_sheet_is_said_not_ignored(tmp_path, mancante):
    """Un foglio che non c'e' e' un rosso, non un elenco vuoto: un controllo che tace quando la
    cosa da controllare sparisce e' verde per il motivo sbagliato."""
    finto = tmp_path / "frontend" / "src" / "stili"
    finto.mkdir(parents=True)
    for nome in controlli_veste.IMPRONTE:
        if nome == mancante:
            continue
        (finto / nome).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(os.path.join(ROOT, "frontend", "src", "stili", nome), finto / nome)
    assert controlli_veste.fogli_cambiati(str(tmp_path)) == [f"frontend/src/stili/{mancante}"]
