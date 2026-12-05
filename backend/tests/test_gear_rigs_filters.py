"""I gesti dell'Attrezzatura sui **setup**, sui **filtri** e sull'**unione di due strumenti**, dalla
stessa mano di *Da confermare* (Marco, 25/9/2026).

Regole, e il test che le rompe:

* **Un setup prende un nome dall'Attrezzatura**, e il nome resta alla riga.
* **Un filtro rinominato o unito non rinasce**: la riga standard porta la sua forma (`L` diventa
  `Lum`), dopo il colore -- quindi un frame con la matrice resta OSC.
* **Un filtro si unisce solo in uno con la banda nota**, mai alla riga "nessun filtro" ne' da lei;
  una riga standard solo in una senza standard e con la stessa banda.
* **Due strumenti si uniscono anche dall'Attrezzatura**, dalla stessa mano di *Da confermare*.

test-tolto: test_a_catalog_model_that_does_not_exist_is_refused -- catalogo e `catalog_id` tolti.
test-tolto: test_a_model_and_bands_that_contradict_it_are_refused -- niente modello che porti una
banda: la banda la dicono solo le bande (passo 40.6).
"""

import pytest

import porta
from astrolog.spine import gear
from astrolog.vocab.filters import Passband
from conftest import by_name, db, insert_frame, write_light


def _gear(client):
    return client.get("/api/v1/gear").json()


def _filtro(client, nome):
    return by_name(_gear(client)["filters"], nome)


def _scansiona_un_altro(client, tmp_path, filtro, **header):
    """Un frame nuovo con quel filtro scritto nell'header, letto e normalizzato. Prima si aspetta
    il lavoro che il gesto ha fatto ripartire: due normalizzazioni insieme si chiudono il
    database a vicenda, o questa legge il frame prima che l'altra abbia finito."""
    client.app.state.board.join(10.0)
    write_light(tmp_path / "lib" / "nina" / "dopo.fits", filt=filtro, INSTRUME="ATR2600M", **header)
    with db(client) as conn:
        porta.fill(conn, 1, porta.Upto.NORMALIZED)
        riga = conn.execute(
            "SELECT fi.name FROM frames f JOIN pipeline_files p ON p.frame_id = f.id"
            " LEFT JOIN filters fi ON fi.id = f.filter_id WHERE p.rel_path LIKE '%dopo.fits'"
        ).fetchone()
    return riga["name"]


def test_a_rig_gets_its_name_from_the_gear_page(client):
    rig = _gear(client)["rigs"][0]
    r = client.patch(f"/api/v1/gear/rigs/{rig['id']}", json={"name": "Il principale"})
    assert r.status_code == 200, r.text
    # un nome non cambia il senso di nessun frame: niente da rifare, e il lavoro non parte
    assert (r.json()["requeued"], r.json()["run_started"]) == (0, False)
    assert next(g for g in _gear(client)["rigs"] if g["id"] == rig["id"])["name"] == "Il principale"


def test_a_renamed_recognised_filter_does_not_come_back(client, tmp_path):
    lum = _filtro(client, "Lum")
    r = client.patch(f"/api/v1/gear/filters/{lum['id']}", json={"name": "Astronomik L"})
    assert r.status_code == 200, r.text
    assert _scansiona_un_altro(client, tmp_path, "L") == "Astronomik L"
    assert "Lum" not in [f["name"] for f in _gear(client)["filters"]], "il filtro e' rinato"


def test_a_colour_frame_stays_osc_after_a_rename(client, tmp_path):
    """La regola imparata vale sul nome che il vocabolario da', dopo il colore: un frame con la
    matrice che scrive `L` e' OSC, e rinominare `Lum` non la porta sul filtro mono."""
    lum = _filtro(client, "Lum")
    client.patch(f"/api/v1/gear/filters/{lum['id']}", json={"name": "Astronomik L"})
    assert _scansiona_un_altro(client, tmp_path, "L", BAYERPAT="RGGB") == "OSC"


def test_a_merged_recognised_filter_does_not_come_back(client, tmp_path):
    """La riga standard si unisce in un filtro scritto a mano con la stessa banda: la forma `L` la
    segue (`filters.standard`)."""
    corpo = {"name": "Astronomik L", "bands": [{"band": "L"}]}
    mio = client.post("/api/v1/gear/filters", json=corpo)
    assert mio.status_code == 201, mio.text
    lum = _filtro(client, "Lum")
    r = client.patch(f"/api/v1/gear/filters/{lum['id']}", json={"merge_into": mio.json()["id"]})
    assert r.status_code == 200, r.text
    assert _scansiona_un_altro(client, tmp_path, "L") == "Astronomik L"
    assert "Lum" not in [f["name"] for f in _gear(client)["filters"]], "il filtro e' rinato"


