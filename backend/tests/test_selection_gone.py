"""I frame rimasti senza file (spina-scan.md, "Un file che sparisce"; Marco, 1/1/2027): una domanda
per oggetto sulle loro ore. File veri e scansioni vere: la regola dipende da cosa la scansione
segna, e una cartella che non risponde non deve far chiedere niente."""

import os
import shutil

import pytest

from astrolog import frame_previews
from astrolog.api import review_write
from astrolog.api.models_review_apply import ReviewApply
from astrolog.clock import now_iso
from astrolog.db.connect import connect
from astrolog.pipeline import changes, scan, scan_history, walk
from astrolog.pipeline.changes import open_receipt
from astrolog.pipeline.reading import scan_once
from astrolog.pipeline.scanner import Skip, Skipped
from astrolog.selection import aside, gone, rewrite
from astrolog.spine import gear_usage
from astrolog.spine.declarations import HoursAnswer
from conftest import add_folder, one, online_only, review, unreadable_dir, write_light
from test_selection_rewrite import _object, _rig


class _World:
    """Cinque frame di M 31 in una cartella, letti; le altre cartelle si aggiungono."""

    def __init__(self, conn, tmp_path) -> None:
        self.conn = conn
        self.root = tmp_path / "archivio"
        for i in range(5):
            write_light(self.path(i), date=f"2024-05-17T21:0{i}:00")
        self.roots = [add_folder(conn, self.root)]
        self.scan()
        conn.execute(
            "UPDATE frames SET object_id = ?, rig_id = ?", (_object(conn, "m31"), _rig(conn))
        )

    def path(self, i):
        return self.root / f"M31/L_{i}.fits"

    def frame(self, i):
        rel = f"M31/L_{i}.fits"
        return one(self.conn, "SELECT frame_id FROM pipeline_files WHERE rel_path = ?", (rel,))

    def scan(self, *roots, min_age_s=0):
        """Le cartelle dette, o tutte, in un gesto solo come Scansiona; poi cio' che la fine del
        giro riscrive."""
        gesture, receipts = None, []
        for root_id in roots or self.roots:
            receipts.append((root_id, open_receipt(self.conn, root_id, now_iso(), gesture)))
            gesture = receipts[0][1]
        for root_id, receipt in receipts:
            scan_once(self.conn, root_id, receipt, min_age_s)
        rewrite.rewrite(self.conn)

    def lose(self, *which):
        for i in which:
            os.remove(self.path(i))

    def asked(self):
        return [(g.key, g.frames) for g in gone.by_object(self.conn)]

    def say(self, key, answer):
        gone.answer(self.conn, key, answer, now_iso())
        rewrite.rewrite(self.conn)

    def counted(self):
        return one(
            self.conn, "SELECT COUNT(*) FROM frames WHERE copy_of IS NULL AND set_aside IS NULL"
        )


@pytest.fixture
def world(conn, tmp_path):
    return _World(conn, tmp_path)


def test_files_gone_ask_once_per_object_and_the_hours_stay_until_answered(world):
    world.lose(0, 1)
    world.scan()
    (group,) = gone.by_object(world.conn)
    assert (group.key, group.object, group.answer) == ("open:m31", "m31", None)
    assert (group.frames, group.integration_s, group.untimed) == (2, 600.0, 0)
    assert group.nights == ["2024-05-17"]
    assert world.counted() == 5


def test_a_yes_takes_the_hours_out_everywhere_written_and_is_not_asked_again(world):
    gear_usage.write(world.conn)
    world.lose(0, 1)
    world.scan()
    world.say("open:m31", HoursAnswer.DROP)
    assert world.counted() == 3
    assert one(world.conn, "SELECT frames FROM gear_usage WHERE subject = 'rig'") == 3
    world.scan()
    assert (world.counted(), world.asked()) == (3, [("drop:m31", 2)])


def test_a_no_keeps_the_hours_and_is_not_asked_again(world):
    world.lose(0, 1)
    world.scan()
    world.say("open:m31", HoursAnswer.KEEP)
    world.scan()
    assert (world.counted(), world.asked()) == (5, [("keep:m31", 2)])


