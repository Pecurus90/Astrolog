"""What the notifications say, in the app's language: a phone shows them with the app closed, so
the words leave from here already written."""

# The try sent from Impostazioni: title and text.
_TRIAL = {
    "it": ("Prova di AstroLog", "Su questo dispositivo le notifiche arrivano."),
    "en": ("AstroLog test", "Notifications reach this device."),
}


def trial(language: str) -> tuple[str, str]:
    """Title and text of the try."""
    return _TRIAL[language]
