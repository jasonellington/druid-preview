#!/usr/bin/env python3
"""
Reads: Apache Druid docs from DRUID_DOCS_ROOT (markdown + website/sidebars.json)
Writes: MDX pages under PREVIEW_ROOT, migration-manifest.json, docs.json navigation JSON fragment
Run: DRUID_DOCS_ROOT=/workspace/apache-druid-source PREVIEW_ROOT=/workspace/apache-druid-preview python3 scripts/druid_migrate.py
"""
from __future__ import annotations

import json
import os
import re
import shutil
import sys
from pathlib import Path

DRUID_REPO = Path(os.environ.get("DRUID_DOCS_ROOT", "/workspace/apache-druid-source"))
PREVIEW = Path(os.environ.get("PREVIEW_ROOT", "/workspace/apache-druid-preview"))
DOCS_SRC = DRUID_REPO / "docs"
SIDEBARS = DRUID_REPO / "website" / "sidebars.json"
MIRROR = PREVIEW / "mirror"

LICENSE_COMMENT = re.compile(
    r"<!--\s*~.*?under the License\.\s*-->\s*", re.DOTALL
)
FRONTMATTER = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.DOTALL)

ADMON_MAP = {
    "note": "Note",
    "info": "Info",
    "tip": "Tip",
    "warning": "Warning",
    "danger": "Danger",
    "caution": "Warning",
}


def parse_frontmatter(text: str) -> tuple[dict, str]:
    m = FRONTMATTER.match(text)
    if not m:
        return {}, text
    fm_raw = m.group(1)
    body = text[m.end() :]
    fm: dict = {}
    for line in fm_raw.splitlines():
        if ":" not in line:
            continue
        k, v = line.split(":", 1)
        k, v = k.strip(), v.strip().strip('"').strip("'")
        fm[k] = v
    return fm, body


def build_id_map() -> dict[str, str]:
    """doc id (docusaurus) -> relative path without .md"""
    id_map: dict[str, str] = {}
    for md in DOCS_SRC.rglob("*.md"):
        rel = md.relative_to(DOCS_SRC).as_posix()
        stem = rel[:-3]
        text = md.read_text(encoding="utf-8", errors="replace")
        fm, _ = parse_frontmatter(text)
        doc_id = fm.get("id", Path(rel).stem)
        folder = "/".join(stem.split("/")[:-1])
        if folder:
            full_id = f"{folder}/{doc_id}"
        else:
            full_id = doc_id
        id_map[full_id] = stem
        id_map[stem] = stem
    # explicit overrides
    overrides = {
        "operations/migrate-from-firehose": "operations/migrate-from-firehose-ingestion",
        "development/contribute-to-docs": "development/docs-contribute",
        "querying/query-deep-storage": "querying/query-from-deep-storage",
    }
    for k, v in overrides.items():
        id_map[k] = v
    return id_map


ID_MAP = None


def mint_path(rel_stem: str) -> str:
    return rel_stem


def convert_admonitions(body: str) -> str:
    lines = body.split("\n")
    out: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        m = re.match(r"^:::(\w+)(?:\s+(.*))?$", line.strip())
        if m:
            kind, title = m.group(1), (m.group(2) or "").strip()
            tag = ADMON_MAP.get(kind, "Note")
            i += 1
            block: list[str] = []
            while i < len(lines) and lines[i].strip() != ":::":
                block.append(lines[i])
                i += 1
            if i < len(lines):
                i += 1
            inner = "\n".join(block).strip()
            if title:
                out.append(f"<{tag} title=\"{title}\">")
            else:
                out.append(f"<{tag}>")
            out.append(inner)
            out.append(f"</{tag}>")
            out.append("")
            continue
        out.append(line)
        i += 1
    return "\n".join(out)


