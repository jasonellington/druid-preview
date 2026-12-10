#!/usr/bin/env python3
"""Fix corrupted anchor links like ](#foo] from migration."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
pat = re.compile(r"\]\((#[^)\]]+)\]")

for mdx in ROOT.rglob("*.mdx"):
    if "mstack" in str(mdx):
        continue
    t = mdx.read_text(encoding="utf-8")
    t2 = pat.sub(r"](\1)", t)
    if t2 != t:
        mdx.write_text(t2, encoding="utf-8")
        print("fixed", mdx.relative_to(ROOT))