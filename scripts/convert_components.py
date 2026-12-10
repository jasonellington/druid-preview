"""Post-migration component conversions for the Druid preview.

1. Tab labels: the migration titled every <Tab> with the Docusaurus TabItem `value`
   ("1", "2", ...). Restore the `label` from the source Markdown, matched in order per file.
   Tab sets whose tabs each hold exactly one code block become <CodeGroup>s.
2. <details><summary>X</summary> ... </details>  ->  <Accordion title="X"> ... </Accordion>
3. Callouts with a `title` prop (ignored by Mintlify) get the title as a bold lead-in.
4. Version placeholders mangled by the migration become {{DRUIDVERSION}} (docs.json variable).
5. Numbered procedures (tutorial pages, or lists introduced by a line about steps) become <Steps>.

Usage: python3 scripts/convert_components.py <path-to-apache-druid-checkout>/docs
The page text does not change apart from these wrappers, labels and placeholders.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {"mstack", "node_modules", "scripts", "snippets", "overview"}
VERSION_SKIP = {"release-info/release-notes.mdx"}

TABITEM = re.compile(r"<TabItem\b([^>]*)>")
ATTR = re.compile(r'(\w+)="([^"]*)"')
TABS_BLOCK = re.compile(r"^([ \t]*)<Tabs>\n(.*?)^\1</Tabs>[ \t]*$", re.S | re.M)
TAB = re.compile(r'^([ \t]*)<Tab title="([^"]*)">\n(.*?)^\1</Tab>[ \t]*\n?', re.S | re.M)
FENCE_ONLY = re.compile(r"^\s*(```+)([^\n]*)\n(.*?)\n[ \t]*\1[ \t]*\s*$", re.S)
DETAILS = re.compile(r"<details>\s*<summary>\s*(.*?)\s*</summary>", re.S)
CALLOUT_TITLE = re.compile(r'<(Info|Note|Warning|Tip|Check|Danger) title="\[?([^"\]]*)\]?">\n')


def source_labels(src_docs: Path, rel: str):
    stem = rel[:-4]
    for ext in (".md", ".mdx"):
        p = src_docs / (stem + ext)
        if p.exists():
            labels = []
            for m in TABITEM.finditer(p.read_text()):
                attrs = dict(ATTR.findall(m.group(1)))
                labels.append(attrs.get("label") or attrs.get("value") or "")
            return labels
    return None


def fence_title(info: str, title: str) -> str:
    parts = info.strip().split()
    lang = (parts[0] if parts else "text").lower()
    rest = [p for p in parts[1:]]
    return " ".join([lang, title] + rest)


def convert_tabs(text: str, labels):
    counter = {"i": 0}

    def fix_tab_titles(block: str) -> str:
        def repl(m):
            i = counter["i"]
            counter["i"] += 1
            label = labels[i] if i < len(labels) else m.group(2)
            return f'{m.group(1)}<Tab title="{label}">\n{m.group(3)}{m.group(1)}</Tab>\n'
        return TAB.sub(repl, block)

    def tabs_repl(m):
        indent, body = m.group(1), m.group(2)
        body = fix_tab_titles(body)
        tabs = list(TAB.finditer(body))
        fences = [FENCE_ONLY.match(t.group(3)) for t in tabs]
        if tabs and all(fences):
            out = [f"{indent}<CodeGroup>"]
            for t, f in zip(tabs, fences):
                fence, info, code = f.group(1), f.group(2), f.group(3)
                out.append(f"{indent}{fence}{fence_title(info, t.group(2))}\n{code}\n{indent}{fence}")
            out.append(f"{indent}</CodeGroup>")
            return "\n".join(out)
        return f"{indent}<Tabs>\n{body}{indent}</Tabs>"

    return TABS_BLOCK.sub(tabs_repl, text), counter["i"]


def convert_details(text: str) -> str:
    def repl(m):
        title = re.sub(r"\s+", " ", m.group(1)).replace('"', "&quot;")
        return f'<Accordion title="{title}">'
    text = DETAILS.sub(repl, text)
    return text.replace("</details>", "</Accordion>")


def convert_callout_titles(text: str) -> str:
    return CALLOUT_TITLE.sub(lambda m: f"<{m.group(1)}>\n**{m.group(2)}**\n\n", text)


def convert_version(text: str) -> str:
    text = text.replace("`DRUIDVERSION`", "{{DRUIDVERSION}}")
    return text.replace("\\{\\{DRUIDVERSION}}", "{{DRUIDVERSION}}")


ITEM = re.compile(r"^(\d+)\. (.*)$")
LAZY_STOP = ("#", "<", "|", "```", "- ", "* ", "{/*")


def convert_steps(text: str, procedural_page: bool) -> str:
    """Top-level numbered procedures become <Steps>. A list qualifies when it has two or more
    items numbered from 1 and either sits on a tutorial page or follows a line that mentions steps."""
    lines = text.split("\n")
    out, i, in_fence = [], 0, False
    while i < len(lines):
        line = lines[i]
        if line.startswith("```"):
            in_fence = not in_fence
        m = None if in_fence else ITEM.match(line)
        if not m or m.group(1) != "1":
            out.append(line)
            i += 1
            continue
        lead = next((l for l in reversed(out) if l.strip()), "")
        items, j, expected = [], i, 1
        while j < len(lines):
            cur = lines[j]
            mm = ITEM.match(cur)
            if mm and int(mm.group(1)) == expected:
                items.append({"width": len(mm.group(1)) + 2, "lines": [mm.group(2)]})
                expected += 1
            elif cur.strip() == "":
                items[-1]["lines"].append("")
            elif cur.startswith((" ", "\t")):
                w = items[-1]["width"]
                stripped = cur[w:] if cur[:w].strip() == "" else cur.lstrip()
                items[-1]["lines"].append(stripped)
            elif items[-1]["lines"][-1].strip() and not cur.startswith(LAZY_STOP):
                items[-1]["lines"].append(cur)
            else:
                break
            j += 1
        tail = []
        while items[-1]["lines"] and items[-1]["lines"][-1] == "":
            items[-1]["lines"].pop()
            tail.append("")
        body_fences = sum(l.lstrip().startswith("```") for it in items for l in it["lines"])
        qualifies = len(items) >= 2 and body_fences % 2 == 0 and (
            procedural_page or re.search(r"\bsteps?\b", lead, re.I))
        if not qualifies:
            out.extend(lines[i:j])
            i = j
            continue
        out.append("<Steps>")
        for it in items:
            while it["lines"] and it["lines"][-1] == "":
                it["lines"].pop()
            out.append("<Step>")
            out.extend(it["lines"])
            out.append("</Step>")
        out.append("</Steps>")
        out.extend(tail)
        i = j
    return "\n".join(out)


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    src_docs = Path(sys.argv[1])
    changed = 0
    for path in sorted(ROOT.rglob("*.mdx")):
        rel = path.relative_to(ROOT).as_posix()
        if rel.split("/")[0] in SKIP_DIRS:
            continue
        text = original = path.read_text()
        if '<Tab title="' in text and re.search(r'<Tab title="\d+">', text):
            labels = source_labels(src_docs, rel)
            n_tabs = len(re.findall(r'<Tab title="', text))
            if labels is None or len(labels) != n_tabs:
                print(f"SKIP tabs {rel}: {n_tabs} tabs, source labels {labels and len(labels)}")
            else:
                text, seen = convert_tabs(text, labels)
                if seen != n_tabs:
                    print(f"WARN {rel}: matched {seen} of {n_tabs} tabs")
        if "<details" in text:
            text = convert_details(text)
            if text.count("<Accordion") != text.count("</Accordion>"):
                print(f"WARN {rel}: unbalanced Accordion tags")
        text = convert_callout_titles(text)
        if "<Steps>" not in text:
            text = convert_steps(text, rel.startswith("tutorials/"))
        if rel not in VERSION_SKIP:
            text = convert_version(text)
        if text != original:
            path.write_text(text)
            changed += 1
    print(f"{changed} files changed")


if __name__ == "__main__":
    main()