def convert_tabs_imports(body: str) -> str:
    body = re.sub(r"^import\s+.*from\s+['\"]@theme/.*\n", "", body, flags=re.M)
    # Simple Tabs/TabItem pairs
    def repl_tabs(m):
        inner = m.group(0)
        items = re.findall(
            r"<TabItem\s+value=\"([^\"]+)\"[^>]*>\s*(.*?)\s*</TabItem>",
            inner,
            re.DOTALL,
        )
        if not items:
            return inner
        parts = ["<Tabs>"]
        for val, content in items:
            parts.append(f'  <Tab title="{val}">')
            parts.append(content.strip())
            parts.append("  </Tab>")
        parts.append("</Tabs>")
        return "\n".join(parts)

    body = re.sub(
        r"<Tabs[^>]*>.*?</Tabs>",
        repl_tabs,
        body,
        flags=re.DOTALL,
    )
    return body


def resolve_link(href: str, from_stem: str) -> str:
    href = href.strip()
    if not href or href.startswith("#"):
        return href
    if href.startswith("http://") or href.startswith("https://"):
        if "druid.apache.org" in href:
            href = re.sub(r"https?://druid\.apache\.org/docs/latest/", "/", href)
            href = re.sub(r"https?://druid\.apache\.org/", "/", href)
            if href.startswith("http"):
                return href
        else:
            return href
    if href.startswith("/docs/latest/"):
        href = "/" + href[len("/docs/latest/") :]
    elif href.startswith("/docs/"):
        href = "/" + href[len("/docs/") :]
    if href.startswith("/"):
        path = href.split("#")[0].strip("/")
        frag = href.split("#", 1)[1] if "#" in href else ""
        if path.endswith(".html"):
            path = path[:-5]
        if path.endswith(".md"):
            path = path[:-3]
        path = path.replace(".md", "")
        out = f"/{path}" if path else "/"
        return f"{out}#{frag}" if frag else out
    # relative
    from_dir = "/".join(from_stem.split("/")[:-1])
    joined = os.path.normpath(os.path.join(from_dir, href.split("#")[0])).replace("\\", "/")
    frag = href.split("#", 1)[1] if "#" in href else ""
    if joined.endswith(".md"):
        joined = joined[:-3]
    out = f"/{joined}"
    return f"{out}#{frag}" if frag else out


def rewrite_links(body: str, from_stem: str) -> str:
    def md_link(m):
        text, url = m.group(1), m.group(2)
        return f"[{text}]({resolve_link(url, from_stem)})"

    body = re.sub(r"\[([^\]]*)\]\(([^)]+)\)", md_link, body)
    body = re.sub(
        r"!\[([^\]]*)\]\(([^)]+)\)",
        lambda m: f"![{m.group(1)}]({resolve_link(m.group(2), from_stem)})",
        body,
    )
    return body


def fix_entities(body: str) -> str:
    body = body.replace("&circledR;", "®")
    body = body.replace("&#x20;", " ")
    return body


def strip_h1(body: str, title: str) -> str:
    lines = body.split("\n")
    if lines and lines[0].startswith("# "):
        h1 = lines[0][2:].strip().strip('"')
        if h1.lower() == title.lower() or h1 == title:
            return "\n".join(lines[1:]).lstrip()
    return body


def convert_body(body: str, stem: str, title: str) -> str:
    body = LICENSE_COMMENT.sub("", body)
    body = convert_tabs_imports(body)
    body = convert_admonitions(body)
    body = rewrite_links(body, stem)
    body = fix_entities(body)
    body = strip_h1(body, title)
    return body.strip() + "\n"


def yaml_escape(s: str) -> str:
    if not s:
        return '""'
    if any(c in s for c in ':"\n#[]{}'):
        return json.dumps(s)
    return s


