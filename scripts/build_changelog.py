"""Wrap each version section of release-info/upgrade-notes.mdx in a Mintlify <Update>.

The label is the version, the description is its GitHub release date
(https://github.com/apache/druid/releases), and the tags are the version's subsections
(Upgrade notes, Incompatible changes, Deprecations), which drive the changelog filters.
The text inside each section does not change. Also writes snippets/release-dates.json for
the home page. Re-running is safe: wrapped sections are left alone.
"""
import json
import re
import urllib.request
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "release-info" / "upgrade-notes.mdx"
DATES = ROOT / "snippets" / "release-dates.json"


def release_dates():
    dates, page = {}, 1
    while True:
        url = f"https://api.github.com/repos/apache/druid/releases?per_page=100&page={page}"
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "druid-preview"})) as r:
            batch = json.load(r)
        if not batch:
            return dates
        for rel in batch:
            version = rel["tag_name"].removeprefix("druid-")
            dates[version] = rel["published_at"][:10]
        page += 1


def human(iso):
    d = datetime.strptime(iso, "%Y-%m-%d")
    return f"{d.strftime('%B')} {d.day}, {d.year}"


def main():
    dates = release_dates()
    DATES.parent.mkdir(exist_ok=True)
    DATES.write_text(json.dumps(dict(sorted(dates.items(), key=lambda kv: kv[1], reverse=True)), indent=2) + "\n")

    text = PAGE.read_text()
    if "<Update " in text:
        print("already wrapped; release dates refreshed")
        return
    fm_end = text.index("---", 3) + 3
    head, body = text[:fm_end], text[fm_end:]
    parts = re.split(r"(?m)^## (.+?)\s*$", body)
    out = [parts[0].rstrip() + "\n"]
    for version, section in zip(parts[1::2], parts[2::2]):
        version = version.strip()
        tags = []
        for h in re.findall(r"(?m)^### (.+?)\s*$", section):
            h = h.strip()
            if h not in tags:
                tags.append(h)
        attrs = [f'label="{version}"']
        if version in dates:
            attrs.append(f'description="{human(dates[version])}"')
        if tags:
            attrs.append("tags={[" + ", ".join(json.dumps(t) for t in tags) + "]}")
        out.append(f"\n<Update {' '.join(attrs)}>\n{section.strip()}\n\n</Update>\n")
    PAGE.write_text(head.replace("title: Upgrade notes", "title: Upgrade notes\nrss: true", 1) + "".join(out))
    print(f"wrapped {len(parts[1::2])} versions; {sum(v in dates for v in parts[1::2])} with release dates")


if __name__ == "__main__":
    main()
