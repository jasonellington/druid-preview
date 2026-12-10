#!/usr/bin/env python3
"""Build OpenAPI 3.0 JSON from Druid api-reference MDX files."""
from __future__ import annotations

import json
import re
from pathlib import Path

PREVIEW = Path(__file__).resolve().parents[1]
API_DIR = PREVIEW / "api-reference"
paths: dict = {}
sections: dict = {}
op_counter = 0


def next_op_id(base: str) -> str:
    global op_counter
    op_counter += 1
    s = re.sub(r"[^a-zA-Z0-9_]", "_", base.lower())[:60] or "op"
    return f"{s}_{op_counter}"


def add_op(path: str, method: str, summary: str, description: str = "", tag: str = "", section: str = ""):
    method = method.lower()
    sections[(path, method)] = section
    paths.setdefault(path, {})[method] = {
        "operationId": next_op_id(f"{method}_{path}_{summary}"),
        "tags": [tag] if tag else [],
        "summary": summary[:200] or method.upper(),
        "description": (description or summary)[:1500],
        "responses": {
            "200": {"description": "Successful response"},
            "400": {"description": "Bad request"},
        },
    }


# Tag order follows the "HTTP API guides" group in docs.json (the source sidebar order).
GUIDE_ORDER = [
    "sql-api", "sql-ingestion-api", "json-querying-api", "tasks-api", "supervisor-api",
    "retention-rules-api", "data-management-api", "automatic-compaction-api", "lookups-api",
    "service-status-api", "dynamic-configuration-api", "legacy-metadata-api",
]
tag_labels: dict = {}

ORDERED = sorted(API_DIR.glob("*.mdx"), key=lambda m: (GUIDE_ORDER.index(m.stem) if m.stem in GUIDE_ORDER else 99, m.stem))
# Sub-headings that label parts of an endpoint section rather than the endpoint itself.
PART_HEADINGS = {"url", "responses", "sample request", "sample response", "query parameters",
                 "header", "request body", "path parameters", "query parameter", "path parameter"}

for mdx in ORDERED:
    text = mdx.read_text(encoding="utf-8")
    fm = re.search(r"^sidebarTitle:\s*(.+)$", text, re.M)
    tag = fm.group(1).strip().strip('"') if fm and mdx.stem in GUIDE_ORDER else ""
    if tag:
        tag_labels[mdx.stem] = tag
    if text.startswith("---"):
        text = text.split("---", 2)[-1]
    current_section = ""
    current_sub = ""
    current_lead = ""
    lines = text.split("\n")
    for i, line in enumerate(lines):
        if line.startswith("## "):
            current_section = line[3:].strip()
            current_sub = ""
        elif line.startswith("### ") or line.startswith("#### "):
            heading = re.sub(r"\s*\{/\*.*?\*/\}", "", line.lstrip("#")).strip()
            if heading.lower() not in PART_HEADINGS and not heading.lower().startswith(("json format", "text format")):
                current_sub = heading
                current_lead = ""
                para: list = []
                for nxt in lines[i + 1:i + 16]:
                    if nxt.startswith("#") or (para and not nxt.strip()):
                        break
                    if nxt.strip() and (para or not nxt.lstrip().startswith(("<", "{", "|", "`", "*"))):
                        para.append(nxt.strip())
                current_lead = " ".join(para)
        m = re.match(r"^`(GET|POST|PUT|DELETE|PATCH|HEAD)`\s+`([^`]+)`", line.strip())
        if m:
            method, path = m.group(1), m.group(2).strip()
            if path.startswith("/"):
                summary = current_sub or current_section or mdx.stem
                desc = []
                for j in range(i + 1, min(i + 6, len(lines))):
                    if lines[j].startswith("#") or re.match(r"^`(?:GET|POST)", lines[j]):
                        break
                    if lines[j].strip():
                        desc.append(lines[j].strip())
                add_op(path, method, summary, current_lead or " ".join(desc), tag, current_section)

# Disambiguate repeated summaries within one guide with the section they sit in.
seen: dict = {}
for p_, ops in paths.items():
    for m_, op in ops.items():
        seen.setdefault((tuple(op["tags"]), op["summary"]), []).append((p_, m_))
for (_, summary), keys in seen.items():
    if len(keys) > 1:
        for p_, m_ in keys:
            if sections.get((p_, m_)):
                paths[p_][m_]["summary"] = f"{summary} ({sections[(p_, m_)]})"

spec = {
    "openapi": "3.0.3",
    "info": {
        "title": "Apache Druid HTTP API",
        "version": "latest",
        "description": (
            "HTTP APIs documented in the Apache Druid API reference. Generated from the HTTP API "
            "guides for this preview, for review by the Druid project; Druid does not publish an "
            "official OpenAPI spec."
        ),
    },
    "servers": [
        {
            "url": "http://localhost:8888",
            "description": "Router in the local quickstart",
        },
        {
            "url": "http://{routerIp}:{routerPort}",
            "description": "Router service in your cluster (ROUTER_IP:ROUTER_PORT)",
            "variables": {
                "routerIp": {"default": "ROUTER_IP"},
                "routerPort": {"default": "8888"},
            },
        },
    ],
    "tags": [
        {"name": tag_labels[s]}
        for s in GUIDE_ORDER
        if s in tag_labels
        and any(tag_labels[s] in op.get("tags", []) for ops in paths.values() for op in ops.values())
    ],
    "components": {
        "securitySchemes": {
            "basicAuth": {
                "type": "http",
                "scheme": "basic",
                "description": (
                    "Druid basic security (the druid-basic-security extension): your Druid user "
                    "name and password. Clusters without an authenticator need no credentials."
                ),
            }
        }
    },
    "security": [{}, {"basicAuth": []}],
    "paths": paths or {
        "/druid/v2/sql": {
            "post": {
                "operationId": "submit_sql_query",
                "summary": "Submit a SQL query",
                "responses": {"200": {"description": "Query results"}},
            }
        }
    },
}

out = PREVIEW / "openapi" / "druid-api.json"
out.parent.mkdir(exist_ok=True)
out.write_text(json.dumps(spec, indent=2), encoding="utf-8")
print(f"Wrote {out} paths={len(spec['paths'])}")
# Write the playground group into docs.json explicitly, one nested group per guide in source
# order, because Mintlify sorts tag groups alphabetically when it builds them itself.
docs_path = PREVIEW / "docs.json"
docs = json.loads(docs_path.read_text(encoding="utf-8"))
by_tag: dict = {}
for p_, ops in paths.items():
    for m_, op in ops.items():
        by_tag.setdefault(op["tags"][0] if op["tags"] else "Other", []).append(f"{m_.upper()} {p_}")
playground = {
    "group": "HTTP API playground",
    "openapi": "openapi/druid-api.json",
    "pages": [{"group": t["name"], "expanded": False, "pages": by_tag[t["name"]]} for t in spec["tags"]],
}
for tab in docs["navigation"]["tabs"]:
    for group in tab.get("groups", []):
        pages = group.get("pages", [])
        for i, page in enumerate(pages):
            if isinstance(page, dict) and page.get("group") == "HTTP API playground":
                pages[i] = playground
docs_path.write_text(json.dumps(docs, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(f"playground groups: {len(playground['pages'])}, operations: {sum(len(g['pages']) for g in playground['pages'])}")
