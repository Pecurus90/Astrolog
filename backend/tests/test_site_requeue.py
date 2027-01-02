"""Cosa rimette in coda un cambio dei siti: i frame fermi che il cambio puo' sbloccare, e solo
quelle; le notti di un sito spostato; il trasloco di casa che non tocca le notti degli altri
siti. Le regole stanno in `spine/site_requeue.py` e in `docs/domini/sito.md`.
"""

import sqlite3
from types import SimpleNamespace

from astrolog import place, site_of
from astrolog.api import sites as sites_api
from astrolog.api import work
from astrolog.db.connect import connect
from astrolog.spine import backup
from astrolog.spine import declarations as decl
from astrolog.spine.stages import StageName, mark_pending, set_status
from conftest import insert_frame, wait_until
from test_sites import _notte, create


def _in_attesa(
    conn: sqlite3.Connection,
    perche_: str | None,
    night: int | None = None,
    coord: tuple[float | None, float | None] = (45.6, 11.667),
) -> int:
    """Un frame fermo da `group` col suo perche', ripreso a quelle coordinate, con la sua notte e
    l'istante da cui viene."""
    frame = insert_frame(
        conn,
        f"h-{perche_}-{night}-{coord}",
        created_at="now",
        date_obs="2024-05-18T18:00:00.000",
        local_night="2024-05-18",
        night_id=night,
        site_lat=coord[0],
        site_lon=coord[1],
    )
    mark_pending(conn, frame)
    set_status(conn, frame, "group", "skipped" if perche_ else "done", reason=perche_)
    return frame


def _stato_di(client_vuoto, frame):
    with connect(client_vuoto.app.state.db_path) as conn:
        return conn.execute(
            "SELECT status FROM frame_stages WHERE frame_id = ? AND stage = 'group'", (frame,)
        ).fetchone()["status"]


def test_declaring_a_site_puts_the_waiting_frames_back_in_the_queue(client_vuoto, offline):
    """I frame fermi perche' il posto non si sapeva ripartono quando si dichiara un sito: ora
    l'app puo' saperlo da sola, e se non puo' la domanda torna."""
    create(client_vuoto)
    with connect(client_vuoto.app.state.db_path) as conn:
        frame = _in_attesa(conn, "site_unclear")
    create(client_vuoto, name="Montagna", latitude=45.6, longitude=11.667)
    assert _stato_di(client_vuoto, frame) == "pending"


def _pronto(client, coord):
    """Un frame che aspetta solo il suo sito: tutto il resto e' fatto."""
    with connect(client.app.state.db_path) as conn:
        frame = _in_attesa(conn, "site_unclear", coord=coord)
        oggetto = conn.execute(
            "INSERT INTO objects(created_at) VALUES('now') RETURNING id"
        ).fetchone()[0]
        conn.execute("UPDATE frames SET object_id = ? WHERE id = ?", (oggetto, frame))
        for stage in ("normalize", "identify"):
            set_status(conn, frame, stage, "done")
    return frame


def _sito_della_notte(client, frame):
    with connect(client.app.state.db_path) as conn:
        r = conn.execute(
            "SELECT s.name FROM frames f JOIN nights n ON n.id = f.night_id"
            " JOIN sites s ON s.id = n.site_id WHERE f.id = ?",
            (frame,),
        ).fetchone()
    return r and r[0]


def test_a_site_declared_gives_its_frames_their_night_without_a_scan(client_vuoto, offline):
    """Prima restavano in coda fino alla scansione dopo, «Scansione in corso, 99%»."""
    create(client_vuoto)
    frame = _pronto(client_vuoto, (45.6, 11.667))
    monte = create(client_vuoto, name="Montagna", latitude=45.6, longitude=11.667)["id"]
    assert wait_until(lambda: _sito_della_notte(client_vuoto, frame) == "Montagna")
    # spostato lontano, quei frame tornano una domanda; rimesso li', la notte torna
    r = client_vuoto.patch(f"/api/v1/sites/{monte}", json={"latitude": 46.6})
    assert r.status_code == 200, r.text
    assert wait_until(lambda: _sito_della_notte(client_vuoto, frame) is None)
    client_vuoto.patch(f"/api/v1/sites/{monte}", json={"latitude": 45.6})
    assert wait_until(lambda: _sito_della_notte(client_vuoto, frame) == "Montagna")


