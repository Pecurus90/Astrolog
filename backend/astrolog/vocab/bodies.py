"""The Moon and the planets by name, in the app's languages (step 41.3): the name an object born
from the ephemeris shows, and a header name that means a body."""

from .moving import designation_of, written_as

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
# Body key by any of its names, casefolded.
_BY_NAME = {name.casefold(): body for body, names in NAMES.items() for name in names.values()}

# A built-in catalogue of eight, without rows in `catalog_entries`: the key never changes with
# the language, the name does (`spine.body_names`).
BODY_SLUG = "body:"


def slug_of(body: str) -> str:
    """Object key of the Moon or a planet: `body:` and the body."""
    return BODY_SLUG + body


def body_of_slug(slug: str | None) -> str | None:
    """The body of a `body:` key; None for any other key."""
    return slug.removeprefix(BODY_SLUG) if slug and slug.startswith(BODY_SLUG) else None


def is_body_slug(slug: str | None) -> bool:
    """One of the eight: an answer naming another `body:` points at nothing."""
    return body_of_slug(slug) in NAMES


# A comet or an asteroid (step 41.4): its MPC designation is the key. Its name is the MPC's, in
# every language, once the orbits are downloaded; until then the one the files write.
MINOR_SLUG = "minor:"


def minor_slug(designation: str) -> str:
    """Object key of a comet or asteroid: `minor:` and its MPC designation."""
    return MINOR_SLUG + designation


def key_of(name: str) -> str:
    """The key an object's written name leads to: a comet's spellings are one, with the orbits or
    without (#186); any other name is its own key."""
    designation = designation_of(name)
    return minor_slug(designation) if designation else name


def minor_of_slug(slug: str | None) -> str | None:
    """The MPC designation of a `minor:` key; None for any other key."""
    return slug.removeprefix(MINOR_SLUG) if slug and slug.startswith(MINOR_SLUG) else None


def minor_named(slug: str | None, written: str | None) -> str | None:
    """The name a `minor:` key goes by with no orbits: the written one if it says that body, else
    the designation. None for any other key."""
    designation = minor_of_slug(slug)
    if not designation:
        return None
    return written if designation_of(written) == designation else written_as(designation)


# An object the user added from Sesame's answer (step 41.5): the key of `added_objects` follows.
ADDED_SLUG = "added:"


def added_slug(key: str) -> str:
    """Object key of an object the user added from Sesame: `added:` and its key."""
    return ADDED_SLUG + key


def added_of_slug(slug: str | None) -> str | None:
    """The `added_objects` key of an `added:` key; None for any other key."""
    return slug.removeprefix(ADDED_SLUG) if slug and slug.startswith(ADDED_SLUG) else None


def is_builtin_slug(slug: str | None) -> bool:
    """A key of the app's own, without rows in `catalog_entries`: a body, a minor body, an added
    object."""
    return is_body_slug(slug) or bool(minor_of_slug(slug)) or bool(added_of_slug(slug))


def moves(slug: str | None) -> bool:
    """A body or a comet: no fixed project yet (planner.md, Sistema solare); an added object
    stays put."""
    return is_builtin_slug(slug) and added_of_slug(slug) is None


def name_in(body: str, language: str) -> str:
    """A body's name in one of the app's languages."""
    return NAMES[body][language]


def body_named(written: str | None) -> str | None:
    """The whole name only: `Saturn Nebula` is NGC 7009, not Saturn."""
    return _BY_NAME.get((written or "").strip().casefold())
