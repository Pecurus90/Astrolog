"""What the notifications say, in the app's language: a phone shows them with the app closed, so
the words leave from here already written."""

import datetime as dt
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
        "copy_failed": ("copia dei frame fallita", "I frame restano sul PC di N.I.N.A. {reason}"),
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
        "copy_failed": ("copying the frames failed", "They are still on the N.I.N.A. PC. {reason}"),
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
# The app's own alerts by kind: title and text.
_APP = {
    "it": {
        "scan": ("Scansione finita", "{frames} {to_confirm}"),
        "scan_failed": ("Scansione interrotta", "Non si legge fino in fondo: {folder}"),
        "folder": ("Cartella irraggiungibile", "{folder}"),
        "lost": ("Frame mai trovati", "{frames} la notte del {day} e la scansione non li trova."),
        "night": ("Stanotte \u00e8 buona", "Trasparenza {clarity} su 100. {resume}"),
        "worsened": (
            "Stanotte \u00e8 peggiorata",
            "La trasparenza scende da {before} a {clarity} su 100.",
        ),
        "goal": ("{name}: obiettivo raggiunto", "{hours} h riprese."),
        "season": ("Cominciano i mesi buoni", "Da questo mese: {names}."),
        "backup": (
            "Backup fallito",
            "Le tue risposte non si scrivono nel file di riserva.",
        ),
        "key": (
            "Chiave rifiutata: {service}",
            "Il servizio non accetta pi\u00f9 la tua chiave: controllala nelle Impostazioni.",
        ),
        "disk": ("Disco quasi pieno", "Sul disco di AstroLog restano {free} GB."),
        "neo": ("{new}", "Da riprendere stanotte{names}."),
        "comet": ("{new}", "Da riprendere stanotte{names}."),
        "supernova": ("{new}", "Da riprendere stanotte{names}."),
        "campaign": ("{new}", "Da riprendere stanotte{names}."),
        "tonight": ("{counts} stanotte", "Il primo dell'elenco: {name}, alle {hour}."),
        "followed": ("{name} classificata", "\u00c8 di tipo {type}."),
        "ended": ("Campagna finita: {name}", "L'AAVSO non la chiede pi\u00f9."),
        "measures": ("Le tue misure", "L'MPC risponde: {counts}."),
        "mpec": ("MPEC {number}", "{what}"),
    },
    "en": {
        "scan": ("Scan finished", "{frames} {to_confirm}"),
        "scan_failed": ("Scan interrupted", "It cannot be read to the end: {folder}"),
        "folder": ("Folder unreachable", "{folder}"),
        "lost": ("Frames never found", "{frames} on the night of {day}, and the scan has none."),
        "night": ("Tonight is good", "Transparency {clarity} out of 100. {resume}"),
        "worsened": (
            "Tonight got worse",
            "Transparency falls from {before} to {clarity} out of 100.",
        ),
        "goal": ("{name}: goal reached", "{hours} h shot."),
        "season": ("The good months begin", "From this month: {names}."),
        "backup": ("Backup failed", "Your answers are not being written to the backup file."),
        "key": (
            "Key refused: {service}",
            "The service no longer accepts your key: check it in Settings.",
        ),
        "disk": ("Disk almost full", "{free} GB left on AstroLog's disk."),
        "neo": ("{new}", "To shoot tonight{names}."),
        "comet": ("{new}", "To shoot tonight{names}."),
        "supernova": ("{new}", "To shoot tonight{names}."),
        "campaign": ("{new}", "To shoot tonight{names}."),
        "tonight": ("{counts} tonight", "The first of the list: {name}, at {hour}."),
        "followed": ("{name} classified", "It is of type {type}."),
        "ended": ("Campaign over: {name}", "The AAVSO no longer asks for it."),
        "measures": ("Your measures", "The MPC answers: {counts}."),
        "mpec": ("MPEC {number}", "{what}"),
    },
}
# The counts in them, one and many.
_APP_COUNTS = {
    "it": {
        "new": ("1 frame nuovo.", "{n} frame nuovi."),
        "asks": ("1 domanda in Da confermare.", "{n} domande in Da confermare."),
        "lost": ("N.I.N.A. ne ha annunciato 1", "N.I.N.A. ne ha annunciati {n}"),
        "neo": ("Un NEO nuovo da confermare", "{n} NEO nuovi da confermare"),
        "comet": ("Una cometa nuova", "{n} comete nuove"),
        "supernova": ("Una supernova nuova", "{n} supernove nuove"),
        "campaign": ("Una campagna AAVSO nuova", "{n} campagne AAVSO nuove"),
        "transito": ("1 transito", "{n} transiti"),
        "minimo": ("1 minimo", "{n} minimi"),
        "confirmed": ("1 confermata", "{n} confermate"),
        "rejected": ("1 rifiutata", "{n} rifiutate"),
    },
    "en": {
        "new": ("1 new frame.", "{n} new frames."),
        "asks": ("1 question to confirm.", "{n} questions to confirm."),
        "lost": ("N.I.N.A. announced 1", "N.I.N.A. announced {n}"),
        "neo": ("A new NEO to confirm", "{n} new NEOs to confirm"),
        "comet": ("A new comet", "{n} new comets"),
        "supernova": ("A new supernova", "{n} new supernovae"),
        "campaign": ("A new AAVSO campaign", "{n} new AAVSO campaigns"),
        "transito": ("1 transit", "{n} transits"),
        "minimo": ("1 minimum", "{n} minima"),
        "confirmed": ("1 confirmed", "{n} confirmed"),
        "rejected": ("1 rejected", "{n} rejected"),
    },
}
# The alerts of who is new in the Ricerca.
_NEW = frozenset({"neo", "comet", "supernova", "campaign"})
# How many of them are named.
_NAMED_MOST = 3  # [T]
# The smaller parts of them.
_APP_PIECES = {
    "it": {
        "resume": "Da riprendere: {project}.",
        "mag": "mag {mag}",
        "more": "+{n}",
        "and": " e ",
        "mine": "Ci sono le tue misure: {name}.",
        "measured": "Un oggetto che hai misurato: {name}.",
    },
    "en": {
        "resume": "To resume: {project}.",
        "mag": "mag {mag}",
        "more": "+{n}",
        "and": " and ",
        "mine": "Your measures are in it: {name}.",
        "measured": "An object you measured: {name}.",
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


def app(language: str, kind: str, said: Mapping[str, Any]) -> tuple[str, str]:
    """Title and text of an alert of the app's own (`app_alerts`)."""
    if kind not in _APP[language]:  # written down and never told
        return "", ""
    title, body = _APP[language][kind]
    values = {**said, **_app_parts(language, kind, said)}
    return title.format_map(values), body.format_map(values).strip()


def _app_parts(language: str, kind: str, said: Mapping[str, Any]) -> dict[str, str]:
    """The parts of those texts that are more than a value."""
    if kind == "scan":
        asks = said["asks"]
        return {
            "frames": _count(language, "new", said["new"]),
            "to_confirm": _count(language, "asks", asks) if asks else "",
        }
    if kind == "lost":
        night = dt.date.fromisoformat(said["night"])
        return {"frames": _count(language, "lost", said["frames"]), "day": f"{night:%d/%m}"}
    if kind == "night":
        resume = _APP_PIECES[language]["resume"]
        return {"resume": resume.format(project=said["project"]) if said["project"] else ""}
    if kind == "goal":
        return {"hours": _decimal(language, said["done_s"] / SECONDS_PER_HOUR)}
    if kind == "season":
        return {"names": ", ".join(said["names"])}
    if kind == "disk":
        return {"free": _decimal(language, said["free_gb"])}
    if kind in _NEW:
        return _new_parts(language, kind, said)
    return _said_parts(language, kind, said)


def _new_parts(language: str, kind: str, said: Mapping[str, Any]) -> dict[str, str]:
    """How many are new, and the first of them each with its magnitude; a NEO still to confirm has
    no name."""
    pieces, listed = _APP_PIECES[language], said["objects"]
    shown = []
    for mag, name in listed[:_NAMED_MOST]:
        bright = pieces["mag"].format(mag=_decimal(language, mag)) if mag is not None else ""
        shown.append(" ".join(x for x in ("" if kind == "neo" else name, bright) if x))
    if len(listed) > len(shown):
        shown.append(pieces["more"].format(n=len(listed) - len(shown)))
    names = "; ".join(x for x in shown if x)
    return {
        "new": _count(language, kind, len(listed)),
        "names": f": {names}" if names else "",
    }


def _said_parts(language: str, kind: str, said: Mapping[str, Any]) -> dict[str, str]:
    """The parts of the evening's summary and of what the agencies say."""
    if kind == "tonight":
        counts = [_count(language, k, said[k]) for k in ("transito", "minimo") if said[k]]
        joined = _APP_PIECES[language]["and"].join(counts)
        return {"counts": joined, "hour": f"{said['at']:%H:%M}"}
    if kind == "measures":
        counts = [_count(language, k, said[k]) for k in ("confirmed", "rejected") if said[k]]
        return {"counts": ", ".join(counts)}
    if kind == "mpec":
        what = _APP_PIECES[language]["mine" if said["mine"] else "measured"]
        return {"what": what.format(name=said["name"])}
    return {}


def _count(language: str, what: str, n: int) -> str:
    """A count with its word, one or many."""
    one, many = _APP_COUNTS[language][what]
    return one if n == 1 else many.format(n=n)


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
    if kind == "copy_failed":
        return {"reason": said["reason"] or ""}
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