def test_each_site_gesture_starts_the_grouping_only_with_frames_to_group(
    client_vuoto, offline, monkeypatch
):
    partiti = []
    monkeypatch.setattr(sites_api.work, "soon", lambda _s, stages: partiti.append(stages))
    casa = create(client_vuoto)["id"]
    lontano = create(client_vuoto, name="Montagna", latitude=46.6, longitude=12.0)["id"]
    assert partiti == []
    with connect(client_vuoto.app.state.db_path) as conn:
        frame = _in_attesa(conn, "site_no_timezone")
    for gesto in (
        lambda: client_vuoto.post(f"/api/v1/sites/{lontano}/default"),
        lambda: client_vuoto.patch(f"/api/v1/sites/{casa}", json={"name": "Casa mia"}),
        lambda: client_vuoto.delete(f"/api/v1/sites/{casa}"),
    ):
        assert gesto().status_code == 200
        assert partiti.pop() == {StageName.GROUP}
    assert _stato_di(client_vuoto, frame) == "pending"


def test_a_change_that_cannot_help_puts_nothing_back_in_the_queue(client_vuoto, offline):
    """Un sito nuovo lontano dai frame fermi, o un sito che cambia solo il cielo, non puo' dire
    da solo dove fossero: rimetterle in coda farebbe rifare a `group` lo stesso lavoro."""
    create(client_vuoto)
    with connect(client_vuoto.app.state.db_path) as conn:
        frame = _in_attesa(conn, "site_unclear")
    lontano = create(client_vuoto, name="Deserto", latitude=33.45, longitude=-111.98)
    r = client_vuoto.patch(f"/api/v1/sites/{lontano['id']}", json={"sky_sqm": 21.5})
    assert r.status_code == 200, r.text
    assert _stato_di(client_vuoto, frame) == "skipped"


def test_renaming_a_site_to_the_name_an_answer_says_puts_those_frames_back(client_vuoto, offline):
    """La risposta per quelle coordinate nomina un sito che non c'era piu'; rinominato un sito
    con quel nome, la risposta aggancia di nuovo, e quei frame ripartono. Gli altri no."""
    create(client_vuoto)
    cima = create(client_vuoto, name="Cima", latitude=46.05, longitude=11.316)
    with connect(client_vuoto.app.state.db_path) as conn:
        decl.declare_coordinates(conn, place.coordinates_key(45.6, 11.667), "Rifugio")
        risposta = _in_attesa(conn, "site_unclear")
        altra = _in_attesa(conn, "site_unclear", coord=(44.0, 10.0))
    r = client_vuoto.patch(f"/api/v1/sites/{cima['id']}", json={"name": "Rifugio"})
    assert r.status_code == 200, r.text
    assert (_stato_di(client_vuoto, risposta), _stato_di(client_vuoto, altra)) == (
        "pending",
        "skipped",
    )


def test_renaming_a_site_keeps_the_answers_that_name_it(client_vuoto, offline):
    """Rinominare e' cambiare parola, non posto: le coordinate dette "di Cima" restano sue col
    nome nuovo, e la domanda non torna (Marco, 25/10/2026)."""
    create(client_vuoto)
    cima = create(client_vuoto, name="Cima", latitude=46.05, longitude=11.316)
    chiave = place.coordinates_key(45.6, 11.667)
    with connect(client_vuoto.app.state.db_path) as conn:
        decl.declare_coordinates(conn, chiave, "Cima")
    r = client_vuoto.patch(f"/api/v1/sites/{cima['id']}", json={"name": "Cima Grappa"})
    assert r.status_code == 200, r.text
    with connect(client_vuoto.app.state.db_path) as conn:
        assert site_of.site_for_coordinates(conn, chiave) == "Cima Grappa"


def test_fixing_a_site_without_a_timezone_frees_the_frames_waiting_for_it(
    client_vuoto, monkeypatch, offline
):
    """Casa non ha un fuso riconosciuto, e i frame senza coordinate aspettano per quello.
    Corrette le coordinate, il fuso c'e': quei frame ripartono, anche se non hanno coordinate da
    avvicinare e il nome non e' cambiato."""
    # come la vera: senza coordinate nessun fuso
    finta = lambda lat, lon: None if lon is None or lon < -20 else "Europe/Rome"  # noqa: E731
    monkeypatch.setattr(place, "timezone_of", finta)
    casa = create(client_vuoto, name="Senza fuso", latitude=0.0, longitude=-30.0)
    with connect(client_vuoto.app.state.db_path) as conn:
        frame = _in_attesa(conn, "site_no_timezone", coord=(None, None))
    r = client_vuoto.patch(
        f"/api/v1/sites/{casa['id']}", json={"latitude": 45.5, "longitude": 11.5}
    )
    assert r.status_code == 200, r.text
    assert _stato_di(client_vuoto, frame) == "pending"