def test_a_standard_filter_is_not_merged_into_another_band(client):
    """`Lum` dentro `R`: la forma `L` finirebbe su un filtro rosso; l'unione si rifiuta."""
    lum, red = _filtro(client, "Lum"), _filtro(client, "R")
    assert red["id"] not in lum["mergeable_into"]
    r = client.patch(f"/api/v1/gear/filters/{lum['id']}", json={"merge_into": red["id"]})
    assert (r.status_code, r.json()["detail"]["code"]) == (422, "merge_refused")


def test_the_card_of_a_filter_is_written_from_the_gear_page(client):
    lum = _filtro(client, "Lum")
    corpo = {"brand": "Astronomik", "model": "L-2"}
    assert client.patch(f"/api/v1/gear/filters/{lum['id']}", json=corpo).status_code == 200
    assert {k: _filtro(client, "Lum")[k] for k in ("brand", "model")} == corpo


def test_a_filter_is_never_merged_into_or_from_no_filter(client):
    with db(client) as conn:
        conn.execute(
            "INSERT INTO filters(name, passband, is_none, created_at)"
            " VALUES('None', 'NONE', 1, 'ora')"
        )
        nessuno = conn.execute("SELECT id FROM filters WHERE is_none = 1").fetchone()[0]
    lum = _filtro(client, "Lum")
    for da, verso in ((lum["id"], nessuno), (nessuno, lum["id"])):
        r = client.patch(f"/api/v1/gear/filters/{da}", json={"merge_into": verso})
        assert r.status_code == 422 and r.json()["detail"]["code"] == "merge_refused"


def test_a_filter_is_merged_only_into_one_with_a_known_band(client):
    """La stessa regola della tendina di *Da confermare*: un filtro di cui non si sa la banda non
    dice cosa c'era davanti, e l'Attrezzatura non lo offre come destinazione."""
    lum, h = _filtro(client, "Lum"), _filtro(client, "N")
    assert h["id"] not in lum["mergeable_into"]
    r = client.patch(f"/api/v1/gear/filters/{lum['id']}", json={"merge_into": h["id"]})
    assert (r.status_code, r.json()["detail"]["code"]) == (422, "merge_refused")


def test_a_merge_into_a_filter_that_is_gone_says_the_page_is_old(client):
    lum = _filtro(client, "Lum")
    r = client.patch(f"/api/v1/gear/filters/{lum['id']}", json={"merge_into": 99999})
    assert (r.status_code, r.json()["detail"]["code"]) == (404, "not_found")


def test_two_pieces_are_merged_from_the_gear_page_too(client):
    pezzi = {p["name"]: p for p in _gear(client)["instruments"]}
    assorbita, tenuta = pezzi["ATR2600M"], pezzi["ATR2600M(USB2.0)"]
    assert tenuta["id"] in assorbita["mergeable_into"]
    r = client.patch(
        f"/api/v1/gear/instruments/{assorbita['id']}", json={"merge_into": tenuta["id"]}
    )
    assert r.status_code == 200, r.text
    assert "ATR2600M" not in [p["name"] for p in _gear(client)["instruments"]]


@pytest.mark.parametrize(
    ("prima", "banda_attesa"),
    [
        ({"bands": [{"band": "HA"}]}, "HA"),
        ({"bands": [{"band": "HA"}, {"band": "OIII"}]}, "DUO_HAOIII"),  # era il modello ALP-T
    ],
)
def test_taking_back_no_filter_finds_again_the_band_it_had(client, prima, banda_attesa):
    """Le bande restano salvate sotto "nessun filtro": ritirato, il filtro torna a dire la banda
    che dicevano, non "sconosciuta"."""
    h = _filtro(client, "N")
    for risposta in (prima, {"is_none": True}, {"is_none": False}):
        r = client.post("/api/v1/review/apply", json={"filters": [{"id": h["id"], **risposta}]})
        assert r.status_code == 200, r.text
        client.app.state.board.join(30.0)
    with db(client) as conn:
        sql = "SELECT passband FROM filters WHERE id = ?"
        assert conn.execute(sql, (h["id"],)).fetchone()[0] == banda_attesa


