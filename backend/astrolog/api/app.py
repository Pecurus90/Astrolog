"""Nothing runs in the background unless the launcher asks (`scan_every_s`, `weather_every_s`).
No login still means a host guard and, on the desktop, a token."""

import datetime as dt
import logging
import sqlite3
import threading
import time
from collections.abc import AsyncIterator, Awaitable, Callable, Iterable
from contextlib import AbstractAsyncContextManager, asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, Request, Response
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.routing import APIRoute
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import State
from starlette.middleware.gzip import DEFAULT_EXCLUDED_CONTENT_TYPES as NOT_GZIPPED

from .. import __version__, ground_map, home_net, sky_maps
from ..catalog import load as catalog_load
from ..clock import night_date, now_iso
from ..db.connect import connect, ensure_database
from ..db.paths import cache_dir
from ..db.paths import data_root as env_data_root
from ..db.transaction import transaction
from ..login import account, sessions, tries
from ..notify import devices, rounds
from ..orbits import satellites
from ..pipeline.board import Board
from ..site_of import Site, home_site, home_tonight
from ..spine import (
    archive_criteria,
    catalog_sky,
    moon_calendar,
    night_moons,
    object_candidates,
    project_ahead,
    stages,
)
from ..spine.stages import StageName
from ..startup import DEFAULT_PORT, LOCAL_HOSTS
from ..sun_pictures import SunPictures
from ..true_time import TrueTime
from ..weather import climate, forecast, history, setups
from . import (
    access,
    announced,
    archive,
    backup,
    camera_bias,
    dome,
    event_helps,
    folders,
    gear,
    gear_write,
    live,
    login,
    night_events,
    night_measures,
    night_plan,
    night_setup,
    nights,
    nina_link,
    notifications,
    objects,
    orbits,
    page,
    phones,
    pipeline,
    planner,
    planner_body,
    planner_events,
    planner_globes,
    previews,
    projects,
    research,
    research_measures,
    research_orbit,
    research_overview,
    research_register,
    research_report,
    research_sent,
    research_statistics,
    review,
    review_online,
    scan,
    scan_history,
    search,
    selection,
    selection_preview,
    selection_starts,
    services,
    session_cookie,
    settings,
    settings_nina,
    site_horizon,
    sites,
    sky,
    sky_events,
    sky_objects,
    solar_projects,
    statistics,
    sun_card,
    tonight,
    tonight_sky,
    tower,
    weather,
    year,
)
from .deps import get_db
from .models import Health
from .paths import disk_form

log = logging.getLogger(__name__)

# Request header carrying the desktop's access token, or a N.I.N.A. computer's key.
TOKEN_HEADER = "X-AstroLog-Token"  # noqa: S105 - the header's name, not the secret


def _readable_id(route: APIRoute) -> str:
    """The client is generated from these ids: FastAPI's default (`review_api_v1_review_get`)
    would leak into it, and renaming later breaks its users."""
    return route.name


def _scheduler(state: State, every_s: float, stop_event: threading.Event) -> None:
    """Background loop: every `every_s` seconds a scan round over the active folders, until stop."""
    while not stop_event.wait(every_s):
        # A round that falls (a database held by another write) is logged; the next one comes.
        try:
            _scan_round(state, stop_event)
        except Exception:
            log.exception("cadenza: il giro delle scansioni e' caduto")


def _scan_round(state: State, stop_event: threading.Event) -> None:
    """Scans the active folders one after the other, waiting for each reading; stops when asked."""
    conn = connect(state.db_path)
    try:
        for folder_id in scan.active_folder_ids(conn):
            if stop_event.is_set() or state.board.is_running():
                break
            # A folder that cannot start is logged and skipped; the round goes on.
            try:
                scan.start_scan(state, conn, folder_id)
            except Exception as err:  # noqa: BLE001
                log.warning(
                    "cadenza: scansione non avviata",
                    extra={"folder_id": folder_id, "error": str(err)},
                )
            if stop_event.is_set():  # closed while starting: the start cleared the app's stop
                state.board.stop()
            state.board.join()  # the reading, never the round's solve
    finally:
        conn.close()


# [T] a site declared now gets its forecast at once, not at the next three-hour round.
_WEATHER_TICK_S = 60


def _weather_scheduler(db_path: str, every_s: float, stop_event: threading.Event) -> None:
    """Climate, forecast when `forecast.Cadence` says so, and one step of history: each on its own,
    so a fallen one is logged and what was there stays."""
    cadence = forecast.Cadence(every_s)
    while True:
        # A round whose database cannot be opened (held by another write) waits for the next one.
        try:
            _weather_round(db_path, cadence)
        except Exception:
            log.exception("meteo: il giro non e' partito")
        if stop_event.wait(_WEATHER_TICK_S):
            return