def test_an_answer_can_be_changed_and_a_later_loss_is_a_new_question(world):
    world.lose(0)
    world.scan()
    world.say("open:m31", HoursAnswer.DROP)
    world.lose(1, 2)
    world.scan()
    assert world.asked() == [("open:m31", 2), ("drop:m31", 1)]
    world.say("drop:m31", HoursAnswer.KEEP)
    assert (world.counted(), world.asked()) == (5, [("open:m31", 2), ("keep:m31", 1)])


def test_a_file_back_counts_again_and_leaves_the_page(world, tmp_path):
    shutil.copy2(world.path(0), tmp_path / "salvato.fits")
    world.lose(0)
    world.scan()
    world.say("open:m31", HoursAnswer.DROP)
    assert world.counted() == 4
    shutil.copy2(tmp_path / "salvato.fits", world.path(0))
    world.scan()
    assert (world.counted(), world.asked()) == (5, [])


def test_a_folder_that_does_not_answer_asks_nothing(world):
    os.rename(world.root, world.root.with_name("staccata"))
    world.scan()
    assert (world.counted(), world.asked()) == (5, [])


def test_a_frame_moved_between_two_registered_folders_asks_nothing(world, tmp_path):
    other = tmp_path / "altra"
    other.mkdir()
    world.roots.append(add_folder(world.conn, other))
    world.scan()
    shutil.move(world.path(0), other / "L_0.fits")
    world.scan(world.roots[0])  # the other one is still to be read: not known yet
    assert world.asked() == []
    world.scan(world.roots[1])
    assert (world.counted(), world.asked()) == (5, [])


@pytest.mark.parametrize("why", ["online", "online, past the list", "locked", "just written"])
def test_a_frame_moved_where_its_file_is_seen_but_not_read_asks_nothing(
    world, tmp_path, monkeypatch, why
):
    """Nella cartella d'arrivo il file c'e' ma la scansione non lo legge: il frame non e' sparito.
    L'altro, cancellato davvero, si chiede; coi nomi non tutti scritti nella ricevuta si aspetta."""
    other = tmp_path / "altra"
    other.mkdir()
    world.roots.append(add_folder(world.conn, other))
    world.scan()
    shutil.move(world.path(0), other / "L_0.fits")
    world.lose(1)
    with monkeypatch.context() as fake:
        if why == "locked":
            read = scan.scan_file
            fake.setattr(
                scan,
                "scan_file",
                lambda p, s: Skipped(p, Skip.UNREADABLE) if p.parent == other else read(p, s),
            )
        elif why == "just written":
            os.utime(other / "L_0.fits")
        else:
            online_only(fake, other / "L_0.fits")
            fake.setattr(changes, "LEFT_OUT_KEPT", 100 if why == "online" else 0)
        world.scan(min_age_s=30 if why == "just written" else 0)
    named = why in ("online", "locked")
    assert world.asked() == ([("open:m31", 1)] if named else [])
    world.scan()
    assert (world.counted(), world.asked()) == (5, [("open:m31", 1)])


@pytest.mark.parametrize(("before", "asked"), [(False, []), (True, [("open:m31", 1)])])
def test_a_subfolder_closed_since_the_loss_holds_the_question_one_always_closed_does_not(
    world, tmp_path, monkeypatch, before, asked
):
    """Una sottocartella che si leggeva e ora no puo' tenere il file; una mai leggibile, come
    quelle di servizio di un NAS, non deve spegnere la domanda per sempre."""
    sub = tmp_path / "altra/sub"
    sub.mkdir(parents=True)
    world.roots.append(add_folder(world.conn, sub.parent))
    with monkeypatch.context() as fake:
        if before:
            unreadable_dir(fake, walk, sub)
        world.scan()
    shutil.move(world.path(0), sub / "L_0.fits")
    with monkeypatch.context() as fake:
        unreadable_dir(fake, walk, sub)
        world.scan()
        assert world.asked() == asked
        world.scan()
        assert world.asked() == asked
    world.scan()
    assert (world.counted(), world.asked()) == (5, [])


