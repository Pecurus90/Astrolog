"""Each section arrives ready for the screen, because the frontend only formats. The sky candidates
are written by identify, since the catalog cone is costly; the rest is composed here."""

import json
import sqlite3
from dataclasses import asdict
from typing import Any, Final

from ..place import by_distance, distance_km
from ..site_of import coordinates_answers, known_sites, site_at
from ..spine import coordinates as places
from ..spine import (
    counts,
    filters_used,
    frame_proofs,
    gear,
    object_answer,
    online_names,
    rigs,
    undated,
    unnamed,
)
from ..spine import objects as obj
from ..spine.group import GroupReason
from ..spine.identify_decide import DOUBT, IdentityMethod
from .models_review import (
    BandOut,
    CardOnline,
    FilterCandidate,
    ObjectAnswer,
    ObjectCandidate,
    ObjectCard,
    OnlineFound,
    RigChoice,
)
from .models_review_groups import (
    FrameRig,
    SiteCandidate,
    Subject,
    UnclearCoordinates,
    UndatedFolder,
    UnnamedGroup,
)

# The head of a card's key says which kind of group it is: one answer, two writers.
OBJECT_KEY: Final = "object:"
FRAMES_KEY: Final = unnamed.FRAMES_KEY  # Key head of a group of frames without an object.


def bands_by_filter(conn: sqlite3.Connection) -> dict[int, list[BandOut]]:
    """Each filter's declared bands with their widths, by filter id: the asked and the chosen."""
    bands: dict[int, list[BandOut]] = {}
    for b in conn.execute("SELECT filter_id, band, width_nm FROM filter_bands ORDER BY band"):
        bands.setdefault(b["filter_id"], []).append(BandOut(band=b["band"], width_nm=b["width_nm"]))
    return bands


def filter_choices(conn: sqlite3.Connection) -> list[FilterCandidate]:
    """Filters with a known band, minus the "no filter" row, which is another answer. One home for
    the dropdowns and for the writer: Apply does not accept a filter the dropdown does not offer."""
    bands = bands_by_filter(conn)
    rows = conn.execute(
        "SELECT id, name, passband, is_none FROM filters x ORDER BY "  # noqa: S608 - our order
        + filters_used.order_by("x")
    )
    return [
        FilterCandidate(
            id=r["id"], name=r["name"], passband=r["passband"], bands=bands.get(r["id"], [])
        )
        for r in rows
        if gear.filter_target(r)
    ]


def optics_choices(conn: sqlite3.Connection) -> list[str]:
    """A name that is not here can be written too, and the piece comes into being."""
    rows = conn.execute(
        "SELECT name FROM instruments WHERE kind = 'optics' ORDER BY name COLLATE NOCASE"
    )
    return [r["name"] for r in rows]


# copies included: the dropdown asks who is used, not the hours; the triggers keep it (#16)
USED_RIGS = "SELECT rig_id, frames AS n FROM rig_frames WHERE frames > 0"


def rig_choices(conn: sqlite3.Connection) -> list[RigChoice]:
    """A rig without a camera does not answer the question; one with no frame left is the residue
    of an answer that moved them. One home for the dropdown and the writer, like the filters."""
    used = {r["rig_id"]: r["n"] for r in conn.execute(USED_RIGS)}
    names = rigs.rig_names(conn)
    rows = [(key, r) for key, r in rigs.rigs_with_keys(conn) if r["camera"] and r["id"] in used]
    rows.sort(key=lambda kr: (-used[kr[1]["id"]], kr[1]["id"]))
    return [
        RigChoice(
            id=r["id"],
            name=names.get(key),
            optics=r["optics"],
            camera=r["camera"],
            focal_mm=r["focal_mm"],
        )
        for key, r in rows
    ]


def unclear_coordinates(conn: sqlite3.Connection) -> list[UnclearCoordinates]:
    """The nearest declared site first, almost always the right answer. Distances are recomputed on
    read: three multiplications, while a stored state would go stale at the first new site."""
    spots = places.unclear_coordinates(conn, GroupReason.SITE_UNCLEAR)
    if not spots:
        return []
    home, sites = known_sites(conn)
    out: list[UnclearCoordinates] = []
    for spot in spots:
        # sorted before building the models, which round the distance (`place.by_distance`)
        nearest = [
            SiteCandidate(id=s.id, name=s.name, distance_km=km)
            for km, s in by_distance(spot["latitude"], spot["longitude"], sites)
        ]
        out.append(
            UnclearCoordinates(
                **spot,
                # without a home site there is no distance: zero would say "you are home"
                distance_km=distance_km(
                    spot["latitude"], spot["longitude"], home.latitude, home.longitude
                )
                if home
                else None,
                candidates=nearest,
            )
        )
    out.sort(key=lambda n: -n.frames)
    return out


# The answer "none of these" of an object card whose frames were all put out of the object.
NONE_ANSWER = ObjectAnswer(kind="none", value=None, name=None)


def asks(card: ObjectCard) -> bool:
    """No answer yet, on a group or a doubt: what the sky or the catalog settled is not asked, a
    catalog name without a sky included (ADR 0014, S4)."""
    return card.answer is None and (card.group is not None or card.confidence == DOUBT)