def _tonight_step(conn: sqlite3.Connection, site: Site | None) -> None:
    """Tonight's sky written before anyone reads it: at start and every round (#96)."""
    try:
        if tonight_sky.step(conn, site):
            conn.commit()
    except Exception:
        log.exception("stanotte: il giro del cielo e' caduto")
    try:  # a new day, a scan, a new formula: months, groups and nights follow without a gesture
        if project_ahead.follow(conn, home_tonight(conn)):
            conn.commit()
    except Exception:
        log.exception("progetti: mesi buoni e prossime notti non riscritti")


def _catalog_step(conn: sqlite3.Connection) -> None:
    """Seconds of work: in the round only, never at start nor inside a gesture."""
    try:
        if catalog_sky.follow(conn, home_tonight(conn)):
            conn.commit()
    except Exception:
        log.exception("planner: il cielo del catalogo non riscritto")


def _events_step(conn: sqlite3.Connection) -> None:
    """The satellites' orbits when due, then the sky's events: seconds of work, each on its own."""
    now = dt.datetime.now(dt.UTC)
    try:
        satellites.step(conn, now)
    except Exception:
        log.exception("satelliti: il giro delle orbite e' caduto")
    try:
        if sky_events.step(conn, home_site(conn), now):
            conn.commit()
    except Exception:
        log.exception("planner: gli eventi del cielo non riscritti")


def _sun_step(conn: sqlite3.Connection, site: Site | None) -> None:
    """The Sun's activity when due, and the card that shows it."""
    try:
        if sun_card.step(conn, site, dt.datetime.now(dt.UTC)):
            conn.commit()
    except Exception:
        log.exception("sole: il giro dell'attivita' e' caduto")


def _tonight_at_start(db_path: str | Path) -> None:
    """At start: tonight's sky and projects, the nights' Moon, the archive criteria rewritten."""
    conn = connect(db_path)
    try:
        _tonight_step(conn, home_site(conn))
        try:
            night_moons.refresh(conn)  # rows of an older formula: once, at the first start
        except Exception:
            log.exception("notti: la Luna delle notti non riscritta all'avvio")
        try:  # counted by the code now running, not the one that wrote them (ADR 0048)
            with transaction(conn):
                archive_criteria.write(conn)
        except Exception:
            log.exception("archivio: le voci non riscritte all'avvio")
    finally:
        conn.close()


def _weather_round(db_path: str, cadence: forecast.Cadence) -> None:
    """One weather round: climate, Moon calendar, tonight's and catalog sky, night setups, forecast
    when due, one history step; each failure logged apart."""
    conn = connect(db_path)
    try:
        site = home_site(conn)
        log.debug("meteo: giro a %.2f, sito %s", time.monotonic(), site.id if site else None)
        try:
            climate.step(conn, site)  # before the forecast, which reads it
        except Exception:
            log.exception("meteo: il giro della climatologia e' caduto")
        try:
            tonight = night_date(now_iso(), site.timezone) if site else None
            if tonight and moon_calendar.step(conn, site, dt.date.fromisoformat(tonight)):
                conn.commit()
        except Exception:
            log.exception("luna: il giro del calendario e' caduto")
        _tonight_step(conn, site)
        _sun_step(conn, site)
        _catalog_step(conn)
        try:
            if setups.step(conn):  # a setup changed reaches the written nights
                conn.commit()
        except Exception:
            log.exception("meteo: i setup delle notti non riscritti")
        if cadence.due(site, time.monotonic()):
            outcome = weather.weather_round(conn, site)
            log.debug("meteo: previsione a %.2f, esito %s", time.monotonic(), outcome)
            cadence.done(site, outcome, time.monotonic())
    except Exception:
        log.exception("meteo: il giro della previsione e' caduto")
    _events_step(conn)  # after the forecast, whose clouds they carry
    try:
        # also without a home site, and apart, so a fallen forecast does not stop it
        if history.step(conn) is None:  # the nights shot first, one call per round
            history.fill(conn)
    except Exception:
        log.exception("meteo: il giro dello storico e' caduto")
    finally:
        conn.close()


def _ensure_push_key(db_path: str | Path) -> None:
    """The key the notifications are signed with, before a page asks for it."""
    conn = connect(db_path)
    try:
        with transaction(conn):
            devices.ensure_key(conn)
    finally:
        conn.close()


def _account_in_force(db_path: str | Path) -> account.Account | None:
    """The account of the file, and the devices of another out. No file: the password was forgotten
    on purpose, and the wrong tries with it."""
    found = account.read(db_path)
    conn = connect(db_path)
    try:
        with transaction(conn):
            sessions.follow(conn, found and found.id)
            if found is None:
                tries.forget(conn)
    finally:
        conn.close()
    return found