def test_a_file_gone_from_the_last_folder_read_is_asked_in_the_same_scan(world, tmp_path):
    other = tmp_path / "altra"
    write_light(other / "b.fits", date="2024-06-01T21:00:00")
    write_light(other / "resta.fits", date="2024-06-01T21:10:00")
    world.roots.append(add_folder(world.conn, other))
    world.scan()
    world.conn.execute("UPDATE frames SET object_id = (SELECT MIN(object_id) FROM frames)")
    os.remove(other / "b.fits")
    world.scan()
    assert world.asked() == [("open:m31", 1)]


def test_with_a_folder_offline_the_question_waits_for_it(world, tmp_path):
    other = tmp_path / "altra"
    write_light(other / "b.fits", date="2024-06-01T21:00:00")
    world.roots.append(add_folder(world.conn, other))
    world.scan()
    os.rename(other, tmp_path / "staccata")
    world.lose(0)
    world.scan()
    assert world.asked() == []
    os.rename(tmp_path / "staccata", other)
    world.scan()
    assert world.asked() == [("open:m31", 1)]


def test_a_retired_folder_is_not_waited_for(world, tmp_path):
    world.conn.execute(
        "UPDATE pipeline_roots SET retired_at = 'ora' WHERE id = ?",
        (add_folder(world.conn, tmp_path / "ritirata"),),
    )
    world.lose(0)
    world.scan()
    assert world.asked() == [("open:m31", 1)]


@pytest.mark.parametrize(("found", "asked"), [(0, []), (4, [("open:m31", 1)])])
def test_another_disk_under_the_folder_asks_nothing_a_remount_does(world, found, asked):
    """Stessa lettera, altro disco: nessun file di prima. Un rimontaggio cambia il numero del disco
    e ritrova gli altri: li' un file mancante e' davvero sparito."""
    for i in range(5 - found):
        world.lose(i)
    write_light(world.root / "altro.fits", obj="M 42", date="2025-01-01T21:00:00")
    world.conn.execute("UPDATE pipeline_roots SET device = 'un altro'")
    world.scan()
    assert world.asked() == asked


def test_an_original_gone_with_its_copy_still_there_asks_nothing(world):
    world.conn.execute(
        "UPDATE frames SET copy_of = ? WHERE id = ?", (world.frame(0), world.frame(1))
    )
    world.lose(0)
    world.scan()
    assert world.asked() == []
    world.lose(1)
    world.scan()
    assert world.asked() == [("open:m31", 1)]


def test_a_copy_back_gives_its_original_the_hours_back(world, tmp_path):
    world.conn.execute(
        "UPDATE frames SET copy_of = ? WHERE id = ?", (world.frame(0), world.frame(1))
    )
    shutil.copy2(world.path(1), tmp_path / "salvato.fits")
    world.lose(0, 1)
    world.scan()
    world.say("open:m31", HoursAnswer.DROP)
    assert (world.counted(), world.asked()) == (3, [("drop:m31", 1)])
    shutil.copy2(tmp_path / "salvato.fits", world.path(1))
    world.scan()
    assert (world.counted(), world.asked()) == (4, [])


def test_frames_without_an_object_are_one_question_without_a_name(world):
    world.conn.execute("UPDATE frames SET object_id = NULL")
    world.lose(0, 1)
    world.scan()
    (group,) = gone.by_object(world.conn)
    assert (group.key, group.object, group.frames) == ("open:", None, 2)


def test_an_answer_no_longer_asked_is_refused(world):
    with pytest.raises(LookupError, match="open:m31"):
        gone.answer(world.conn, "open:m31", HoursAnswer.DROP, "ora")


def test_the_object_with_more_frames_lost_comes_first(world):
    world.conn.execute(
        "UPDATE frames SET object_id = ? WHERE id = ?", (_object(world.conn, "a1"), world.frame(0))
    )
    world.lose(0, 1, 2)
    world.scan()
    assert world.asked() == [("open:m31", 2), ("open:a1", 1)]


