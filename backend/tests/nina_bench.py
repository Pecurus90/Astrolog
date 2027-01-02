"""Un plugin N.I.N.A. finto per le notifiche: scrive nel database cio' che arriverebbe dalle rotte,
con un orologio suo, e fa girare il giro vero (`notify.rounds.round_once`) all'ora che si vuole."""

import datetime as dt
import json
import re
from dataclasses import asdict
from pathlib import Path

from astrolog.clock import iso_z
from astrolog.db.transaction import transaction
from astrolog.notify import devices, push, rounds
from astrolog.spine import live_status, night_events
from astrolog.spine.asked_plan import AskedBlock, AskedRow
from astrolog.spine.live_status import LiveStatus
from astrolog.spine.night_events import NightEvent
from night_bench import setup

NOTTE = "2026-12-12"
SEMPRE = dt.datetime(2026, 1, 1, tzinfo=dt.UTC)  # AstroLog acceso da sempre
FCM = "https://fcm.googleapis.com/fcm/send/telefono"


def ora(ore, minuti=0.0, secondi=0.0):
    """Un'ora UTC della notte del 12 dicembre: dalle 24 in poi e' il 13."""
    zero = dt.datetime(2026, 12, 12, tzinfo=dt.UTC)
    return zero + dt.timedelta(hours=ore, minutes=minuti, seconds=secondi)


class Setup:
    """Un setup col suo N.I.N.A.: lo stato dal vivo tiene cio' che non gli si dice di cambiare."""

    def __init__(self, notte, nome):
        self.notte, self.conn = notte, notte.conn
        self.id, _ = setup(self.conn, ottica=nome, camera=f"Camera {nome}")
        self.stato, self.n, self.ultimo = {}, 0, None

    def vivo(self, quando, dopo_silenzio=False, **campi):
        """Lo stato fino a `quando`, un invio ogni 40 secondi com'era, poi com'e' adesso;
        `dopo_silenzio`: senza quelli in mezzo."""
        while self.ultimo and not dopo_silenzio and (quando - self.ultimo).total_seconds() > 40:
            self._manda(self.ultimo + dt.timedelta(seconds=40))
        self.stato |= campi
        self._manda(quando)

    def _manda(self, quando):
        """`POST /stanotte/vivo`."""
        self.ultimo = quando
        s = LiveStatus(
            setup_id=self.id, interval_s=15, said_at=iso_z(quando),
            arrived_at=iso_z(quando), **{"night_date": NOTTE, **self.stato},
        )  # fmt: skip
        with transaction(self.conn):
            assert live_status.arrive(self.conn, s, None)

    def evento(self, quando, kind, arriva=None, sera=NOTTE, **campi):
        """`POST /stanotte/stato`; `arriva`: piu' tardi, dalla coda su disco del plugin."""
        self.n += 1
        e = NightEvent(
            id=f"{self.id}-{self.n}", setup_id=self.id, night_date=sera, kind=kind,
            happened_at=iso_z(quando), arrived_at=iso_z(arriva or quando), **campi,
        )  # fmt: skip
        with transaction(self.conn):
            night_events.arrive(self.conn, e)

    def posa(self, inizio, posa_s=300.0, **campi):
        """`POST /stanotte/pose`: arriva a posa finita."""
        self.n += 1
        riga = {
            "id": f"{self.id}-{self.n}", "setup_id": self.id, "night_date": NOTTE,
            "start_utc": iso_z(inizio), "exposure_s": posa_s, "object_name": "M 31",
            "filter_key": "L",
            "arrived_at": iso_z(inizio + dt.timedelta(seconds=posa_s)), **campi,
        }  # fmt: skip
        colonne = ", ".join(riga)
        with transaction(self.conn):
            self.conn.execute(
                f"INSERT INTO announced_frames ({colonne}) VALUES ({', '.join('?' * len(riga))})",  # noqa: S608
                tuple(riga.values()),
            )

    def piano(self, inizio, fine, chiesto=None, nomi=("M 31",), frames=10, sera=NOTTE):
        """Il piano chiesto dal plugin: blocchi uguali fra inizio e fine."""
        passo = (fine - inizio) / len(nomi)
        blocchi = [
            AskedBlock("oggetto", nome, iso_z(inizio + passo * i), iso_z(inizio + passo * (i + 1)),
                       None, (AskedRow("L", "L", 300.0, frames),), ())
            for i, nome in enumerate(nomi)
        ]  # fmt: skip
        self.conn.execute(
            "INSERT INTO asked_plans (setup_id, site_id, night_date, ends_at, min_altitude_deg,"
            " blocks_json, asked_at) VALUES (?, 1, ?, ?, 30, ?, ?)",
            (self.id, sera, iso_z(fine), json.dumps([asdict(b) for b in blocchi]),
             iso_z(chiesto or ora(15))),
        )  # fmt: skip


class Notte:
    """L'archivio, un telefono iscritto, e cio' che gli arriva."""

    def __init__(self, conn, db_path, monkeypatch):
        self.conn, self.db_path = conn, db_path
        self.app = rounds.Host(Path(db_path), lambda: False, lambda *_: True, lambda _: 0)
        self.arrivate, self.servizio = [], 201
        with transaction(conn):
            devices.ensure_key(conn)
            devices.add(conn, FCM, "P", "A", "")
        monkeypatch.setattr(push, "_fetch", self._fetch)

    def _fetch(self, device, data, key, message):
        assert key == devices.private_key(self.conn)
        self.arrivate.append((device.endpoint, message))
        if isinstance(self.servizio, Exception):
            raise self.servizio
        return self.servizio

    def giro(self, quando, da=SEMPRE):
        """Un giro: i titoli arrivati al telefono."""
        prima = len(self.arrivate)
        rounds.round_once(self.app, quando, da)
        # il nome intero del setup e' "FRA400 \u00b7 Camera FRA400": nelle prove basta l'ottica
        return [re.sub(" \u00b7 Camera \\w+", "", m.title) for _, m in self.arrivate[prima:]]

    def giri(self, da, a, ogni_s=20.0, sveglio=SEMPRE):
        """Un giro ogni `ogni_s` fra due ore, il plugin muto."""
        titoli, t = [], da
        while t <= a:
            titoli += self.giro(t, sveglio)
            t += dt.timedelta(seconds=ogni_s)
        return titoli

    @property
    def ultima(self):
        """L'ultimo messaggio arrivato."""
        return self.arrivate[-1][1]
