"""Compares every patrol number on the ski pages with data/ski_patrol.json, read on the resorts' own pages: none may sit on the wrong mountain.
    python3 tools/check_ski_patrol.py"""
import collections
import json
import os
import re
import sys
from html import unescape
from urllib.parse import urlsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TWO = [{"bear-mountain", "snow-summit"}, {"sun-valley-bald-mountain", "sun-valley-dollar-mountain"}]          # one resort, one patrol


def main():
    with open(os.path.join(ROOT, "data", "ski_patrol.json")) as f:
        want = json.load(f)
    bad, seen, own, told, found, none = [], collections.defaultdict(set), 0, [], 0, []
    for slug in sorted(os.listdir(os.path.join(ROOT, "ski"))):
        path = os.path.join(ROOT, "ski", slug, "index.html")
        if not os.path.exists(path):
            continue
        with open(path) as f:
            m = re.search(r"<p>Ski Patrol: (.*?)</p>", f.read(), re.S)
        if not m:
            if slug in want:
                bad.append(f"{slug}: no line about the ski patrol")
            continue
        tel = re.search(r'<a class="tel"[^>]*href="tel:\+1(\d{10})(?:,(\d+))?">([^<]+)</a>', m[1])
        if not tel:
            none.append(slug)
            if slug in want or 'class="tel"' in m[1]:
                bad.append(f"{slug}: the number is missing or cannot be dialed")
            continue
        found += 1
        if re.sub(r"\D", "", tel[3]) != tel[1] + (tel[2] or ""):
            bad.append(f"{slug}: shows {tel[3]} and dials {tel[1]} {tel[2] or ''}")
        seen[tel[1]].add(slug)
        q = want.get(slug)
        if not q:
            continue
        own += 1
        page = re.search(r', from <a href="([^"]+)"', m[1])
        if q["number"].replace("-", "") != tel[1] or q.get("ext") != tel[2]:
            bad.append(f"{slug}: {tel[3]} on the page, {q['number']} in the list")
        if not page or unescape(page[1]) != q["page"]:
            bad.append(f"{slug}: not the address of the list")
        if f"read {q['read']}" not in m[1] or "min-height:44px" not in tel[0] or 'href="tel:911"' not in m[1] or ("words" in q) != ("The resort writes" in m[1]):
            bad.append(f"{slug}: day, size, 911 or the resort's words")
        told.append(f"{slug:24} {tel[3]:26} {urlsplit(q['page']).netloc}")
    for n, s in seen.items():
        if len(s) > 1 and s not in TWO:
            bad.append(f"{n} is on {', '.join(sorted(s))}")
    print("\n".join(told))
    print(f"{found} pages with a number, {own} of them from the list ({len(want) - own} of the list have no page here yet), {len(none)} without: {', '.join(none)}")
    print("\n".join(bad) or "Every number is right")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
