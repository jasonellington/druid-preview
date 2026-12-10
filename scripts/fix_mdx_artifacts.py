#!/usr/bin/env python3
"""Post-conversion fixes for Druid MDX. Run from preview root."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ADMON = {"note", "info", "tip", "warning", "danger", "caution"}


def convert_admonitions(text: str) -> str:
    lines = text.split("\n")
    out = []
    i = 0
    while i < len(lines):
        line = lines[i]
        m = re.match(r"^:::([a-zA-Z]+)\s*(.*)$", line.strip())
        if m and m.group(1).lower() in ADMON:
            kind = m.group(1).lower()
            title = m.group(2).strip()
            tag = {"tip": "Check", "caution": "Warning", "note": "Note", "info": "Info", "warning": "Warning", "danger": "Danger"}[kind]
            i += 1
            block = []
            while i < len(lines) and lines[i].strip() != ":::":
                block.append(lines[i])
                i += 1
            if i < len(lines):
                i += 1
            inner = "\n".join(block).strip()
            if title:
                out.append(f'<{tag} title="{title}">')
            else:
                out.append(f"<{tag}>")
            out.append(inner)
            out.append(f"</{tag}>")
            out.append("")
            continue
        out.append(line)
        i += 1
    return "\n".join(out)


for mdx in ROOT.rglob("*.mdx"):
    if "mstack" in str(mdx):
        continue
    t = mdx.read_text(encoding="utf-8")
    orig = t
    t = convert_admonitions(t)
    t = t.replace("<Tip>", "<Check>").replace("</Tip>", "</Check>")
    t = t.replace("{{DRUIDVERSION}}", "`DRUIDVERSION`")
    t = t.replace("{{MILESTONE}}", "`MILESTONE`")
    t = t.replace("\\{\\{DRUIDVERSION\\}\\}", "`DRUIDVERSION`")
    t = re.sub(r"\{\{([^}]+)\}\}", r"`\1`", t)
    def html_comment_to_mdx(m):
        body = m.group(1).strip()
        return "{/* " + body.replace("*/", "") + " */}"

    t = re.sub(r"<!--(.*?)-->", html_comment_to_mdx, t, flags=re.DOTALL)
    if t != orig:
        mdx.write_text(t, encoding="utf-8")
        print("fixed", mdx.relative_to(ROOT))