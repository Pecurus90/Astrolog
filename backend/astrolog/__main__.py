"""`python -m astrolog`. NAS: `ASTROLOG_HOST=0.0.0.0`, `ASTROLOG_HOSTS=nas.local,...`,
`ASTROLOG_SCAN_EVERY_MIN=60`; no token (ADR 0002). `ASTROLOG_HOST=127.0.0.1`: this PC alone."""

import multiprocessing
import os
import sys

import uvicorn
from uvicorn.config import STARTUP_FAILURE

from .api.app import create_app
from .db.paths import data_dir, db_path, log_dir
from .log import setup_logging
from .startup import (
    DEFAULT_PORT,
    LOCAL_HOSTS,
    AlreadyRunningError,
    desktop_sockets,
    single_instance,
    token_for,
)
from .weather.forecast import REFRESH_EVERY_S


def main() -> None:
    """Starts the app: logging, one instance per data folder, access token, then the web server."""
    multiprocessing.freeze_support()  # PyInstaller sidecar (ADR 0004): a spawned worker stops here
    setup_logging(log_dir())
    try:
        _held = single_instance(data_dir())  # kept open: the lock lives with it
    except AlreadyRunningError:
        sys.exit("AstroLog e' gia' aperto.")
    host = os.environ.get("ASTROLOG_HOST")  # not set: the desktop, open to the plugin (ADR 0055)
    port = int(os.environ.get("ASTROLOG_PORT", DEFAULT_PORT))
    every_min = os.environ.get("ASTROLOG_SCAN_EVERY_MIN")
    hosts = [h.strip() for h in os.environ.get("ASTROLOG_HOSTS", "").split(",") if h.strip()]
    listening, proxy_port = None, None  # the NAS: uvicorn binds, and a proxy needs no port apart
    try:
        if host is None or host in LOCAL_HOSTS:
            listening, proxy_port = desktop_sockets(host, port)
    except OSError:
        sys.exit(f"La porta {port} e' occupata da un altro programma.")
    token = token_for(host or LOCAL_HOSTS[0], data_dir())
    app = create_app(
        db_path(),
        scan_every_s=float(every_min) * 60 if every_min else None,
        weather_every_s=REFRESH_EVERY_S,
        hosts=hosts,
        token=token,
        port=port,
        alone=host in LOCAL_HOSTS,
        proxy_port=proxy_port,
    )
    server = uvicorn.Server(
        uvicorn.Config(app, host=host or LOCAL_HOSTS[0], port=port, log_config=None)
    )
    try:
        server.run(sockets=listening)
    except KeyboardInterrupt:  # Ctrl+C is the usual way out
        return
    if not server.started:  # as `uvicorn.run`: a start that failed is not a clean end
        sys.exit(STARTUP_FAILURE)


if __name__ == "__main__":
    main()