def objects(conn: sqlite3.Connection) -> tuple[list[ObjectCard], list[ObjectCard]]:
    """`(open, settled)`: open asks, has something to click or an answer; questions first, so the
    work shows. Settled: found objects the app knows, with nothing to click."""
    candidates = _candidates(conn)
    out = _with_online(conn, _found_cards(conn, candidates)) + _group_cards(conn, candidates)
    out.sort(key=lambda c: (not asks(c), c.confidence != DOUBT, -c.frames, c.name or c.key))
    open_cards: list[ObjectCard] = []
    settled: list[ObjectCard] = []
    for c in out:
        (open_cards if asks(c) or c.answer or c.candidates else settled).append(c)
    return open_cards, settled


def _found_cards(
    conn: sqlite3.Connection, candidates: dict[str, list[ObjectCandidate]]
) -> list[ObjectCard]:
    """The archive's objects, joined by their key with the frames put out under it; then the keys
    whose frames are all out, which have no object row any more."""
    put_out = object_answer.out_of_archive(conn)
    linked_out = object_answer.linked_out(conn)
    common = _common_names(conn)
    proofs = frame_proofs.of_objects(conn)
    waiting = frame_proofs.waiting_for_sky(conn)
    out: list[ObjectCard] = []
    for row in obj.listing(conn):
        object_key = obj.stable_key(row)
        extra = put_out.pop(object_key, None)
        # every frame answered "not an object", the ones still waiting for `identify` included
        all_out = row["frames"] and linked_out.get(row["id"]) == row["frames"]
        seen = proofs.get(row["id"], frame_proofs.Proofs())
        out.append(
            ObjectCard(
                key=OBJECT_KEY + object_key,
                name=obj.display_name(row),
                slug=row["catalog_slug"],
                common_name=common.get(row["catalog_slug"]),
                method=row["identity_method"],
                confidence=row["identity_confidence"],
                searched=row["id"] not in waiting,
                nights=seen.nights,
                rigs=[FrameRig(**asdict(r)) for r in seen.rigs],
                group=None,
                frames=row["frames"] + (extra.frames if extra else 0),
                integration_s=row["integration_s"] + (extra.integration_s if extra else 0.0),
                untimed=row["untimed"] + (extra.untimed if extra else 0),
                candidates=candidates.get(object_key, []),
                answer=NONE_ANSWER if all_out else None,
            )
        )
    for object_key, totals in put_out.items():
        out.append(
            ObjectCard(
                key=OBJECT_KEY + object_key,
                name=totals.name or object_key,
                slug=object_key if totals.name else None,
                common_name=common.get(object_key),  # a key with no entry is never a slug
                method=None,
                confidence=None,
                searched=True,  # put out by an answer: nothing is asked of the sky
                nights=[],
                rigs=[],
                group=None,
                frames=totals.frames,
                integration_s=totals.integration_s,
                untimed=totals.untimed,
                candidates=candidates.get(object_key, []),
                answer=NONE_ANSWER,
            )
        )
    return out


def asks_online(card: ObjectCard) -> bool:
    """The card of a name the catalog lacks, with no sky to speak (FREE_NAME_ONLY): only there
    Sesame is offered (ADR 0026)."""
    return (
        asks(card)
        and card.group is None
        and card.slug is None
        and card.method == IdentityMethod.EXACT_NAME
        and not card.candidates
    )


def _with_online(conn: sqlite3.Connection, cards: list[ObjectCard]) -> list[ObjectCard]:
    """What Sesame said at the last click; landed on a catalog entry, that entry is a candidate."""
    said = online_names.read(conn)
    out = []
    for card in cards:
        can_ask = asks_online(card)
        lookup = said.get(online_names.key_of(card.name)) if can_ask and card.name else None
        entry = _entry(conn, lookup.slug) if lookup and lookup.slug else None
        out.append(
            card.model_copy(
                update={
                    "online": CardOnline(can_ask=can_ask, answer=_answer(lookup)),
                    "candidates": [entry] if entry else card.candidates,
                }
            )
        )
    return out


def _answer(lookup: online_names.Lookup | None) -> OnlineFound | None:
    """The online name lookup's answer for a card, or None when never asked."""
    return None if lookup is None else OnlineFound.of(lookup)


def _entry(conn: sqlite3.Connection, slug: str) -> ObjectCandidate | None:
    """A catalog entry found online, as a candidate to click; None if the catalog lost it."""
    row = conn.execute(_ENTRY, (slug,)).fetchone()
    if row is None:
        return None  # a catalog rebuilt since the click: the entry is gone
    return ObjectCandidate(
        slug=slug, name=row[0], common_name=row[1], in_frame=None, type_code=row[2], source="online"
    )


# Names and type of a catalog entry.
_ENTRY = "SELECT name, common_name, type_code FROM catalog_entries WHERE slug = ?"


