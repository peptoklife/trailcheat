"""Make trailcheat.com/sources (sources/index.html) from the one list in tools/sources.py.

    python3 tools/build_sources.py            write the page
    python3 tools/build_sources.py --check    write nothing; fail when the page differs from the list, when a tool or script asks a host
                                              that no entry names, or when the map has an area in a state with no entry

Never edit the page by hand: the next run writes over it. A new source: read its terms on its own page, then add it to sources.py.
"""
import glob
import html
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import areas
import build_state_pages
from sources import GROUPS, NATIONAL_ONLY, NOT_SOURCES, READ, SOURCES, STATES

ROOT = build_state_pages.ROOT
PAGE = os.path.join(ROOT, "sources", "index.html")
CODE = ("tools/*.py", "js/*.js", "sw.js", "vercel.json", "ski/app/**/*.js")
URL = re.compile(r"https?://([a-z0-9][a-z0-9.-]*\.[a-z]{2,})(/[^\s\"'`<>)]*)?", re.I)
HOSTED = re.compile(r"services\d*\.arcgis\.com$")
esc = html.escape


def known():
    """The entries whose tool is here."""
    return [s for s in SOURCES if not s["needs"] or os.path.exists(os.path.join(ROOT, s["needs"]))]


def listed():
    """The states that layers/areas.json has a square in."""
    with open(os.path.join(ROOT, "layers", "areas.json")) as f:
        return {st for a in json.load(f) for st in a["states"]}


def shown():
    """The entries on the page: a state's tool can be here before its first square is, and then nothing on the map comes from it yet."""
    here = listed()
    return [s for s in known() if not s["needs"] or s["group"] not in STATES or s["group"] in here]


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def link(url, words):
    out = "" if url.startswith("/") else ' target="_blank" rel="noopener"'
    return f'<a href="{esc(url)}"{out}>{words}</a>'


def entry(s):
    terms = esc(s["terms"]) + (f' {link(s["at"], "Read the terms")}' if s["at"] else "")
    rows = [("Used for", esc(s["use"])), ("Terms", terms), ("Credit", esc(s["credit"])), ("Our copy", esc(s["copy"]))]
    if s["changed"]:
        rows.append(("Changed", esc(s["changed"])))
    return (f'  <section class="source" id="{s["id"]}">\n    <h3>{link(s["link"], esc(s["name"]))}</h3>\n    <dl>\n'
            + "\n".join(f"      <div><dt>{k}</dt><dd>{v}</dd></div>" for k, v in rows) + "\n    </dl>\n  </section>")


def build():
    here = shown()
    groups = [(k, name, [s for s in here if s["group"] == k]) for k, name in GROUPS]
    groups = [g for g in groups if g[2]]
    jump = "\n".join(f'    <a href="#{slug(n)}">{esc(n)}</a>' for _, n, _ in groups)
    parts = "\n\n".join(f'  <h2 id="{slug(n)}">{esc(n)}</h2>\n' + "\n".join(entry(s) for s in some) for _, n, some in groups)
    body = f"""
  <h1>Sources</h1>
  <p>Trailcheat is put together from public records and open data. This page names every source, with a link to it, what the map uses it for, its terms, and the date of our copy. Thank you to everyone who makes these records and shares them.</p>
  <p>Trailcheat is a free volunteer service. It is not connected with any of these agencies, companies or ski areas, and none of them has checked or approved it. The terms were read on {READ}.</p>
  <div class="callout">
    <strong>If you use or share these maps</strong>
    <ul>
      <li>They cost nothing to view, download and print. Keep the credits on them.</li>
      <li>Each source keeps its own terms, and they go with its data. A few limit what you may do: Colorado’s parcel data may not be resold, for example, and data from OpenStreetMap and Mono County has to stay under the same open license.</li>
      <li>Where a source states no terms, ask that agency before you use its data for anything of your own.</li>
      <li>None of this is a legal record. For what is open or legal today, ask whoever manages the land.</li>
    </ul>
  </div>
  <nav class="region-links" aria-label="Sources by group">
{jump}
  </nav>

{parts}

  <p class="small">Is something missing, or credited in the wrong way? {link("https://github.com/peptoklife/trailcheat/issues", "Tell us on GitHub")}.</p>
  <p><a class="btn" href="/map">Open the map</a> <a class="btn" href="/#map-notes">Notes on the whole map</a></p>
"""
    page = build_state_pages.page("sources", "Sources: where the Trailcheat maps come from",
                                  "Every source of the Trailcheat trail maps, with links, licenses, credits and the date of each copy.",
                                  [("Trailcheat", ""), ("Sources", "sources")], body)
    return page.replace("Made by tools/build_state_pages.py", "Made by tools/build_sources.py from tools/sources.py")