def test_moving_home_leaves_the_nights_of_the_other_sites_alone(client_vuoto, offline):
    """Le notti che l'app ha messo su un altro sito dichiarato, per le coordinate, restano sue:
    il trasloco di casa porta con se' solo le notti di casa."""
    casa = create(client_vuoto)
    cima = create(client_vuoto, name="Cima", latitude=46.05, longitude=11.316)
    nuova = create(client_vuoto, name="Deserto", latitude=45.90, longitude=11.10)
    with connect(client_vuoto.app.state.db_path) as conn:
        _notte(conn, cima["id"], "2024-05-19")
    assert client_vuoto.post(f"/api/v1/sites/{nuova['id']}/default").status_code == 200
    with connect(client_vuoto.app.state.db_path) as conn:
        (dove,) = conn.execute(
            "SELECT site_id FROM nights WHERE night_date = '2024-05-19'"
        ).fetchone()
    assert dove == cima["id"] != casa["id"]


def test_moving_a_site_puts_its_nights_back_in_the_queue(client_vuoto, offline):
    """Spostato un sito, le notti che l'app gli aveva dato per le coordinate si rifanno: le
    coordinate dei frame potrebbero non cadere piu' li'. Quelle nate da una risposta no."""
    create(client_vuoto)
    cima = create(client_vuoto, name="Cima", latitude=46.05, longitude=11.316)
    with connect(client_vuoto.app.state.db_path) as conn:
        frame = _in_attesa(conn, None, night=_notte(conn, cima["id"], "2024-05-19"))
        detta = _in_attesa(
            conn, None, night=_notte(conn, cima["id"], "2024-05-20", source="declared")
        )
    r = client_vuoto.patch(f"/api/v1/sites/{cima['id']}", json={"latitude": 46.3})
    assert r.status_code == 200, r.text
    assert (_stato_di(client_vuoto, frame), _stato_di(client_vuoto, detta)) == ("pending", "done")


def test_moving_a_site_to_another_zone_cuts_its_declared_nights_again(client_vuoto, offline):
    """#16: in un altro fuso anche le notti nate da una risposta si ritagliano."""
    create(client_vuoto)
    cima = create(client_vuoto, name="Cima", latitude=46.05, longitude=11.316)
    with connect(client_vuoto.app.state.db_path) as conn:
        detta = _in_attesa(
            conn, None, night=_notte(conn, cima["id"], "2024-05-20", source="declared")
        )
    r = client_vuoto.patch(
        f"/api/v1/sites/{cima['id']}", json={"latitude": 40.71, "longitude": -74.0}
    )
    assert r.status_code == 200, r.text
    assert r.json()["timezone"] == "America/New_York"
    assert _stato_di(client_vuoto, detta) == "pending"


def test_the_first_site_frees_the_frames_waiting_for_a_home(client_vuoto, offline):
    """A mani vuote i frame si fermano perche' casa non c'e'; il primo sito diventa casa, e
    ripartono tutte, anche quelle senza coordinate."""
    with connect(client_vuoto.app.state.db_path) as conn:
        frame = _in_attesa(conn, "no_active_site", coord=(None, None))
    create(client_vuoto)
    assert _stato_di(client_vuoto, frame) == "pending"


def test_a_second_site_does_not_free_the_frames_waiting_for_a_home(client_vuoto, offline):
    """Un secondo sito, lontano, non e' casa: i frame fermi perche' casa non c'era restano dove
    sono -- a liberarle e' la casa, non un sito qualunque."""
    create(client_vuoto)
    with connect(client_vuoto.app.state.db_path) as conn:
        frame = _in_attesa(conn, "no_active_site", coord=(None, None))
    create(client_vuoto, name="Deserto", latitude=33.45, longitude=-111.98)
    assert _stato_di(client_vuoto, frame) == "skipped"


def _dal_file(**sito):
    return {"version": backup.VERSION, "sites": [{"name": "Montagna", "is_default": 0, **sito}]}


def _stato(conn, frame):
    return conn.execute(
        "SELECT status FROM frame_stages WHERE frame_id = ? AND stage = 'group'", (frame,)
    ).fetchone()["status"]