def test_taking_back_no_filter_redoes_its_frames(client):
    """Detto per sbaglio "nessun filtro" e poi ritirato: i frame tornavano a contare sotto la banda
    "nessun filtro", perche' la banda restava quella e niente ripartiva."""
    h = _filtro(client, "N")

    def risponde(is_none):
        r = client.post(
            "/api/v1/review/apply", json={"filters": [{"id": h["id"], "is_none": is_none}]}
        )
        assert r.status_code == 200, r.text
        client.app.state.board.join(30.0)

    def banda():
        with db(client) as conn:
            sql = "SELECT passband FROM filters WHERE id = ?"
            return conn.execute(sql, (h["id"],)).fetchone()[0]

    risponde(True)
    assert banda() == "NONE"
    risponde(False)
    assert banda() != "NONE"
    with db(client) as conn:
        rifatti = conn.execute(
            "SELECT COUNT(*) FROM frame_stages s JOIN frames f ON f.id = s.frame_id"
            " WHERE f.filter_id = ? AND s.stage = 'normalize' AND s.status = 'done'",
            (h["id"],),
        ).fetchone()[0]
    assert rifatti > 0


def test_a_merge_the_spine_refuses_is_said(client):
    askar = by_name(_gear(client)["instruments"], "Askar 103Apo")
    r = client.patch(f"/api/v1/gear/instruments/{askar['id']}", json={"merge_into": askar["id"]})
    assert r.status_code == 422 and r.json()["detail"]["code"] == "merge_refused"


@pytest.mark.parametrize(
    ("risposta", "scritte"),
    [
        ({}, 0),
        ({"bands": [{"band": "HA"}]}, 1),
        ({"is_none": True}, 1),
        ({"brand": "Baader"}, 1),
        ({"merge_into": "Lum"}, 1),
    ],
)
def test_a_filter_answer_counts_only_when_it_writes_something(client, risposta, scritte):
    """La ricevuta dell'Applica conta le risposte che hanno scritto qualcosa: una scheda vuota no,
    la banda, "nessun filtro", un campo o un'unione si'."""
    h = next(f for f in client.get("/api/v1/review").json()["filters"] if f["name"] == "N")
    if "merge_into" in risposta:
        risposta = {"merge_into": _filtro(client, "Lum")["id"]}
    r = client.post("/api/v1/review/apply", json={"filters": [{"id": h["id"], **risposta}]})
    assert r.status_code == 200, r.text
    assert r.json()["changed"] == scritte


def test_a_filter_written_by_hand_takes_the_mono_frames_and_leaves_the_colour_ones_osc(
    client, tmp_path
):
    """Scritto `Blue`, come lo scrive il tuo programma, prende i frame mono che il vocabolario
    chiamerebbe `B`."""
    r = client.post("/api/v1/gear/filters", json={"name": "Blue", "bands": [{"band": "B"}]})
    assert r.status_code == 201, r.text
    assert _scansiona_un_altro(client, tmp_path, "Blue") == "Blue"


def test_a_colour_frame_stays_osc_after_a_filter_written_by_hand(client, tmp_path):
    """Un frame con la matrice che scrive `Blue` resta OSC, come dopo una rinomina."""
    client.post("/api/v1/gear/filters", json={"name": "Blue", "bands": [{"band": "B"}]})
    assert _scansiona_un_altro(client, tmp_path, "Blue", BAYERPAT="RGGB") == "OSC"


def test_a_filter_you_already_have_under_the_app_name_is_not_written_twice(client):
    """Scansionato l'archivio, i frame `L` stanno su `Lum`: scrivere a mano `L` farebbe due righe
    dello stesso filtro con le ore divise. Si rifiuta, e si rinomina quello che c'e'."""
    r = client.post("/api/v1/gear/filters", json={"name": "L", "bands": [{"band": "L"}]})
    assert (r.status_code, r.json()["detail"]["code"]) == (409, "spelling_taken")


def test_a_mono_frame_that_writes_the_app_name_goes_to_the_filter_written_by_hand(client, tmp_path):
    client.post("/api/v1/gear/filters", json={"name": "Blue", "bands": [{"band": "B"}]})
    assert _scansiona_un_altro(client, tmp_path, "B") == "Blue"


def test_a_colour_frame_that_writes_the_app_name_stays_osc_after_a_filter_written_by_hand(
    client, tmp_path
):
    """Il grezzo uguale al nome del vocabolario (`B`) aggancia la regola gia' prima del colore:
    su un frame a colori una banda larga non c'e', la matrice e' il filtro, e resta OSC."""
    client.post("/api/v1/gear/filters", json={"name": "Blue", "bands": [{"band": "B"}]})
    assert _scansiona_un_altro(client, tmp_path, "B", BAYERPAT="RGGB") == "OSC"


def test_a_colour_frame_that_writes_the_app_name_stays_osc_after_a_rename(client, tmp_path):
    lum = _filtro(client, "Lum")
    client.patch(f"/api/v1/gear/filters/{lum['id']}", json={"name": "Astronomik L"})
    assert _scansiona_un_altro(client, tmp_path, "Lum", BAYERPAT="RGGB") == "OSC"


