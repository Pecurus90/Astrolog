"""The Moon and the planets by name, in the app's languages (step 41.3): the name an object born
from the ephemeris shows, and a header name that means a body."""

# One row per body of `ephemeris.in_field.FIELD_BODIES`, one column per `config.LANGUAGES`.
NAMES: dict[str, dict[str, str]] = {
    "moon": {"it": "Luna", "en": "Moon"},
    "mercury": {"it": "Mercurio", "en": "Mercury"},
    "venus": {"it": "Venere", "en": "Venus"},
    "mars": {"it": "Marte", "en": "Mars"},
    "jupiter": {"it": "Giove", "en": "Jupiter"},
    "saturn": {"it": "Saturno", "en": "Saturn"},
    "uranus": {"it": "Urano", "en": "Uranus"},
    "neptune": {"it": "Nettuno", "en": "Neptune"},
}
_BY_NAME = {name.casefold(): body for body, names in NAMES.items() for name in names.values()}

# A built-in catalogue of eight, without rows in `catalog_entries`: the key never changes with
# the language, the name does (`spine.body_names`).
BODY_SLUG = "body:"


def slug_of(body: str) -> str:
    return BODY_SLUG + body


def body_of_slug(slug: str | None) -> str | None:
    return slug.removeprefix(BODY_SLUG) if slug and slug.startswith(BODY_SLUG) else None


def is_body_slug(slug: str | None) -> bool:
    """One of the eight: an answer naming another `body:` points at nothing."""
    return body_of_slug(slug) in NAMES


def name_in(body: str, language: str) -> str:
    return NAMES[body][language]


def body_named(written: str | None) -> str | None:
    """The whole name only: `Saturn Nebula` is NGC 7009, not Saturn."""
    return _BY_NAME.get((written or "").strip().casefold())
