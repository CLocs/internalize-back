"""Doc map tests: finding passages in edited docs, and importing a map twice."""

from __future__ import annotations

import uuid

import pytest
from pydantic import ValidationError

from backend.doc_map import DocMap, MapExcerpt, anchor_excerpt, split_blocks, utf16_offset

DOC = """# Roadmap

## Next

- **Shared notes.** Friends read them (next)
  - **Line page.** One line with its notes
- **Votes** (later)

## 2.15 Shared notes

**First slice.** Share a note with friends.
It wraps here.

```mermaid
**Not a passage** in a diagram
```

Plain words with no label.
"""


def excerpt(heading: str, text: str, label: str | None = None) -> MapExcerpt:
    return MapExcerpt(file="docs/R.md", heading=heading, label=label, text=text)


def test_blocks_are_list_items_and_paragraphs():
    texts = [DOC[b.start : b.end] for b in split_blocks(DOC)]
    assert texts == [
        "**Shared notes.** Friends read them (next)",
        "**Line page.** One line with its notes",
        "**Votes** (later)",
        "**First slice.** Share a note with friends.\nIt wraps here.",
        "Plain words with no label.",
    ]


def test_unchanged_passage_is_kept_when_it_shifts():
    e = excerpt("Next", "**Votes** (later)", "Votes")
    found = anchor_excerpt("Intro.\n\n" + DOC, e)
    assert found.state == "kept"
    assert ("Intro.\n\n" + DOC)[found.start : found.end] == e.text


def test_reworded_passage_is_found_by_its_label():
    e = excerpt("Next", "**Votes** (later)", "Votes")
    found = anchor_excerpt(DOC.replace("**Votes** (later)", "**Votes** on a note (next)"), e)
    assert found.state == "reworded"
    assert found.text == "**Votes** on a note (next)"


def test_renumbered_heading_and_linked_label_still_match():
    text = DOC.replace("2.15", "3.1").replace("**First slice.**", "**[First slice](#x).**")
    e = excerpt("2.15 Shared notes", "old words", "First slice")
    assert anchor_excerpt(text, e).text.startswith("**[First slice](#x).**")


def test_passage_moved_to_another_heading_is_kept():
    line = "- **Votes** (later)\n"
    text = DOC.replace(line, "") + "\n## Later\n\n" + line
    found = anchor_excerpt(text, excerpt("Next", "**Votes** (later)", "Votes"))
    assert found.state == "kept"


def test_deleted_or_ambiguous_passage_needs_a_look():
    gone = excerpt("Next", "**Gone** (idea)", "Gone")
    assert anchor_excerpt(DOC, gone).state == "needs_look"
    twice = DOC + "\n## A\n\nSame.\n\n## B\n\nSame.\n"
    assert anchor_excerpt(twice, excerpt("C", "Same.")).state == "needs_look"
    assert anchor_excerpt(twice, excerpt("B", "Same.")).start == twice.rindex("Same.")


def test_offsets_count_like_the_viewer():
    assert utf16_offset("a🎬b", 2) == 3


def make_map(**changes) -> dict:
    data = {
        "id": f"test-{uuid.uuid4().hex[:8]}",
        "title": "Test map",
        "directions": [{"id": "annotate", "title": "Annotate"}],
        "features": [
            {
                "id": "shared-notes",
                "title": "Shared notes",
                "status": "next",
                "direction": "annotate",
                "excerpts": [
                    {
                        "file": "docs/R.md",
                        "heading": "Next",
                        "label": "Shared notes",
                        "text": "**Shared notes.** Friends read them (next)",
                    },
                    {
                        "file": "docs/R.md",
                        "heading": "2.15 Shared notes",
                        "label": "First slice",
                        "text": "**First slice.** Share a note with friends.\nIt wraps here.",
                    },
                ],
            },
            {
                "id": "votes",
                "title": "Votes",
                "status": "later",
                "direction": "annotate",
                "builds_on": ["shared-notes"],
                "excerpts": [
                    {
                        "file": "docs/R.md",
                        "heading": "Next",
                        "label": "Votes",
                        "text": "**Votes** (later)",
                    }
                ],
            },
        ],
    }
    data.update(changes)
    return data


def test_map_rejects_unknown_and_circular_links():
    data = make_map()
    data["features"][0]["builds_on"] = ["votes"]
    with pytest.raises(ValidationError, match="circle"):
        DocMap.model_validate(data)
    data["features"][0]["builds_on"] = ["nope"]
    with pytest.raises(ValidationError, match="unknown feature"):
        DocMap.model_validate(data)


@pytest.fixture
def imported(client, neo4j_required):
    """A map imported once; removes everything it wrote."""
    data = make_map()

    def run(doc: str = DOC) -> dict:
        res = client.post("/api/doc-map", json={"map": data, "docs": {"docs/R.md": doc}})
        assert res.status_code == 200, res.text
        return res.json()

    yield data, run, run()
    driver = client.app.state.db_driver
    with driver.session() as session:
        session.run(
            "MATCH (n:Concept) WHERE n.external_key STARTS WITH $p DETACH DELETE n",
            p=f"doc-map:{data['id']}:",
        ).consume()


