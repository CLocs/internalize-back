"""Doc maps: a feature tree kept in a JSON file beside the docs it describes.

The file is the source of truth. Importing it writes the docs as sources, the
quoted passages as excerpts, and each feature as a summary card on a whiteboard.
Everything written here carries an ``external_key``, so importing again updates
the same nodes instead of adding new ones.
"""

from __future__ import annotations

import json
import re
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, model_validator

LINK_ORIGIN = "doc-map"


# --- The map file -----------------------------------------------------------


class MapExcerpt(BaseModel):
    model_config = ConfigDict(extra="forbid")

    file: str = Field(..., min_length=1)
    heading: str = Field(..., min_length=1)
    # The first bold phrase of the passage. With a label, the excerpt is always the
    # whole list item or paragraph, so it can take new wording when the doc changes.
    label: str | None = None
    text: str = Field(..., min_length=1)

    @property
    def key(self) -> str:
        name = slug(self.label) if self.label else "text:" + slug(self.text)[:80]
        return f"{self.file}#{heading_slug(self.heading)}/{name}"


class MapNode(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., pattern=r"^[a-z0-9][a-z0-9-]*$")
    title: str = Field(..., min_length=1)
    note: str = ""
    excerpts: list[MapExcerpt] = []


class MapFeature(MapNode):
    status: Literal["done", "next", "later"]
    direction: str
    builds_on: list[str] = []