def collect_sidebar_ids(items) -> list:
    pages = []

    def walk(entry, group_label=None):
        if isinstance(entry, str):
            pages.append({"type": "doc", "id": entry})
        elif isinstance(entry, dict):
            if entry.get("type") == "category":
                cat = {
                    "type": "category",
                    "label": entry["label"],
                    "items": [],
                }
                if "link" in entry and entry["link"].get("type") == "doc":
                    cat["root"] = entry["link"]["id"]
                for sub in entry.get("items", []):
                    if isinstance(sub, str):
                        cat["items"].append({"type": "doc", "id": sub})
                    elif isinstance(sub, dict) and sub.get("type") == "category":
                        cat["items"].append(walk_cat(sub))
                    else:
                        walk(sub)
                for sub in entry.get("items", []):
                    if isinstance(sub, dict) and sub.get("type") == "category":
                        continue
                    if isinstance(sub, str):
                        cat["items"].append({"type": "doc", "id": sub})
                return cat
        return None

    def walk_cat(entry):
        cat = {"type": "category", "label": entry["label"], "items": []}
        if "link" in entry and entry["link"].get("type") == "doc":
            cat["root"] = entry["link"]["id"]
        for sub in entry.get("items", []):
            if isinstance(sub, str):
                cat["items"].append({"type": "doc", "id": sub})
            elif isinstance(sub, dict) and sub.get("type") == "category":
                cat["items"].append(walk_cat(sub))
        return cat

    structure = []
    for entry in items:
        if isinstance(entry, str):
            structure.append({"type": "doc", "id": entry})
        elif isinstance(entry, dict) and entry.get("type") == "category":
            structure.append(walk_cat(entry))
    return structure


def id_to_mint_page(doc_id: str) -> str:
    global ID_MAP
    stem = ID_MAP.get(doc_id, doc_id)
    return mint_path(stem)


def nav_node_to_json(node) -> dict | str:
    if isinstance(node, str):
        return id_to_mint_page(node)
    if node.get("type") == "doc":
        return id_to_mint_page(node["id"])
    if node.get("type") == "category":
        group = {"group": node["label"], "pages": []}
        root_page = id_to_mint_page(node["root"]) if "root" in node else None
        if root_page:
            group["pages"].append(root_page)
        for item in node["items"]:
            if isinstance(item, dict) and item.get("type") == "category":
                group["pages"].append(nav_node_to_json(item))
            elif isinstance(item, str):
                page = id_to_mint_page(item)
                if page != root_page:
                    group["pages"].append(page)
        seen = set()
        deduped = []
        for p in group["pages"]:
            key = json.dumps(p, sort_keys=True) if isinstance(p, dict) else p
            if key in seen:
                continue
            seen.add(key)
            deduped.append(p)
        group["pages"] = deduped
        return group
    return node


def parse_sidebar_file() -> list:
    raw = json.loads(SIDEBARS.read_text())["docs"]

    def walk_cat(entry: dict) -> dict:
        cat = {"type": "category", "label": entry["label"], "items": []}
        if "link" in entry and entry["link"].get("type") == "doc":
            cat["root"] = entry["link"]["id"]
        for sub in entry.get("items", []):
            if isinstance(sub, str):
                cat["items"].append(sub)
            elif isinstance(sub, dict) and sub.get("type") == "category":
                cat["items"].append(walk_cat(sub))
        return cat

    structure = []
    for entry in raw:
        if isinstance(entry, str):
            structure.append(entry)
        elif isinstance(entry, dict) and entry.get("type") == "category":
            structure.append(walk_cat(entry))
    return structure


def build_tabs_from_sidebar(sidebar_items) -> list:
    tabs = []
    pending_standalone: list[str] = []

    def flush_intro():
        if pending_standalone and pending_standalone == ["design/index"]:
            tabs.append(
                {
                    "tab": "Introduction",
                    "groups": [
                        {
                            "group": "Overview",
                            "pages": [id_to_mint_page("design/index")],
                        }
                    ],
                }
            )
            pending_standalone.clear()
        elif pending_standalone:
            tabs.append(
                {
                    "tab": "More",
                    "groups": [
                        {
                            "group": "Additional topics",
                            "pages": [id_to_mint_page(p) for p in pending_standalone],
                        }
                    ],
                }
            )
            pending_standalone.clear()

    for entry in sidebar_items:
        if isinstance(entry, str):
            pending_standalone.append(entry)
        else:
            flush_intro()
            label = entry["label"]
            cat_json = nav_node_to_json(entry)
            tabs.append({"tab": label, "groups": [cat_json]})
    flush_intro()
    return tabs