def hosts():
    """Every host the code names: {host: files}. ArcGIS Online serves many agencies from one host: there the organisation and service count."""
    found = {}
    for pattern in CODE:
        for path in glob.glob(os.path.join(ROOT, pattern), recursive=True):
            name = os.path.relpath(path, ROOT)
            if name in ("tools/sources.py", "tools/build_sources.py", "tools/check_first.py"):      # the last: agencies' pages for people to open, no data
                continue
            with open(path, encoding="utf-8", errors="ignore") as f:
                text = f.read()
            if name == "js/map.js":         # links to the ski areas' own pages
                text = re.sub(r"report: *'[^']*'", "", text)
            if name == "tools/import_ski.py":      # the same
                text = re.sub(r"(?m)^REPORTS = .*$", "", text)
            for m in URL.finditer(text):
                host, rest = m[1].lower(), (m[2] or "").split("?")[0].strip("/").split("/")
                if HOSTED.search(host):
                    host += "/" + rest[0]
                    service = rest[4] if len(rest) > 4 else ""
                    host += "/" + service if service and not re.search(r"[{%$]", service) else ""
                found.setdefault(host, set()).add(name)
    return found


def problems():
    bad = []
    named = [h for s in known() for h in s["hosts"]]
    for host, files in sorted(hosts().items()):
        if host not in NOT_SOURCES and not any(host == n or host.startswith(n + "/") or n.startswith(host + "/") for n in named):      # the last: the code fills the service in later
            bad.append(f"no entry in tools/sources.py names {host} ({', '.join(sorted(files))})")
    on_map = {st for a in areas.AREAS.values() for st in a.get("states", ("OR",))}
    path = os.path.join(ROOT, "layers", "areas.json")
    if os.path.exists(path):
        with open(path) as f:
            on_map |= {st for a in json.load(f) for st in a["states"]}
    for st in sorted(on_map - NATIONAL_ONLY - {s["group"] for s in known()}):
        bad.append(f"the map has an area in {st}, but no source for that state" + ("" if st in STATES else " (add the state to GROUPS too)"))
    ids = [s["id"] for s in shown()] + [slug(n) for _, n in GROUPS]
    bad += [f"two things on the page are called #{i}" for i in sorted({i for i in ids if ids.count(i) > 1})]
    for s in SOURCES:
        if s["group"] not in dict(GROUPS) or s["mark"] not in ("allowed", "conditions", "not stated") or not all(s[k] for k in ("name", "link", "use", "terms", "credit", "copy")):
            bad.append(f"the entry {s['id']} is not complete")
    pages = [p for p in ("index.html", "map.html", "downloads.html") if os.path.exists(os.path.join(ROOT, p))] + [os.path.relpath(p, ROOT) for p in glob.glob(os.path.join(ROOT, "js", "*.js"))]
    for p in pages:
        with open(os.path.join(ROOT, p), encoding="utf-8") as f:
            for i in re.findall(r"/sources#([a-z0-9-]+)", f.read()):
                if i not in ids:
                    bad.append(f"{p} links to /sources#{i}, which is not on the page")
    return bad


def main():
    page, bad = build(), problems()
    if "--check" in sys.argv:
        old = open(PAGE, encoding="utf-8").read() if os.path.exists(PAGE) else ""
        if old != page:
            bad.append("sources/index.html is not what the list makes: run python3 tools/build_sources.py")
    else:
        os.makedirs(os.path.dirname(PAGE), exist_ok=True)
        with open(PAGE, "w", encoding="utf-8") as f:
            f.write(page)
        print(f"sources/index.html: {len(shown())} sources")
    for b in bad:
        print("PROBLEM:", b)
    if bad:
        raise SystemExit(1)
    if "--check" in sys.argv:
        print(f"sources: {len(shown())} entries, every host and state named")


if __name__ == "__main__":
    main()