# Where a response gives a cookie, and says that any cache may keep it (RFC 9111 5.2.2.9).
_COOKIE, _CACHE, _PUBLIC = "set-cookie", "cache-control", "public"


def _with_cookie(request: Request, response: Response) -> Response:
    """A device in use keeps its cookie as long as its session; one just given or taken back by the
    route stays as it is."""
    entered: sessions.Entered | None = getattr(request.state, "entered", None)
    shared = _PUBLIC in (response.headers.get(_CACHE) or "")  # a cache may give it to another
    given = _COOKIE in response.headers
    if entered and entered.renewed and entered.stays and not given and not shared:
        now: account.Account | None = request.app.state.account
        if now is not None:
            key, https = session_cookie.key_of(request, now)
            if key:  # none: the account changed meanwhile, and its new cookie stands
                session_cookie.give(response, now, key, stays=True, https=https)
    return response


def _load_catalog(db_path: str | Path) -> None:
    """A catalog that fails to load does not stop the app: the archive still works without names
    (what is left in place is the contract of GET /api/health)."""
    conn = connect(db_path)
    try:
        try:
            loaded = catalog_load.load_catalog(conn)
        except Exception:
            log.exception("catalogo: non si e' potuto caricare, l'app parte lo stesso")
            return
        if loaded:
            # objects born before this catalog would stay out of it for good: identify again
            with transaction(conn):
                stages.invalidate(
                    conn, stages.passed_by(conn, StageName.IDENTIFY), StageName.IDENTIFY
                )
            # the criteria and the candidates of the questions name objects from the catalog
            try:
                with transaction(conn):
                    archive_criteria.write(conn)
                object_candidates.write(conn)
            except Exception:
                log.exception("catalogo caricato, ma i criteri e i candidati che ne vengono no")
    finally:
        conn.close()


def _lifespan(
    scan_every_s: float | None, weather_every_s: float | None
) -> Callable[[FastAPI], AbstractAsyncContextManager[None]]:
    """App lifespan: starts the scan, weather and orbit threads as asked; on close stops and joins
    every job and thread."""

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        # Never the last close: that one locks the file to delete the WAL, and an antivirus on
        # Windows can stretch it past the busy timeout of whoever opens meanwhile.
        keepalive = connect(app.state.db_path, check_same_thread=False)
        _tonight_at_start(app.state.db_path)
        stop_event = threading.Event()
        scheduler = threading.Thread(
            target=_scheduler,
            args=(app.state, scan_every_s, stop_event),
            name="astrolog-scheduler",
            daemon=True,
        )
        if scan_every_s:
            scheduler.start()
        if weather_every_s:
            threading.Thread(
                target=_weather_scheduler,
                args=(app.state.db_path, weather_every_s, stop_event),
                name="astrolog-weather",
                daemon=True,
            ).start()
            # the other round that goes out: with the weather's, never in the suite
            threading.Thread(
                target=orbits.scheduler,
                args=(app.state, stop_event),
                name="astrolog-orbits",
                daemon=True,
            ).start()
            host = rounds.Host(
                Path(app.state.db_path),
                app.state.board.is_running,
                folders.is_away,
                lambda conn: review.review(conn).to_confirm,
            )
            threading.Thread(
                target=rounds.scheduler,
                args=(host, stop_event),
                name="astrolog-notify",
                daemon=True,
            ).start()
        try:
            yield
        finally:
            stop_event.set()
            app.state.orbits_wake.set()  # its hour's wait ends with the app
            # a job outliving the app writes to a closed state: stopped at its next item, awaited;
            # the schedule first, or it starts the next folder
            app.state.board.stop()
            app.state.behind.stop()  # its ASTAP killed: the close does not wait for a folder
            if scheduler.is_alive():
                scheduler.join()
            app.state.board.stop()  # again: the schedule may have started a job meanwhile
            app.state.behind.close()  # no job taken after this; the one taken ends stopped
            app.state.board.join()
            app.state.behind.join()
            keepalive.close()

    return lifespan


