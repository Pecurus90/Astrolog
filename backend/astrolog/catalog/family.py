"""What kind of thing an entry is, by family: the Archive filters by it, the low-object rule
weighs a star against an extended object by it (ADR 0039). One home for both."""

from enum import StrEnum


class Family(StrEnum):
    """What kind of thing, by family (archivio.md): the catalog's code is too fine to choose by."""

    GALAXY = "galaxy"
    NEBULA = "nebula"
    CLUSTER = "cluster"
    STAR = "star"
    OTHER = "other"
    UNKNOWN = "unknown"  # the catalog does not know the row


# The catalog's codes (schema.sql, catalog_entries.type_code); one missing here reads "other".
TYPE_FAMILY: dict[str, Family] = {
    **dict.fromkeys(("GALAXY", "GALAXY_PAIR", "GALAXY_GROUP", "GALAXY_CLUSTER"), Family.GALAXY),
    **dict.fromkeys(
        (
            "NEBULA",
            "DARK_NEBULA",
            "EMISSION_NEBULA",
            "REFLECTION_NEBULA",
            "PLANETARY_NEBULA",
            "HII_REGION",
            "SUPERNOVA_REMNANT",
            "CLUSTER_NEBULA",
        ),
        Family.NEBULA,
    ),  # fmt: skip
    **dict.fromkeys(("OPEN_CLUSTER", "GLOBULAR_CLUSTER", "STAR_CLUSTER"), Family.CLUSTER),
    **dict.fromkeys(("STAR", "DOUBLE_STAR", "NOVA_WR"), Family.STAR),
}


def second_family_sql(column: str) -> str:
    """The other family of a `type_code` column, in SQL: a cluster with its nebula is found under
    both (#187); NULL for every other code."""
    return f"(CASE {column} WHEN 'CLUSTER_NEBULA' THEN '{Family.CLUSTER}' END)"


def family_sql(column: str) -> str:
    """The family of a `type_code` column, in SQL; constants only, so no placeholder."""
    cases = "".join(
        f" WHEN {column} IN ({', '.join(repr(c) for c, f in TYPE_FAMILY.items() if f == fam)})"
        f" THEN '{fam}'"
        for fam in dict.fromkeys(TYPE_FAMILY.values())
    )
    return f"(CASE WHEN {column} IS NULL THEN '{Family.UNKNOWN}'{cases} ELSE '{Family.OTHER}' END)"