def test_an_answer_keeps_its_instant_and_only_a_change_recounts(world):
    world.lose(0)
    world.scan()
    body = ReviewApply.model_validate({"gone": [{"key": "open:m31", "answer": "drop"}]})
    assert review_write._answer_gone(world.conn, body, "ora") == 1
    sql = "SELECT created_at FROM declarations WHERE field = 'hours'"
    assert one(world.conn, sql) == "ora"
    assert [aside.mark(world.conn), aside.mark(world.conn)] == [True, False]


def test_a_file_gone_from_scartate_stays_out_without_a_question(world):
    world.conn.execute(
        "INSERT INTO selection_moves SELECT id, rel_path, 'ora' FROM pipeline_files"
        " WHERE rel_path = 'M31/L_0.fits'"
    )
    rewrite.rewrite(world.conn)
    world.lose(0)
    world.scan()
    assert (world.counted(), world.asked()) == (4, [])


def test_the_pictures_stay_while_the_hours_count(world, tmp_path):
    frame_id = world.frame(0)
    fingerprint = one(
        world.conn, "SELECT fingerprint FROM pipeline_frames WHERE id = ?", (frame_id,)
    )
    world.conn.execute(
        "INSERT INTO pipeline_previews (frame_id, outcome, curve, version, written_at)"
        " VALUES (?, 'written', '[]', ?, 'ora')",
        (frame_id, frame_previews.VERSION),
    )
    picture = frame_previews.path_of(tmp_path / "foto", fingerprint, frame_previews.View.OWN)
    picture.parent.mkdir(parents=True)
    picture.write_bytes(b"x")
    world.lose(0)
    world.scan()
    assert frame_previews.sweep(world.conn, tmp_path / "foto") == 0
    world.say("open:m31", HoursAnswer.DROP)
    assert frame_previews.sweep(world.conn, tmp_path / "foto") == 1


def test_the_scan_says_how_many_files_are_no_longer_there_moves_aside(world):
    world.lose(0, 1)
    os.rename(world.path(2), world.root / "M31/spostato.fits")
    world.scan()
    (last, _) = scan_history.page(world.conn, 10, 0, None)
    total, (folder,) = scan_history.receipt(world.conn, last.id)
    assert (last.gone, total.missing, folder.tally.missing) == (2, 2, 2)


def test_the_page_asks_and_apply_takes_the_hours_out(client):
    """La sezione conta, Applica scrive e fa uscire le ore, la risposta resta in pagina."""
    with connect(client.app.state.db_path) as conn:
        path, rel = conn.execute(
            "SELECT r.path, p.rel_path FROM pipeline_files p JOIN pipeline_roots r"
            " ON r.id = p.root_id JOIN frames f ON f.id = p.frame_id WHERE f.copy_of IS NULL"
            " AND f.set_aside IS NULL AND f.asks_type = 0 AND f.object_id IS NOT NULL"
        ).fetchone()
        os.remove(os.path.join(path, rel))
        for (root_id,) in conn.execute("SELECT id FROM pipeline_roots").fetchall():
            scan_once(conn, root_id)
        rewrite.rewrite(conn)
    page = review(client)
    (group,) = page["gone"]
    assert {"key": "gone", "count": 1} in page["sections"]
    done = client.post(
        "/api/v1/review/apply", json={"gone": [{"key": group["key"], "answer": "drop"}]}
    )
    assert (done.status_code, done.json()["changed"], done.json()["requeued"]) == (200, 1, 0)
    after = review(client)
    assert [g["answer"] for g in after["gone"]] == ["drop"]
    assert after["to_confirm"] == page["to_confirm"] - 1
    with connect(client.app.state.db_path) as conn:
        assert one(conn, "SELECT COUNT(*) FROM frames WHERE set_aside = 'deleted'") == 1
    again = client.post(
        "/api/v1/review/apply", json={"gone": [{"key": group["key"], "answer": "keep"}]}
    )
    assert (again.status_code, again.json()["detail"]["code"]) == (404, "not_found")