def test_a_restore_that_brings_a_site_near_waiting_frames_frees_them(conn):
    """#121: il ripristino porta un sito vicino ai frame fermi sul posto, come lo dichiarasse
    l'utente: ripartono. Quelli lontani no."""
    vicino = _in_attesa(conn, "site_unclear")
    lontano = _in_attesa(conn, "site_unclear", coord=(33.45, -111.98))
    backup.restore(conn, _dal_file(latitude=45.6, longitude=11.667))
    assert (_stato(conn, vicino), _stato(conn, lontano)) == ("pending", "skipped")


def test_a_restore_that_moves_a_site_frees_the_frames_near_its_old_place(conn):
    """#121: spostato dal file, il luogo vecchio non ha piu' un sito; i frame fermi li'
    ripartono, come dopo `PATCH /sites/{id}`, e la domanda torna se serve."""
    backup.restore(conn, _dal_file(latitude=45.6, longitude=11.667))
    frame = _in_attesa(conn, "site_unclear")
    backup.restore(conn, _dal_file(latitude=33.45, longitude=-111.98))
    assert _stato(conn, frame) == "pending"


def test_a_restored_home_frees_the_frames_waiting_for_a_home(conn):
    """#121: a mani vuote, il file porta la casa: i frame fermi perche' casa non c'era
    ripartono, come col primo sito dichiarato."""
    frame = _in_attesa(conn, "no_active_site", coord=(None, None))
    backup.restore(conn, _dal_file(latitude=33.45, longitude=-111.98, is_default=1))
    assert _stato(conn, frame) == "pending"


def test_a_restore_that_moves_a_site_drops_the_keep_of_the_old_place(conn):
    """#121: "Tieni" rispondeva alla misura del luogo vecchio; spostato dal file, che non ha
    una scelta sua, il luogo nuovo propone la sua, come dopo `PATCH /sites/{id}`."""
    backup.restore(conn, _dal_file(latitude=45.6, longitude=11.667, sky_dismissed=4))
    backup.restore(conn, _dal_file(latitude=46.3, longitude=11.667))
    assert conn.execute("SELECT COUNT(*) FROM site_sky_dismissed").fetchone()[0] == 0


def test_soon_tries_again_only_behind_the_job_that_runs(monkeypatch):
    asked, behind, free = [], [], iter([False, True, True])
    monkeypatch.setattr(work, "after", lambda *args: asked.append(args) or next(free))
    state = SimpleNamespace(behind=SimpleNamespace(submit=behind.append))
    work.soon(state, {StageName.GROUP})
    assert len(behind) == 1
    behind.pop()()
    assert asked == [(state, {StageName.GROUP})] * 2
    assert behind == []


def test_a_restore_that_moves_home_takes_along_the_nights_the_app_assigned(conn):
    """#122: il file fa casa un altro sito; come `POST /sites/{id}/default`, le notti che l'app
    aveva dato alla casa vecchia la seguono e si ritagliano. Quelle dichiarate restano."""
    backup.restore(conn, _dal_file(name="Casa", latitude=45.6, longitude=11.667, is_default=1))
    (casa,) = conn.execute("SELECT id FROM sites WHERE name = 'Casa'").fetchone()
    data = _in_attesa(conn, None, night=_notte(conn, casa, "2024-05-19"))
    detta = _in_attesa(conn, None, night=_notte(conn, casa, "2024-05-20", source="declared"))
    backup.restore(conn, _dal_file(latitude=46.05, longitude=11.316, is_default=1))
    dove = dict(
        conn.execute("SELECT night_date, s.name FROM nights JOIN sites s ON s.id = site_id")
    )
    assert dove == {"2024-05-19": "Montagna", "2024-05-20": "Casa"}
    assert (_stato(conn, data), _stato(conn, detta)) == ("pending", "done")


def test_a_restore_listing_the_old_home_first_still_moves_its_nights(conn):
    """#122: l'export ordina per nome, e porta anche la casa vecchia con `is_default` 0: anche
    se arriva prima della nuova, le notti dell'app seguono la casa nuova."""
    backup.restore(conn, _dal_file(name="Casa", latitude=45.6, longitude=11.667, is_default=1))
    (casa,) = conn.execute("SELECT id FROM sites WHERE name = 'Casa'").fetchone()
    _notte(conn, casa, "2024-05-19")
    file = _dal_file(latitude=46.05, longitude=11.316, is_default=1)
    vecchia = {"name": "Casa", "latitude": 45.6, "longitude": 11.667, "is_default": 0}
    file["sites"].insert(0, vecchia)
    backup.restore(conn, file)
    (dove,) = conn.execute("SELECT s.name FROM nights JOIN sites s ON s.id = site_id").fetchone()
    assert dove == "Montagna"
