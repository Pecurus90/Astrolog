"""What the notifications say, in the app's language: a phone shows them with the app closed, so
the words leave from here already written."""

from collections.abc import Mapping
from typing import Any

from ..units import SECONDS_PER_HOUR

# The try sent from Impostazioni: title and text.
_TRIAL = {
    "it": ("Prova di AstroLog", "Su questo dispositivo le notifiche arrivano."),
    "en": ("AstroLog test", "Notifications reach this device."),
}
# N.I.N.A.'s alerts by `nina_alerts.Kind`: title, after the setup's name, and text.
_NINA = {
    "it": {
        "started": ("sequenza avviata", "{objects}"),
        "complete": ("sequenza completata", "{total}"),
        "stopped": ("sequenza fermata prima della fine", "{how}{total}"),
        "guide": ("guida persa", "La stella di guida non si ritrova da pi\u00f9 di un minuto."),
        "error": ("{what}", "{reason}"),
        "unsafe": ("condizioni non sicure", "Lo dice il sensore di sicurezza."),
        "safe": ("condizioni di nuovo sicure", ""),
        "roof_broken": ("tetto in errore", ""),
        "roof_shut": ("tetto chiuso durante la ripresa", ""),
        "roof_open": ("tetto aperto con condizioni non sicure", ""),
        "not_started": ("la sequenza non \u00e8 partita", "Nel piano cominciava alle {time}."),
        "offline": ("fuori linea", "Nessuna notizia da {minutes} minuti, a sequenza avviata."),
        "network": (
            "N.I.N.A. fuori linea",
            "Nessun setup risponde da {minutes} minuti: guarda la rete.",
        ),
        "no_frames": (
            "nessun frame in arrivo",
            "N.I.N.A. risponde, ma non arriva un frame da {minutes} minuti.",
        ),
        "disk": (
            "disco quasi pieno",
            "Restano {free_gb} GB: non bastano per i frame ancora in piano.",
        ),
        "untidy": ("fine notte non in ordine", "{left}"),
    },
    "en": {
        "started": ("sequence started", "{objects}"),
        "complete": ("sequence completed", "{total}"),
        "stopped": ("sequence stopped before its end", "{how}{total}"),
        "guide": ("guiding lost", "The guide star has been missing for over a minute."),
        "error": ("{what}", "{reason}"),
        "unsafe": ("conditions not safe", "The safety monitor says so."),
        "safe": ("conditions safe again", ""),
        "roof_broken": ("roof in error", ""),
        "roof_shut": ("roof closed while shooting", ""),
        "roof_open": ("roof open with conditions not safe", ""),
        "not_started": ("the sequence did not start", "The plan began at {time}."),
        "offline": ("offline", "No news for {minutes} minutes, with the sequence started."),
        "network": (
            "N.I.N.A. offline",
            "No setup has answered for {minutes} minutes: check the network.",
        ),
        "no_frames": (
            "no frames coming",
            "N.I.N.A. answers, but no frame has come for {minutes} minutes.",
        ),
        "disk": (
            "disk almost full",
            "{free_gb} GB left: not enough for the frames still planned.",
        ),
        "untidy": ("the night did not end in order", "{left}"),
    },
}
# The pieces the texts are made of.
_PIECES = {
    "it": {
        "objects": "In programma: {names}.",
        "frame": "1 frame",
        "frames": "{n} frame",
        "none": "Nessun frame",
        "hours": "{h} h",
        "error": "1 errore",
        "errors": "{n} errori",
        "closed": "N.I.N.A. \u00e8 stato chiuso. ",
        "fell": "N.I.N.A. \u00e8 ripartito senza la sequenza. ",
        "unplugged": "scollegato: {device}",
        "failed": "istruzione fallita: {instruction}",
        "trouble": "errore",
        "code": "Codice del plugin: {code}.",
        "mount": "Montatura non parcheggiata.",
        "roof": "Tetto aperto.",
    },
    "en": {
        "objects": "Planned: {names}.",
        "frame": "1 frame",
        "frames": "{n} frames",
        "none": "No frames",
        "hours": "{h} h",
        "error": "1 error",
        "errors": "{n} errors",
        "closed": "N.I.N.A. was closed. ",
        "fell": "N.I.N.A. started again without the sequence. ",
        "unplugged": "disconnected: {device}",
        "failed": "instruction failed: {instruction}",
        "trouble": "error",
        "code": "Plugin code: {code}.",
        "mount": "Mount not parked.",
        "roof": "Roof open.",
    },
}
# The devices as the plugin names them; an unknown one stays as it is written.
_DEVICES = {
    "it": {
        "ruota": "ruota portafiltri",
        "pannello": "pannello flat",
        "sicurezza": "sensore di sicurezza",
        "meteo": "stazione meteo",
    },
    "en": {
        "montatura": "mount",
        "ruota": "filter wheel",
        "focheggiatore": "focuser",
        "guida": "guider",
        "rotatore": "rotator",
        "tetto": "roof",
        "pannello": "flat panel",
        "sicurezza": "safety monitor",
        "meteo": "weather station",
    },
}


