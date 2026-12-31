"""Import a doc map: a feature tree in a JSON file that quotes the docs beside it.

Creates or updates the sources, excerpts, feature cards and whiteboard. If a quoted
passage was reworded in the docs, the new wording is written back to the map file,
so commit that file together with the docs.

Examples:
  uv run python scripts/import_doc_map.py ../textline-nextline/docs/roadmap.map.json
  uv run python scripts/import_doc_map.py ../textline-nextline/docs/roadmap.map.json --check
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import requests
from pydantic import ValidationError

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.doc_map import CheckReport, DocMap, ImportReport, anchor_map  # noqa: E402

DEFAULT_API_BASE = "http://127.0.0.1:8000"


def find_repo(map_path: Path) -> Path:
    for folder in map_path.parents:
        if (folder / ".git").exists():
            return folder
    return map_path.parent


def read_docs(doc_map: DocMap, repo: Path) -> dict[str, str]:
    docs = {}
    for name in doc_map.files:
        path = (repo / name).resolve()
        if not path.is_relative_to(repo.resolve()):
            sys.exit(f"Error: {name} is outside {repo}")
        if not path.is_file():
            sys.exit(f"Error: the map quotes {name}, which is not in {repo}")
        docs[name] = path.read_text(encoding="utf-8")
    return docs


def update_map_file(map_path: Path, report: CheckReport) -> None:
    """Replace the quotes of reworded passages and leave the rest of the file alone."""
    after = {p.key: p.after for p in report.reworded}
    data = json.loads(map_path.read_text(encoding="utf-8"))
    parsed = DocMap.model_validate(data)
    for raw, node in zip(data["directions"] + data.get("features", []), parsed.nodes):
        for raw_excerpt, excerpt in zip(raw.get("excerpts", []), node.excerpts):
            if excerpt.key in after:
                raw_excerpt["text"] = after[excerpt.key]
    text = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    map_path.write_text(text, encoding="utf-8", newline="\n")


def print_report(report: CheckReport) -> None:
    print(
        f"Passages: {report.kept} unchanged, {len(report.reworded)} reworded, "
        f"{len(report.needs_look)} not found"
    )
    for p in report.reworded:
        print(f"\nReworded, for {', '.join(p.features)} ({p.key})\n  - {p.before}\n  + {p.after}")
    for p in report.needs_look:
        print(f"\nNot found, for {', '.join(p.features)} ({p.key})\n  ? {p.before}")
    if isinstance(report, ImportReport):
        print(f"\nCreated {report.created} nodes, removed {report.links_removed} old links")
        if report.own_moved:
            print(f"Moved {report.own_moved} of your own highlights to their new place")
        for title in report.own_needs_look:
            print(f"Your own highlight could not be placed: {title}")
        for title in report.no_longer_in_map:
            print(f"No longer in the map, left in Internalize: {title}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Import a doc map into Internalize.")
    parser.add_argument("map_file", type=Path, help="Path to the .map.json file")
    parser.add_argument("--repo", type=Path, help="Folder that the map's paths start from")
    parser.add_argument("--api", default=DEFAULT_API_BASE)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Only report. Needs no server, changes nothing, exits 1 if the map is out of date",
    )
    args = parser.parse_args()
    # The Windows console may not be UTF-8, and docs hold arrows and curly quotes.
    sys.stdout.reconfigure(errors="replace")

    map_path = args.map_file.resolve()
    if not map_path.is_file():
        sys.exit(f"Error: map file not found: {map_path}")
    try:
        doc_map = DocMap.model_validate_json(map_path.read_text(encoding="utf-8"))
    except ValidationError as exc:
        sys.exit(f"Error in {map_path.name}:\n{exc}")
    docs = read_docs(doc_map, args.repo or find_repo(map_path))

    if args.check:
        _, report = anchor_map(doc_map, docs)
        print_report(report)
        sys.exit(1 if report.reworded or report.needs_look else 0)

    try:
        response = requests.post(
            f"{args.api.rstrip('/')}/api/doc-map",
            json={"map": doc_map.model_dump(), "docs": docs},
            timeout=120,
        )
    except requests.ConnectionError:
        sys.exit(f"Error: cannot reach Internalize at {args.api}. Start the server first.")
    if not response.ok:
        sys.exit(f"Error: the import failed ({response.status_code}): {response.text}")

    report = ImportReport.model_validate(response.json())
    print_report(report)
    if report.reworded:
        update_map_file(map_path, report)
        print(f"\nUpdated the quotes in {map_path.name}. Commit it with the docs.")
    print(f'\nOpen the board "{doc_map.title}" at {args.api.rstrip("/")}/viewer')


if __name__ == "__main__":
    main()