def test_an_answer_on_a_word_the_vocabulary_does_not_know_stays_on_a_colour_camera(
    client, tmp_path
):
    """La matrice vince solo dove il vocabolario sa gia' che la parola e' una banda larga. Una
    risposta di Da confermare su `Filtro1` -- per un UV/IR-cut si risponde "e' il mio L" -- resta
    la tua anche su una camera a colori: e' la tua parola, non una deduzione."""
    from astrolog.spine import declarations

    with db(client) as conn:
        declarations.learn(conn, "filter", "Filtro1", "Lum")
    assert _scansiona_un_altro(client, tmp_path, "Filtro1", BAYERPAT="RGGB") == "Lum"


def _filtro_scritto(conn, nome, banda, is_none=0):
    return conn.execute(
        "INSERT INTO filters(name, passband, is_none, created_at) VALUES (?, ?, ?, ?)",
        (nome, banda, is_none, "2026-11-12T12:00:00+00:00"),
    ).lastrowid


def test_a_merge_that_cannot_be_done_says_why_in_its_error(conn):
    """Il messaggio dell'errore nomina il filtro che manca, quello di partenza o quello d'arrivo;
    e un rifiuto dice la regola: e' cio' che si legge nel log."""
    ha = _filtro_scritto(conn, "Ha", Passband.HA)
    nessuno = _filtro_scritto(conn, "Nessun filtro", Passband.NO_FILTER, is_none=1)
    with pytest.raises(LookupError, match=r"^filtro 998$"):
        gear.merge_filter(conn, 998, ha)
    with pytest.raises(LookupError, match=r"^filtro 999$"):
        gear.merge_filter(conn, ha, 999)
    with pytest.raises(
        gear.MergeRefusedError, match=r"^si unisce un filtro vero in un altro, con la banda nota$"
    ):
        gear.merge_filter(conn, nessuno, ha)


def _soglia_del_filtro(conn, filter_key, amount):
    conn.execute(
        "INSERT INTO selection_rules (rig_key, filter_key, group_key, draft, measure, enabled,"
        " kind, comparison, amount) VALUES ('A|B|500.0', ?, '', 0, 'fwhm', 1, 'relative', '>', ?)",
        (filter_key, amount),
    )


def _soglie_dei_filtri(conn):
    return {tuple(r) for r in conn.execute("SELECT filter_key, amount FROM selection_rules")}


def test_a_renamed_filter_keeps_its_selection_thresholds(conn):
    """Issue #125: la soglia della Selezione per setup e filtro sta sotto il nome del filtro;
    rinominato, la soglia lo segue."""
    mio = _filtro_scritto(conn, "Filtro3", Passband.HA)
    _soglia_del_filtro(conn, "filtro3", 2.5)

    gear.declare_filter(conn, mio, {"name": "Halpha 7nm"})

    assert _soglie_dei_filtri(conn) == {("halpha 7nm", 2.5)}


def test_a_merged_filter_leaves_the_kept_ones_thresholds(conn):
    """Unito in un filtro che ha le sue soglie, vincono quelle del filtro che resta."""
    mio = _filtro_scritto(conn, "Filtro3", Passband.HA)
    ha = _filtro_scritto(conn, "Ha", Passband.HA)
    _soglia_del_filtro(conn, "filtro3", 2.5)
    _soglia_del_filtro(conn, "ha", 3.5)

    gear.merge_filter(conn, mio, ha)

    assert _soglie_dei_filtri(conn) == {("ha", 3.5)}


def test_a_merge_writes_its_time_on_the_rule_and_on_the_frames_it_requeues(conn):
    """L'ora del gesto, non quella dell'orologio: la regola nata dall'unione e il normalize
    rimesso in coda ai frame la portano tutte e due."""
    from astrolog.spine.stages import mark_pending

    ora = "2026-11-12T12:00:00+00:00"
    mio = _filtro_scritto(conn, "Filtro3", Passband.UNKNOWN)
    ha = _filtro_scritto(conn, "Ha", Passband.HA)
    frame = insert_frame(conn, "f", created_at="prima", filter_id=mio)
    mark_pending(conn, frame, "prima")
    conn.execute("UPDATE frame_stages SET status = 'done' WHERE frame_id = ?", (frame,))

    assert gear.merge_filter(conn, mio, ha, ora) == [frame]

    regola = conn.execute(
        "SELECT target_key, created_at FROM header_aliases WHERE kind = 'filter'"
    ).fetchone()
    assert tuple(regola) == ("Ha", ora)
    stati = conn.execute(
        "SELECT stage, status, updated_at FROM frame_stages WHERE frame_id = ? ORDER BY stage",
        (frame,),
    ).fetchall()
    assert {tuple(s) for s in stati} == {
        *((stage, "pending", ora) for stage in ("group", "identify", "normalize")),
        ("measure", "done", "prima"),  # the pixels do not change with the filter's name
    }
