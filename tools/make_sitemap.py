"""Write sitemap.xml: the pages search engines may list. Run it after a page (tools/build_state_pages.py) or a ski map is added or taken away.

    python3 tools/make_sitemap.py

Only public pages with their clean address: no map positions, no visitor links (they sit after a # and never reach a server).
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://trailcheat.com/"
sys.path.insert(0, os.path.join(ROOT, "tools"))
import build_state_pages


def main():
    ski = sorted(d for d in os.listdir(os.path.join(ROOT, "ski")) if os.path.exists(os.path.join(ROOT, "ski", d, "index.html")))
    places = build_state_pages.paths()            # /places, the states and their places (tools/build_state_pages.py)
    missing = [p for p in places if not os.path.exists(os.path.join(ROOT, p, "index.html"))]
    if missing:
        raise SystemExit("run tools/build_state_pages.py first: no page yet for " + ", ".join(missing))
    pages = ["", "map", "downloads", "sources"] + places + ["ski/" + d for d in ski]
    with open(os.path.join(ROOT, "sitemap.xml"), "w") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                + "".join(f"  <url><loc>{SITE}{p}</loc></url>\n" for p in pages) + "</urlset>\n")
    print(len(pages), "pages")


if __name__ == "__main__":
    main()