def short(text: str, most: int) -> str:
    """The text, cut with an ellipsis past `most` characters."""
    return text if len(text) <= most else text[: most - 1] + "\u2026"


def trial(language: str) -> tuple[str, str]:
    """Title and text of the try."""
    return _TRIAL[language]


def nina(language: str, kind: str, said: Mapping[str, Any]) -> tuple[str, str]:
    """Title, without the setup's name, and text of an alert of N.I.N.A."""
    title, body = _NINA[language][kind]
    values = {**said, **_made(language, kind, said)}
    return title.format_map(values), body.format_map(values).strip()


def _made(language: str, kind: str, said: Mapping[str, Any]) -> dict[str, str]:
    """The parts of a text that are more than a value."""
    pieces = _PIECES[language]
    if kind == "started":
        names = ", ".join(said["objects"])
        return {"objects": pieces["objects"].format(names=names) if names else ""}
    if kind == "complete":
        return {"total": _total(language, said)}
    if kind == "stopped":
        return {"total": _total(language, said), "how": pieces[said["how"]] if said["how"] else ""}
    if kind == "error":
        return _error(language, said)
    if kind == "disk":
        return {"free_gb": _decimal(language, said["free_gb"])}
    if kind == "untidy":
        return {"left": " ".join(pieces[k] for k in ("mount", "roof") if said[k])}
    return {}


def _total(language: str, said: Mapping[str, Any]) -> str:
    """The night in a line: frames, hours of exposure, errors if any."""
    pieces, n, errors = _PIECES[language], said["frames"], said["errors"]
    if n == 0:
        parts = [pieces["none"]]
    else:
        parts = [pieces["frame"] if n == 1 else pieces["frames"].format(n=n)]
        parts.append(
            pieces["hours"].format(h=_decimal(language, said["exposure_s"] / SECONDS_PER_HOUR))
        )
    if errors:
        parts.append(pieces["error"] if errors == 1 else pieces["errors"].format(n=errors))
    return ", ".join(parts) + "."


def _error(language: str, said: Mapping[str, Any]) -> dict[str, str]:
    """What failed, and why in N.I.N.A.'s own words."""
    pieces, device = _PIECES[language], said["device"]
    if device:
        what = pieces["unplugged"].format(device=_DEVICES[language].get(device, device))
    elif said["instruction"]:
        what = pieces["failed"].format(instruction=said["instruction"])
    else:
        what = pieces["trouble"]
    named = device or said["instruction"] or not said["code"]
    return {
        "what": what,
        "reason": said["reason"] or ("" if named else pieces["code"].format(code=said["code"])),
    }


def _decimal(language: str, value: float) -> str:
    """One decimal, with the language's sign."""
    written = f"{value:.1f}"
    return written.replace(".", ",") if language == "it" else written