def canvas_of(client, report) -> dict:
    source_id = report["sources"]["docs/R.md"]
    return client.get("/api/document-canvas", params={"source_id": source_id}).json()


def titled(items: list[dict], title: str) -> dict:
    return next(i for i in items if i["title"] == title)


@pytest.mark.integration
def test_import_links_features_to_their_passages(client, imported):
    data, run, report = imported
    canvas = canvas_of(client, report)
    assert report["kept"] == 3 and report["created"] == 7
    for e in canvas["excerpts"]:
        assert canvas["document_text"][e["start_offset"] : e["end_offset"]] == e["content"]

    ids = {n["title"]: n["id"] for n in canvas["summaries"]}
    assert set(ids) == {"Annotate", "Shared notes", "Votes"}
    passages = {e["id"] for e in canvas["excerpts"]}
    children = {
        e["target_id"] for e in canvas["summary_edges"] if e["source_id"] == ids["Shared notes"]
    }
    assert len(children & passages) == 2

    edges = [e["data"] for e in client.get("/api/graph").json()["edges"]]
    assert {
        "source": ids["Votes"],
        "target": ids["Shared notes"],
        "label": "REQUIRES",
    } in edges


@pytest.mark.integration
def test_second_import_updates_the_same_nodes(client, imported):
    data, run, first = imported
    before = canvas_of(client, first)
    board = client.get(f"/api/nodes/{first['board_id']}").json()
    layout = board["blocks"]
    layout[0]["nodes"][0]["x"] = 999
    removed = layout[0]["nodes"].pop()["nodeId"]
    client.put(f"/api/nodes/{first['board_id']}", json={"blocks": layout})

    edited = "New first line.\n\n" + DOC.replace("(later)", "(next)")
    second = run(edited)
    after = canvas_of(client, second)

    assert second["created"] == 0
    assert second["sources"] == first["sources"]
    assert second["board_id"] == first["board_id"]
    assert [p["after"] for p in second["reworded"]] == ["**Votes** (next)"]
    assert after["document_text"] == edited
    assert {e["id"] for e in after["excerpts"]} == {e["id"] for e in before["excerpts"]}
    votes = titled(after["excerpts"], "Votes")
    assert edited[votes["start_offset"] : votes["end_offset"]] == "**Votes** (next)"

    cards = client.get(f"/api/nodes/{first['board_id']}").json()["blocks"][0]["nodes"]
    assert cards[0]["x"] == 999
    assert removed not in {c["nodeId"] for c in cards}


@pytest.mark.integration
def test_lost_passage_keeps_its_card_and_says_so(client, imported):
    data, run, _ = imported
    report = run(DOC.replace("- **Votes** (later)\n", ""))
    assert [p["features"] for p in report["needs_look"]] == [["Votes"]]
    canvas = canvas_of(client, report)
    assert titled(canvas["excerpts"], "Votes")["start_offset"] is None
    assert "1 passage not found" in titled(canvas["summaries"], "Votes")["content"]


@pytest.mark.integration
def test_changed_tree_drops_old_links_but_not_hand_made_ones(client, imported):
    data, run, report = imported
    ids = {n["title"]: n["id"] for n in canvas_of(client, report)["summaries"]}
    hand_made = {
        "source_id": ids["Shared notes"],
        "target_id": ids["Votes"],
        "relationship_type": "SUPPORTS",
    }
    assert client.post("/api/edges", json=hand_made).status_code == 201

    data["features"][1]["builds_on"] = []
    assert run()["links_removed"] == 1
    labels = {
        e["data"]["label"]
        for e in client.get("/api/graph").json()["edges"]
        if {e["data"]["source"], e["data"]["target"]} == {ids["Votes"], ids["Shared notes"]}
    }
    assert labels == {"SUPPORTS"}

    data["features"].pop()
    assert "Votes" in run()["no_longer_in_map"]


@pytest.mark.integration
def test_own_highlights_move_with_the_doc(client, imported):
    data, run, report = imported
    text = "Plain words with no label."
    start = DOC.index(text)
    body = {
        "title": f"Mine {uuid.uuid4().hex[:6]}",
        "content": text,
        "density_level": 2,
        "start_offset": start,
        "end_offset": start + len(text),
    }
    mine = client.post("/api/nodes", json=body).json()["node_id"]
    client.post(
        "/api/edges",
        json={
            "source_id": report["sources"]["docs/R.md"],
            "target_id": mine,
            "relationship_type": "CONTAINS",
        },
    )
    try:
        moved = run("Shift.\n\n" + DOC)
        assert moved["own_moved"] == 1
        excerpts = canvas_of(client, moved)["excerpts"]
        assert titled(excerpts, body["title"])["start_offset"] == start + 8
        assert run(DOC.replace(text, "Other."))["own_needs_look"] == [body["title"]]
    finally:
        client.delete(f"/api/nodes/{mine}")


@pytest.mark.integration
def test_import_names_the_doc_that_is_missing(client, neo4j_required):
    res = client.post("/api/doc-map", json={"map": make_map(), "docs": {}})
    assert res.status_code == 400
    assert "docs/R.md" in res.json()["detail"]