class DocMap(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(..., pattern=r"^[a-z0-9][a-z0-9-]*$")
    title: str = Field(..., min_length=1)
    directions: list[MapNode] = Field(..., min_length=1)
    features: list[MapFeature] = []

    @model_validator(mode="after")
    def _check_links(self) -> DocMap:
        ids = [n.id for n in self.nodes]
        repeated = {i for i in ids if ids.count(i) > 1}
        if repeated:
            raise ValueError(f"ids used more than once: {sorted(repeated)}")

        directions = {d.id for d in self.directions}
        features = {f.id: f for f in self.features}
        for f in self.features:
            if f.direction not in directions:
                raise ValueError(f"{f.id}: unknown direction {f.direction!r}")
            for base in f.builds_on:
                if base not in features:
                    raise ValueError(f"{f.id}: builds_on unknown feature {base!r}")

        def visit(fid: str, trail: tuple[str, ...]) -> None:
            if fid in trail:
                raise ValueError("builds_on goes in a circle: " + " > ".join((*trail, fid)))
            for base in features[fid].builds_on:
                visit(base, (*trail, fid))

        for fid in features:
            visit(fid, ())

        texts: dict[str, str] = {}
        for node in self.nodes:
            for e in node.excerpts:
                if texts.setdefault(e.key, e.text) != e.text:
                    raise ValueError(f"{e.key}: two excerpts share this place but not their text")
        return self

    @property
    def nodes(self) -> list[MapNode]:
        return [*self.directions, *self.features]

    @property
    def files(self) -> list[str]:
        return list(dict.fromkeys(e.file for n in self.nodes for e in n.excerpts))


# --- Finding a passage in a doc ---------------------------------------------


def slug(text: str) -> str:
    return re.sub(r"[^\w]+", "-", text.lower()).strip("-")


def heading_slug(text: str) -> str:
    """Slug of a heading without its number, so renumbering keeps the anchor."""
    return slug(re.sub(r"^[\d.]+\s+", "", text.strip())) or slug(text)


class Block(BaseModel):
    heading: str
    label: str | None
    start: int
    end: int


_HEADING = re.compile(r"^#{1,6}\s+(.*?)\s*#*$")
_BULLET = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+")
_BOLD = re.compile(r"\*\*(.+?)\*\*")


def _label_of(text: str) -> str | None:
    match = _BOLD.search(text)
    if not match:
        return None
    # "**[Shared notes](#215).**" reads as "Shared notes"
    return slug(re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", match[1])) or None


def split_blocks(text: str) -> list[Block]:
    """Paragraphs and list items of a Markdown doc, each under its nearest heading."""
    blocks: list[Block] = []
    heading = ""
    fenced = False
    start: int | None = None
    end = pos = 0

    def close() -> None:
        nonlocal start
        if start is not None:
            body = text[start:end]
            blocks.append(Block(heading=heading, label=_label_of(body), start=start, end=end))
            start = None

    for line in text.splitlines(keepends=True):
        content = line.rstrip()
        if content.lstrip().startswith("```"):
            close()
            fenced = not fenced
        elif not fenced:
            title = _HEADING.match(content)
            bullet = _BULLET.match(content)
            if title:
                close()
                heading = heading_slug(title[1])
            elif not content:
                close()
            else:
                if bullet:
                    close()
                if start is None:
                    indent = len(content) - len(content.lstrip())
                    start = pos + (bullet.end() if bullet else indent)
                end = pos + len(content)
        pos += len(line)
    close()
    return blocks


class Anchor(BaseModel):
    state: Literal["kept", "reworded", "needs_look"]
    text: str
    start: int | None = None
    end: int | None = None


def find_all(text: str, passage: str) -> list[int]:
    return [m.start() for m in re.finditer(f"(?={re.escape(passage)})", text)] if passage else []


def anchor_excerpt(text: str, excerpt: MapExcerpt, blocks: list[Block] | None = None) -> Anchor:
    """Find an excerpt in the current doc. Never guesses between several places."""
    blocks = split_blocks(text) if blocks is None else blocks
    section = [b for b in blocks if b.heading == heading_slug(excerpt.heading)]

    if excerpt.label:
        named = [b for b in section if b.label == slug(excerpt.label)]
        if len(named) == 1:
            found = text[named[0].start : named[0].end]
            return Anchor(
                state="kept" if found == excerpt.text else "reworded",
                text=found,
                start=named[0].start,
                end=named[0].end,
            )

    places = find_all(text, excerpt.text)
    if len(places) > 1 and section:
        places = [p for p in places if section[0].start <= p < section[-1].end]
    if len(places) == 1:
        return Anchor(
            state="kept",
            text=excerpt.text,
            start=places[0],
            end=places[0] + len(excerpt.text),
        )
    return Anchor(state="needs_look", text=excerpt.text)


def utf16_offset(text: str, index: int) -> int:
    """The viewer counts in JavaScript string units, where an emoji takes two."""
    return len(text[:index].encode("utf-16-le")) // 2


class PassageReport(BaseModel):
    features: list[str]
    key: str
    before: str
    after: str | None = None


class CheckReport(BaseModel):
    kept: int = 0
    reworded: list[PassageReport] = []
    needs_look: list[PassageReport] = []


def anchor_map(doc_map: DocMap, docs: dict[str, str]) -> tuple[dict[str, Anchor], CheckReport]:
    missing = [f for f in doc_map.files if f not in docs]
    if missing:
        raise ValueError(f"docs not provided: {missing}")
    blocks = {f: split_blocks(docs[f]) for f in doc_map.files}

    used_by: dict[str, list[str]] = {}
    excerpts: dict[str, MapExcerpt] = {}
    for node in doc_map.nodes:
        for e in node.excerpts:
            excerpts[e.key] = e
            used_by.setdefault(e.key, []).append(node.title)

    anchors: dict[str, Anchor] = {}
    report = CheckReport()
    for key, e in excerpts.items():
        found = anchors[key] = anchor_excerpt(docs[e.file], e, blocks[e.file])
        if found.state == "kept":
            report.kept += 1
        elif found.state == "reworded":
            report.reworded.append(
                PassageReport(features=used_by[key], key=key, before=e.text, after=found.text)
            )
        else:
            report.needs_look.append(PassageReport(features=used_by[key], key=key, before=e.text))
    return anchors, report


# --- Board layout -----------------------------------------------------------

COLUMN = 460
INDENT = 40
GAP = 40


def _card_height(text: str) -> int:
    lines = sum(1 + len(line) // 40 for line in text.split("\n"))
    return 90 + 22 * lines


def lay_out(doc_map: DocMap, anchors: dict[str, Anchor]) -> dict[str, tuple[int, int]]:
    """Positions by node key: directions on the left, each feature right of what it builds on."""
    positions: dict[str, tuple[int, int]] = {}

    def place(node: MapNode, children: list[MapFeature], column: int, top: int) -> int:
        x, y = column * COLUMN, top
        positions[f"node/{node.id}"] = (x, y)
        y += _card_height(node_content(node, anchors)) + GAP // 2
        for e in node.excerpts:
            if e.key not in positions:
                positions[e.key] = (x + INDENT, y)
                y += _card_height(anchors[e.key].text) + GAP // 2
        below = top
        for child in children:
            grandchildren = [
                f for f in doc_map.features if f.builds_on and f.builds_on[0] == child.id
            ]
            below = place(child, grandchildren, column + 1, below)
        return max(y + GAP, below)

    top = 0
    for direction in doc_map.directions:
        roots = [f for f in doc_map.features if f.direction == direction.id and not f.builds_on]
        top = place(direction, roots, 0, top) + GAP
    return positions


STATUS_TEXT = {"done": "✓ Built", "next": "➜ Next", "later": "Later"}


def node_content(node: MapNode, anchors: dict[str, Anchor]) -> str:
    lines = [STATUS_TEXT[node.status]] if isinstance(node, MapFeature) else []
    if node.note:
        lines.append(node.note)
    lost = sum(anchors[e.key].state == "needs_look" for e in node.excerpts)
    if lost:
        lines.append(f"⚠ {lost} passage{'s' if lost > 1 else ''} not found in the docs")
    return "\n".join(lines) or node.title


# --- Writing to Neo4j -------------------------------------------------------


class ImportReport(CheckReport):
    board_id: str
    sources: dict[str, str]
    created: int = 0
    links_removed: int = 0
    # Highlights made by hand in one of these docs
    own_moved: int = 0
    own_needs_look: list[str] = []
    # Written by an earlier import and no longer in the map. Left in place.
    no_longer_in_map: list[str] = []


_UPSERT = """
MERGE (n:Concept {external_key: $key})
ON CREATE SET n.id = $id, n.created_at = timestamp(), n.significance = 1.0,
              n.origin = 'ingest', n.is_new = true
SET n.title = $title, n.content = $content, n.density_level = $density,
    n.node_type = $node_type, n.start_offset = $start, n.end_offset = $end
WITH n, coalesce(n.is_new, false) AS created
REMOVE n.is_new
RETURN n.id AS id, created
"""


def write_map(tx, doc_map: DocMap, docs: dict[str, str]) -> ImportReport:
    """Write the whole import in one transaction, so a failure leaves nothing half done."""
    anchors, check = anchor_map(doc_map, docs)
    prefix = f"{LINK_ORIGIN}:{doc_map.id}:"
    ids: dict[str, str] = {}
    created = 0

    def upsert(key, *, title, content, density, node_type="Concept", start=None, end=None) -> str:
        nonlocal created
        row = tx.run(
            _UPSERT,
            key=prefix + key,
            id=str(uuid4()),
            title=title,
            content=content,
            density=density,
            node_type=node_type,
            start=start,
            end=end,
        ).single()
        created += row["created"]
        ids[key] = row["id"]
        return row["id"]

    links: set[tuple[str, str, str]] = set()

    sources = {
        f: upsert(f"source/{f}", title=f, content=docs[f], density=3, node_type="Article")
        for f in doc_map.files
    }

    for node in doc_map.nodes:
        for e in node.excerpts:
            if e.key in ids:
                continue
            found, text = anchors[e.key], docs[e.file]
            upsert(
                e.key,
                title=e.label or e.heading,
                content=found.text,
                density=2,
                start=None if found.start is None else utf16_offset(text, found.start),
                end=None if found.end is None else utf16_offset(text, found.end),
            )
            links.add((sources[e.file], "CONTAINS", ids[e.key]))

    for node in doc_map.nodes:
        key = f"node/{node.id}"
        upsert(key, title=node.title, content=node_content(node, anchors), density=1)
        links.update((ids[key], "SUMMARIZES", ids[e.key]) for e in node.excerpts)
    for f in doc_map.features:
        if not f.builds_on:
            links.add((ids[f"node/{f.direction}"], "SUMMARIZES", ids[f"node/{f.id}"]))
        links.update((ids[f"node/{f.id}"], "REQUIRES", ids[f"node/{b}"]) for b in f.builds_on)

    removed = 0
    for row in tx.run(
        "MATCH (a:Concept)-[r {origin: $origin}]->(b:Concept) "
        "WHERE a.external_key STARTS WITH $prefix "
        "RETURN a.id AS a, type(r) AS rel, b.id AS b, elementId(r) AS rid",
        origin=LINK_ORIGIN,
        prefix=prefix,
    ).data():
        if (row["a"], row["rel"], row["b"]) not in links:
            tx.run("MATCH ()-[r]->() WHERE elementId(r) = $rid DELETE r", rid=row["rid"]).consume()
            removed += 1
    for rel in ("CONTAINS", "SUMMARIZES", "REQUIRES"):
        # rel comes from this fixed tuple; safe to interpolate into Cypher.
        tx.run(
            "UNWIND $pairs AS p MATCH (a:Concept {id: p[0]}), (b:Concept {id: p[1]}) "
            f"MERGE (a)-[r:{rel}]->(b) ON CREATE SET r.strength = 1.0, r.origin = $origin",
            pairs=[[a, b] for a, kind, b in links if kind == rel],
            origin=LINK_ORIGIN,
        ).consume()

    own_moved, own_lost = _move_own_highlights(tx, prefix, sources, docs)
    board_key = "board"
    stale = tx.run(
        "MATCH (n:Concept) WHERE n.external_key STARTS WITH $prefix "
        "AND NOT n.external_key IN $keys RETURN n.title AS title ORDER BY title",
        prefix=prefix,
        keys=[prefix + k for k in (*ids, board_key)],
    ).value("title")

    return ImportReport(
        **check.model_dump(),
        board_id=_write_board(tx, prefix + board_key, doc_map, anchors, ids),
        sources=sources,
        created=created,
        links_removed=removed,
        own_moved=own_moved,
        own_needs_look=own_lost,
        no_longer_in_map=stale,
    )


def _move_own_highlights(tx, prefix, sources, docs) -> tuple[int, list[str]]:
    """Refresh positions of excerpts the reader highlighted by hand in these docs."""
    moved, lost = 0, []
    for file, source_id in sources.items():
        text = docs[file]
        rows = tx.run(
            "MATCH (:Concept {id: $id})-[:CONTAINS]->(e:Concept {density_level: 2}) "
            "WHERE e.external_key IS NULL OR NOT e.external_key STARTS WITH $prefix "
            "RETURN e.id AS id, e.title AS title, e.content AS content, "
            "e.start_offset AS start, e.end_offset AS end",
            id=source_id,
            prefix=prefix,
        ).data()
        for row in rows:
            places = [
                (utf16_offset(text, p), utf16_offset(text, p + len(row["content"])))
                for p in find_all(text, row["content"] or "")
            ]
            if (row["start"], row["end"]) in places:
                continue
            if len(places) != 1:
                lost.append(row["title"])
                continue
            tx.run(
                "MATCH (e:Concept {id: $id}) SET e.start_offset = $start, e.end_offset = $end",
                id=row["id"],
                start=places[0][0],
                end=places[0][1],
            ).consume()
            moved += 1
    return moved, lost


def _write_board(tx, key, doc_map, anchors, ids) -> str:
    """Create the board, or add new cards to it. Cards already there stay where they are."""
    row = tx.run(
        "MERGE (n:Concept {external_key: $key}) "
        "ON CREATE SET n.id = $id, n.created_at = timestamp(), n.significance = 1.0, "
        "n.origin = 'ingest', n.content = 'Whiteboard', n.density_level = 5, "
        "n.node_type = 'Whiteboard', n.title = $title "
        "RETURN n.id AS id, n.blocks AS blocks, coalesce(n.map_cards, []) AS placed",
        key=key,
        id=str(uuid4()),
        title=doc_map.title,
    ).single()
    state: list[dict[str, Any]] = (json.loads(row["blocks"]) if row["blocks"] else None) or [
        {"panX": 40, "panY": 40, "zoom": 0.6, "nodes": []}
    ]
    board = state[0]
    # map_cards remembers what an import has placed, so a card taken off the board stays off.
    skip = {n["nodeId"] for n in board["nodes"]} | set(row["placed"])
    for node_key, (x, y) in lay_out(doc_map, anchors).items():
        if ids[node_key] not in skip:
            board["nodes"].append({"nodeId": ids[node_key], "x": x, "y": y})
    tx.run(
        "MATCH (n:Concept {id: $id}) SET n.blocks = $blocks, n.map_cards = $placed",
        id=row["id"],
        blocks=json.dumps(state),
        placed=sorted(set(row["placed"]) | set(ids.values())),
    ).consume()
    return row["id"]
