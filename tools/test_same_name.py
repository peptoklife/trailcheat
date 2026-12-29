"""Is a name the same name in Search (bare() in js/map.js) and in tools/check_permits.py? Every name of the lists here, and the forms
people type.   python3 tools/test_same_name.py"""
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_permits

ROOT = check_permits.ROOT
SAME = [("Sault Ste. Marie", "Sault Sainte Marie", "SAULT ST. MARIE", "sault ste marie"), ("St.Joe", "Saint Joe", "St Joe"), ("Mt. Whitney", "Mount Whitney", "Mnt Whitney", "MtWhitney"),
        ("Coeur d'Alene", "Coeur d\u2019Alene", "COEUR D`ALENE"), ("8th St", "8th Street"), ("5 Mile Pass", "Five Mile Pass"), ("Fins & Things", "Fins and Things", "fins&things"),
        ("Monta\u00f1a de Oro", "Montana de Oro"), ("Old Trl", "old  trail "), ("Kelly\\Coffeepot", "KellyCoffeepot"), ("Hatfield-McCoy", "Hatfield\u2013McCoy", "hatfield mccoy")]
APART = [("St. Joe", "Joe"), ("Main St", "Main Saint"), ("Mount", "Mt Hood"), ("15 Mile", "Five Mile")]


def main():
    names = {n for group in SAME + APART for n in group} | {"13 Curves", "0 Road", "Stone St", "First St. Pond", "a\u00a0b", "\u0130zmir", " & ", "St.", "Ste", "12 Mile", "Fort St. James", "St\ufeffJoe", "a\u0085b", "a\x1cb", "a\u3000b", "a\u2009 b"}
    for file in ("names", "towns", "famous"):
        with open(os.path.join(ROOT, "layers", file + ".json"), encoding="utf-8") as f:
            names |= {r[0] for rows in json.load(f).values() for r in rows}
    with open(os.path.join(ROOT, "layers", "permits.json"), encoding="utf-8") as f:
        names |= {n for h in json.load(f)["hikes"] for n in h["names"] + h.get("not", []) + h.get("land", [])}
    names = sorted(names)
    script = r"""const fs = require('fs'), src = fs.readFileSync(process.argv[1], 'utf8');
const bare = new Function(src.match(/\n  function bare\([^]*?\n  }\n/)[0] + 'return bare;')();
process.stdout.write(JSON.stringify(JSON.parse(fs.readFileSync(0, 'utf8')).map(bare)));"""
    out = subprocess.run(["node", "-e", script, os.path.join(ROOT, "js", "map.js")], input=json.dumps(names), capture_output=True, text=True, check=True)
    there = dict(zip(names, json.loads(out.stdout)))
    wrong = [(n, there[n], check_permits.bare(n)) for n in names if there[n] != check_permits.bare(n)]
    wrong += [("not one name", *g) for g in SAME if len({there[n] for n in g}) > 1] + [("one name", *g) for g in APART if len({there[n] for n in g}) == 1]
    for w in wrong[:20]:
        print("WRONG", w)
    print(f"same names: {len(names) - len(wrong)} of {len(names)} alike in Search and check_permits.py")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
