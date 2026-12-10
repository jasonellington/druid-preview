#!/usr/bin/env python3
"""Fix common link patterns after Druid migration."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MARKETING = {
    "/druid-powered": "https://druid.apache.org/druid-powered",
    "/community": "https://druid.apache.org/community/",
    "/libraries": "https://druid.apache.org/libraries",
    "/technology": "https://druid.apache.org/technology",
    "/use-cases": "https://druid.apache.org/use-cases",
    "/downloads": "https://druid.apache.org/downloads",
}

for mdx in ROOT.rglob("*.mdx"):
    if "mstack" in str(mdx):
        continue
    t = mdx.read_text(encoding="utf-8")
    orig = t
    t = t.replace("](/assets/", "](/images/druid-assets/")
    t = t.replace("(/assets/", "(/images/druid-assets/")
    t = t.replace("href=\"/assets/", "href=\"/images/druid-assets/")
    t = re.sub(
        r"\]\(/ingestion/migrate-from-firehose\)",
        "](/operations/migrate-from-firehose-ingestion)",
        t,
    )
    for path, url in MARKETING.items():
        t = t.replace(f"]({path})", f"]({url})")
        t = t.replace(f"]({path}/)", f"]({url})")
    if t != orig:
        mdx.write_text(t, encoding="utf-8")