def _group_cards(
    conn: sqlite3.Connection, candidates: dict[str, list[ObjectCandidate]]
) -> list[ObjectCard]:
    """Frames with no name and no sky: the sky has nothing to click there, the file name may."""
    return [
        ObjectCard(
            key=FRAMES_KEY + g.key,
            name=None,
            slug=None,
            common_name=None,
            method=None,
            confidence=None,
            searched=True,  # a group is asked only once the sky has looked (`unnamed._BY_GROUP`)
            nights=[],  # the group carries its night, camera and telescope
            rigs=[],
            group=UnnamedGroup(**asdict(g)),
            frames=g.frames,
            integration_s=g.integration_s,
            untimed=g.untimed,
            candidates=candidates.get(FRAMES_KEY + g.key, []),
            answer=None if g.answer is None else ObjectAnswer(**asdict(g.answer)),
        )
        for g in unnamed.by_group(conn)
    ]


# module level: mutmut upper-cases SQL in functions, and SQLite ignores case

_FRAMES = "frames f"  # Default source of `subjects_by`: the frames table.
_BY_OWNER = " GROUP BY owner, f.object_id"  # Frame counts per owner and object.


def subjects_by(
    conn: sqlite3.Connection,
    owner: str,
    where: str,
    args: tuple[Any, ...],
    *,
    source: str = _FRAMES,
) -> dict[Any, list[Subject]]:
    """The objects in the field per `owner` (a column of `frames f` or of `source`), the most taken
    first: the same names and order as the other groups' subjects (`objects.subjects`)."""
    groups: dict[Any, dict[str, Any]] = {}
    for key, object_id, n in conn.execute(
        f"SELECT {owner} AS owner, f.object_id, COUNT(*) AS n FROM {source}"  # noqa: S608
        f" WHERE {counts.COUNTED} AND f.object_id IS NOT NULL {where}" + _BY_OWNER,
        args,
    ):
        obj.count_subject(groups.setdefault(key, {}), object_id, n)
    obj.subjects(conn, groups.values())
    return {k: [Subject(**s) for s in g["subjects"]["found"]] for k, g in groups.items()}


# Each frame with the index of its folder on the page: one query for every folder's proofs.
_OF_FOLDER = """frames f JOIN (SELECT json_extract(value, '$[0]') AS frame_id,
  json_extract(value, '$[1]') AS folder FROM json_each(?)) u ON u.frame_id = f.id"""


def undated_folders(conn: sqlite3.Connection) -> list[UndatedFolder]:
    """The proofs of every folder read together: one query each, never one per folder."""
    rows = undated.by_folder(conn)
    if not rows:
        return []
    known = known_sites(conn)
    said = coordinates_answers(conn)
    owners = (json.dumps([[f, i] for i, g in enumerate(rows) for f in g["frame_ids"]]),)
    proofs = frame_proofs.of(conn, "u.folder", source=_OF_FOLDER, args=owners)
    subjects = subjects_by(conn, "u.folder", "", owners, source=_OF_FOLDER)
    by_rig = undated.nights_by_rig(conn, set().union(*(g["rig_ids"] for g in rows)))
    out = []
    for i, g in enumerate(rows):
        seen = proofs.get(i)
        found = site_at(conn, g["site_lat"], g["site_lon"], known, said)
        out.append(
            UndatedFolder(
                key=g["key"],
                frames=g["frames"],
                integration_s=g["integration_s"],
                untimed=g["untimed"],
                site=found[0].name if isinstance(found, tuple) else None,
                file_nights=g["file_nights"],
                rig_nights=undated.nights_of(by_rig, g["rig_ids"]),
                subjects=subjects.get(i, []),
                rigs=[FrameRig(**asdict(r)) for r in seen.rigs] if seen else [],
                answer=g["answer"],
            )
        )
    return out


def _common_names(conn: sqlite3.Connection) -> dict[str, str]:
    """Only the slugs the archive uses: the catalog has twenty thousand entries."""
    return {
        r["slug"]: r["common_name"]
        for r in conn.execute(
            "SELECT e.slug, e.common_name FROM catalog_entries e WHERE e.common_name IS NOT NULL"
            " AND e.slug IN (SELECT catalog_slug FROM objects WHERE catalog_slug IS NOT NULL"
            "  UNION SELECT slug FROM object_candidates)"
        )
    }


# The written candidate objects of every object key, in rank order.
_CANDIDATES = (
    "SELECT c.object_key, c.slug, c.name, c.common_name, c.in_frame, e.type_code, c.source"
    " FROM object_candidates c LEFT JOIN catalog_entries e ON e.slug = c.slug"
    " ORDER BY c.object_key, c.rank"
)


def _candidates(conn: sqlite3.Connection) -> dict[str, list[ObjectCandidate]]:
    """What one clicks to answer, and for "the sky says something else" the answer to why."""
    out: dict[str, list[ObjectCandidate]] = {}
    for key, slug, name, common_name, in_frame, type_code, source in conn.execute(_CANDIDATES):
        out.setdefault(key, []).append(
            ObjectCandidate(
                slug=slug,
                name=name,
                common_name=common_name,
                in_frame=None if in_frame is None else bool(in_frame),
                type_code=type_code,
                source=source,
            )
        )
    return out