def extension_nav_groups() -> list:
    core = sorted(
        p.relative_to(DOCS_SRC).as_posix()[:-3]
        for p in (DOCS_SRC / "development" / "extensions-core").glob("*.md")
    )
    contrib = sorted(
        p.relative_to(DOCS_SRC).as_posix()[:-3]
        for p in (DOCS_SRC / "development" / "extensions-contrib").glob("*.md")
    )
    return [
        {"group": "Core extensions", "pages": core},
        {"group": "Community extensions", "pages": contrib},
    ]


def mirror_sources():
    MIRROR.mkdir(parents=True, exist_ok=True)
    dest = MIRROR / "docs"
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(DOCS_SRC, dest)
    shutil.copy(SIDEBARS, MIRROR / "sidebars.json")


def main():
    global ID_MAP
    ID_MAP = build_id_map()
    mirror_sources()

    manifest = {"source": "https://github.com/apache/druid", "navigation": [], "pages": []}

    sidebar = parse_sidebar_file()
    converted = 0

    for md in DOCS_SRC.rglob("*.md"):
        rel = md.relative_to(DOCS_SRC).as_posix()
        stem = rel[:-3]
        text = md.read_text(encoding="utf-8", errors="replace")
        fm, body = parse_frontmatter(text)
        title = fm.get("title") or fm.get("sidebar_label") or Path(rel).stem.replace("-", " ").title()
        title = title.strip('"')

        body = convert_body(body, stem, title)

        out_path = PREVIEW / f"{stem}.mdx"
        out_path.parent.mkdir(parents=True, exist_ok=True)

        fm_lines = [f"title: {yaml_escape(title)}"]
        if fm.get("sidebar_label") and fm["sidebar_label"] != title:
            fm_lines.append(f"sidebarTitle: {yaml_escape(fm['sidebar_label'].strip('\"'))}")

        out_path.write_text(
            "---\n" + "\n".join(fm_lines) + "\n---\n\n" + body,
            encoding="utf-8",
        )
        converted += 1
        manifest["pages"].append(
            {
                "source_url": f"https://druid.apache.org/docs/latest/{stem}",
                "source_title": title,
                "normalized_path": f"/{stem}",
                "converted_file": f"{stem}.mdx",
                "status": "done",
                "notes": "",
            }
        )

    # Mark comparisons excluded
    for comp in (DOCS_SRC / "comparisons").glob("*.md"):
        stem = comp.relative_to(DOCS_SRC).as_posix()[:-3]
        manifest["pages"].append(
            {
                "source_url": f"https://druid.apache.org/docs/latest/{stem}",
                "normalized_path": f"/{stem}",
                "status": "excluded",
                "notes": "Not linked from Druid docs navigation or in-page links",
            }
        )

    # Copy assets
    assets_src = DOCS_SRC / "assets"
    assets_dest = PREVIEW / "images" / "druid-assets"
    if assets_src.exists():
        if assets_dest.exists():
            shutil.rmtree(assets_dest)
        shutil.copytree(assets_src, assets_dest)

    # Rewrite image paths in MDX
    for mdx in PREVIEW.rglob("*.mdx"):
        if "mstack" in str(mdx):
            continue
        t = mdx.read_text(encoding="utf-8")
        t2 = t.replace("](../assets/", "](/images/druid-assets/")
        t2 = t2.replace("./assets/", "/images/druid-assets/")
        if t2 != t:
            mdx.write_text(t2, encoding="utf-8")

    tabs = build_tabs_from_sidebar(sidebar)
    # Add extension groups to Configuration tab
    for tab in tabs:
        if tab["tab"] == "Configuration":
            tab["groups"].extend(extension_nav_groups())

    nav_out = PREVIEW / "scripts" / "generated-navigation.json"
    nav_out.write_text(json.dumps(tabs, indent=2))

    manifest_path = PREVIEW / "migration-manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2))

    print(f"Converted {converted} pages; tabs={len(tabs)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())