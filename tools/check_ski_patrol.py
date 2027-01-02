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
TWO = [{"bear-mountain", "snow-summit"}, {"sun-valley-bald-mountain", "sun-valley-dollar-mountain"}, {"killington", "pico"}]          # one resort, one patrol


def main():
    with open(os.path.join(ROOT, "data", "ski_patrol.json")) as f:
        want = json.load(f)
    bad, seen, own, told, found, none = [], collections.defaultdict(set), 0, [], 0, []
    with open(os.path.join(ROOT, "js", "map.js")) as f:
        ours = re.findall(r"\{ id: '([^']+)'", f.read().split("var SKI = [", 1)[1].split("var BACKCOUNTRY", 1)[0])
    for slug in ours:
        path = os.path.join(ROOT, "ski", slug, "index.html")
        if not os.path.exists(path):
            bad.append(f"{slug}: no page")
            continue
        with open(path) as f:
            m = re.search(r"<p>Ski Patrol: (.*?)</p>", f.read(), re.S)
            f.seek(0)
            if "number" in want.get(slug, {}) and re.search(r"No ski patrol phone number|No phone number of the ski patrol", f.read()):
                bad.append(f"{slug}: a number, and the words that none was found")
        if not m:
            if slug in want:
                bad.append(f"{slug}: no line about the ski patrol")
            continue
        if 'href="tel:911"' not in m[1]:
            bad.append(f"{slug}: 911 is missing or cannot be dialed")
        links = re.findall(r'(<a class="tel"[^>]*href="tel:\+1(\d{10})(?:,(\d+))?">([^<]+)</a>)', m[1])
        tel = links and links[0]
        if not tel:
            none.append(slug)
            q = want.get(slug, {})
            if "number" not in q and any(x not in unescape(m[1]) for x in [q.get("asks", ""), q.get("page", ""), q.get("read", ""), *q.get("more", [])]):
                bad.append(f"{slug}: the resort's own words, their page or the day are missing")
            if "number" in q or 'class="tel"' in m[1]:
                bad.append(f"{slug}: the number is missing or cannot be dialed")
            continue
        found += 1
        if slug not in want:
            bad.append(f"{slug}: {tel[3]} has no page and no day (data/ski_patrol.json)")
        for x in links:
            if re.sub(r"\D", "", x[3]) != x[1] + x[2]:
                bad.append(f"{slug}: shows {x[3]} and dials {x[1]} {x[2]}")
            seen[x[1]].add(slug)
        q = want.get(slug)
        if not q:
            continue
        if "number" not in q:
            bad.append(f"{slug}: {tel[3]} on the page, and the list says it has no number")
            continue
        own += 1
        page = re.search(r', from <a href="([^"]+)"', m[1])
        if q["number"].replace("-", "") != tel[1] or q.get("ext", "") != tel[2] or [n[1].replace("-", "") + "".join(n[2:]) for n in q.get("also", [])] != [x[1] + x[2] for x in links[1:]]:
            bad.append(f"{slug}: {tel[3]} on the page, {q['number']} in the list")
        for name, n, *ext in ([[q["label"], q["number"], *([q["ext"]] if "ext" in q else [])]] if "label" in q else []) + q.get("also", []):          # each side with its own number
            if not re.search(re.escape(name) + r' <a class="tel"[^>]*href="tel:\+1' + ",".join([n.replace("-", ""), *ext]) + '"', m[1]):
                bad.append(f"{slug}: {n} does not stand beside {name}")
        if not page or unescape(page[1]) != q["page"]:
            bad.append(f"{slug}: not the address of the list")
        if f"read {q['read']}" not in m[1] or "min-height:44px" not in tel[0] or 'href="tel:911"' not in m[1] or ("The resort writes: “" + q.get("words", q.get("asks", "")) + ".”" if "words" in q or "asks" in q else "") not in m[1] \
                or ("words" in q or "asks" in q) != ("The resort writes" in m[1]) or ("first911" in q) != ("call 911 first, then patrol" in m[1]):
            bad.append(f"{slug}: day, size, 911 or the resort's words")
        told.append(f"{slug:24} {tel[3]:26} {urlsplit(q['page']).netloc}")
    for n, s in seen.items():
        if len(s) > 1 and s not in TWO:
            bad.append(f"{n} is on {', '.join(sorted(s))}")
    print("\n".join(told))
    print(f"{found} pages with a number, {own} of them from the list ({sum("number" in q for q in want.values()) - own} of the list have no page here yet), {len(none)} without: {', '.join(none)}")
    print("\n".join(bad) or "Every number is right")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
