"""Regroup the migrated tabs into fewer tabs, keeping every group, label and page in source order.

Only neighbouring source categories are joined, so the sidebar order stays the same as
apache/druid website/sidebars.json. Fails without writing if any page is lost or added.
"""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs.json"

PLAN = [
    ("Home", ["Home"]),
    ("Getting started", ["Introduction", "Getting started"]),
    ("Design", ["Design"]),
    ("Ingestion", ["Ingestion", "Data management"]),
    ("Querying", ["Querying"]),
    ("API reference", ["API reference"]),
    ("Configuration", ["Configuration"]),
    ("Operations", ["Operations", "Development"]),
    ("Release info", ["Release info", "More"]),
]

# Source sidebar label for the single "Introduction to Apache Druid" page.
RENAME_GROUPS = {("Introduction", "Overview"): "Introduction"}


def pages_of(node):
    if isinstance(node, str):
        return [node]
    out = []
    for key in ("pages", "groups"):
        for child in node.get(key, []):
            out += pages_of(child)
    return out


def main():
    cfg = json.loads(DOCS.read_text())
    tabs = {t["tab"]: t for t in cfg["navigation"]["tabs"]}
    if "Introduction" not in tabs:
        print("already regrouped")
        return
    old = [p for t in cfg["navigation"]["tabs"] for p in pages_of(t)]

    new_tabs = []
    for name, sources in PLAN:
        if sources == ["Home"]:
            new_tabs.append(tabs["Home"])
            continue
        groups = []
        for src in sources:
            for g in tabs[src]["groups"]:
                g = dict(g)
                g["group"] = RENAME_GROUPS.get((src, g["group"]), g["group"])
                groups.append(g)
        new_tabs.append({"tab": name, "groups": groups})

    new = [p for t in new_tabs for p in pages_of(t)]
    if Counter(old) != Counter(new):
        print("parity gate failed", Counter(old) - Counter(new), Counter(new) - Counter(old))
        sys.exit(1)
    cfg["navigation"]["tabs"] = new_tabs
    DOCS.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n")
    print(f"tabs {len(tabs)} -> {len(new_tabs)}, pages {len(old)} unchanged")


if __name__ == "__main__":
    main()
