#!/usr/bin/env python3
"""Fetch SeanL128's public contribution calendar and the primary languages of
his public repos (no token needed); write data/contributions.json. Stdlib only."""

import json
import pathlib
import re
import urllib.request

USER = "SeanL128"
OUT = pathlib.Path(__file__).resolve().parent.parent / "data" / "contributions.json"

url = f"https://github.com/users/{USER}/contributions"
req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
html = urllib.request.urlopen(req, timeout=30).read().decode()
days = {}
for m in re.finditer(r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*data-level="(\d)"', html):
    days[m.group(1)] = int(m.group(2))
total_m = re.search(r"([\d,]+)\s+contributions?\s+in the last year", html)
if not days:
    raise SystemExit("no contribution cells parsed - GitHub markup may have changed")
# Languages shipped: primary language of each public, non-fork, non-archived
# repo, most repos first, ties broken by total repo size.
api = f"https://api.github.com/users/{USER}/repos?type=owner&per_page=100"
req = urllib.request.Request(api, headers={"User-Agent": "profile-refresh", "Accept": "application/vnd.github+json"})
repos = json.load(urllib.request.urlopen(req, timeout=30))
langs = {}
for r in repos:
    if r["fork"] or r["archived"] or r["private"] or not r["language"]:
        continue
    n, size = langs.get(r["language"], (0, 0))
    langs[r["language"]] = (n + 1, size + r["size"])
languages = sorted(langs, key=lambda k: (-langs[k][0], -langs[k][1]))[:4]
if not languages:
    raise SystemExit("no public repo languages found")
OUT.parent.mkdir(exist_ok=True)
OUT.write_text(json.dumps({"days": days, "total": total_m.group(1) if total_m else None, "languages": languages}))
print(f"wrote contributions.json ({len(days)} days)")