def create_app(  # noqa: PLR0913
    db_path: str | Path | None = None,
    *,
    data_root: str | None = None,
    scan_every_s: float | None = None,
    weather_every_s: float | None = None,
    hosts: Iterable[str] = (),
    token: str | None = None,
    port: int = DEFAULT_PORT,
    alone: bool = False,
    proxy_port: int | None = None,
    web_dir: str | Path | None = None,
) -> FastAPI:
    """`hosts`: the NAS's name and address; `token`: the desktop, where `access` decides who enters.
    `port`, `alone` (this PC only): the plugin's address; `proxy_port`: an https proxy's."""
    if db_path is None:
        from ..db.paths import db_path as default_db_path

        db_path = default_db_path()
    root = data_root if data_root is not None else env_data_root()
    root = None if root is None else disk_form(root)
    ensure_database(db_path, set_aside=bool(root))
    _ensure_push_key(db_path)
    _load_catalog(db_path)

    app = FastAPI(
        title="AstroLog API",
        version=__version__,
        lifespan=_lifespan(scan_every_s, weather_every_s),
        generate_unique_id_function=_readable_id,
    )
    app.state.web_dir = Path(web_dir) if web_dir else page.WEB_DIR
    app.state.db_path = str(db_path)
    app.state.data_root = root
    app.state.behind = scan.behind(db_path)
    app.state.board = Board(app.state.behind.submit)  # the user's jobs, on Behind's thread
    app.state.token = token
    app.state.account = _account_in_force(db_path)
    app.state.turns = login.Turns()  # who types a password waits for the one before
    app.state.turns_inside = login.Turns()  # apart, who is in and changes it
    app.state.pairing = None  # the code shown for a phone, `spine.phones.Pairing`
    app.state.port = port
    app.state.alone = alone
    app.state.proxy_port = proxy_port
    app.state.last_scan = None  # (folder_id, run_id) of the last scan started
    app.state.gesture = None  # that gesture (its first receipt's id): its outcome, its receipts
    app.state.backup_offer = backup.offered_on_start(db_path)
    app.state.orbits_wake = threading.Event()  # the switch turned on: no wait for the hour
    app.state.orbits_forced = threading.Event()  # "download now", without the month
    app.state.sky_tiles = sky_maps.Tiles(cache_dir() / "hips")
    app.state.ground_tiles = ground_map.Tiles(cache_dir() / "ground")
    app.state.true_time = TrueTime()
    app.state.sun_pictures = SunPictures(cache_dir() / "sun")

    app.add_middleware(
        access.TrustedNames,
        # Tailscale's names and the proxy's: `access.caller` keeps what they open apart
        allowed_hosts=[*LOCAL_HOSTS, home_net.TAILSCALE_NAMES, *(h for h in hosts if h)],
    )
    # the NAS is often watched from a phone; the stylesheet goes from 57.9 kB to 10.4
    # a JPEG does not shrink: compressing the previews would only spend the NAS's CPU
    app.add_middleware(
        GZipMiddleware,
        exclude_content_types=(
            *NOT_GZIPPED,
            "image/jpeg",
            "image/png",
            "application/fits",  # a map's measures: noise, that does not shrink either
            *page.FONT_TYPES.values(),
        ),
    )

    @app.middleware("http")
    async def require_token(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        refused = await access.refusal(request, request.headers.get(TOKEN_HEADER, ""))
        return refused or _with_cookie(request, await call_next(request))

    @app.middleware("http")
    async def keep_the_backup(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        """After every write of the user's that went through, the answers' file (ADR 0017)."""
        response = await call_next(request)
        if response.status_code < 300 and backup.is_user_write(request.method, request.url.path):
            await run_in_threadpool(backup.rewrite, request.app.state.db_path)
        return response

    page.mount(app)

    @app.get("/api/health", response_model=Health)
    def health(conn: sqlite3.Connection = Depends(get_db)) -> Health:
        """The service is up and the database answers. Returns the API version, how many of the
        app's own tables exist (SQLite's internal ones, such as `sqlite_sequence`, are left out so
        the number matches `schema.sql`), the confined data root (`null` when there is none), and
        the catalog's entries and version. A missing catalog shows as zero entries; a newer
        catalog that fails to load leaves the previous entries and `catalog_version` in place,
        and the failure is only logged."""
        n = conn.execute(
            "SELECT COUNT(*) FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
        ).fetchone()[0]
        entries = conn.execute("SELECT COUNT(*) FROM catalog_entries").fetchone()[0]
        return Health(
            status="ok",
            api_version=__version__,
            schema_tables=n,
            data_root=app.state.data_root,
            catalog_entries=entries,
            catalog_version=catalog_load.loaded_version(conn),
        )

    for routes in (archive, backup, camera_bias, gear, gear_write, night_measures, nights,
                   objects, orbits, folders, planner, previews, projects, research,
                   research_measures, research_orbit, research_overview, research_register,
                   research_report, research_sent,
                   research_statistics, scan,
                   scan_history,
                   selection,
                   selection_preview,
                   selection_starts,
                   services, search, pipeline, review, review_online, sites, site_horizon, sky,
                   sky_objects, dome, planner_body, planner_events, event_helps, planner_globes,
                   solar_projects,
                   statistics,
                   settings,
                   settings_nina, nina_link, notifications, phones, login, night_setup, night_plan,
                   announced, night_events, tonight, sun_card, tower, live, weather,
                   year):  # fmt: skip
        app.include_router(routes.router)
    page.mount_fallback(app)  # last: `page.mount_fallback` says why
    return app
