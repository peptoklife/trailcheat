"""Closed seasons that no trail record holds, from the agency's own page: build_layers.py writes them on the motor trails they name, as a note that
js/ride.js reads ("State record: closed November 1 - March 31"). Only rules read at the source, with the address and the day.
    (whole name of the trail, days it is closed, squares it must be found in)"""
import re

TRAILS = [
    # Michigan. Open to ORVs April 1 to October 31: michigan.gov/dnr/things-to-do/orv-riding/silver-lake, read 27 Dec 2026
    ("Silver Lake ORV Area", "November 1 - March 31", "silverlake"),
    # Minnesota. "Normal season" on each trail's page, dnr.state.mn.us/ohv/trail_detail.html?id=(the number behind each line), read 27 Dec 2026. The real dates move with the
    # thaw. Firearms deer season closes some of them too: the pages give no dates for it. All year but for that: Huntersville, Spider Lake; Gilbert has hours of its own.
    ("Fort Ripley Trails", "November 1 - April 30", "huntersville"),                       # 10
    ("Miller-Black Bear Trail", "November 1 - April 30", "cuyuna"),                        # 72
    ("Miller Hills OHM Trail", "November 1 - April 30", "cuyuna"),                         # 78
    ("Mississippi River Northwood's Trail", "November 1 - April 30", "cuyuna"),            # 97
    ("Pine Center Trail", "November 1 - April 30", "cuyuna"),                              # 17
    ("Stony Spur II Trail", "November 1 - April 30", "towermn"),                           # 29
    ("Crow Wing Southern Loop", "November 2 - April 30", "cuyuna huntersville"),           # 74
    ("Forest Riders Trails", "November 2 - April 30", "itasca walkermn"),                  # 9
    ("Martineau Recreational Trails", "November 2 - April 30", "walkermn"),                # 14
    ("Round River Drive", "November 2 - April 30", "walkermn"),                            # 22
    ("Schoolcraft Trail( : Paul Bunyan State Forest)?", "November 2 - April 30", "itasca walkermn"),      # 50
    ("Smoky Hills", "November 2 - April 30", "itasca"),                                    # 96
    ("Snake Creek Trail", "November 2 - April 30", "whitewatermn"),                        # 21
    ("Trout Valley Trail", "November 2 - April 30", "whitewatermn"),                       # 34
    ("Straight Arrows Trail", "November 2 - April 30", "jaycooke"),                        # 37, "Nemadji State Forest OHM Trails", kept up by the Straight Arrow Enduro Riders
    ("Hovland Woods Trail", "November 2 - May 13", "hovland"),                             # 75
    ("Moose Run Trail", "November 2 - May 13", "silverbay"),                               # 66
    ("Moose Walk Trail", "November 2 - May 13", "twoharbors"),                             # 16
    ("Red Dot Trail( System)?", "November 2 - May 13", "twoharbors"),                      # 19
    ("Wild Country Trail", "November 2 - May 13", "twoharbors"),                           # 77
    ("Blind Lake Trail", "November 2 - May 14", "cuyuna"),                                 # 116, "Emily - Blind Lake Trail"
    ("Emily/Outing Trail", "November 2 - May 14", "cuyuna"),                               # 70
    ("Blind Lake Connector", "November 1 - May 14", "cuyuna"),                             # 60
    ("C.J. Ramstad/North Shore State Trail", "November 2 - May 23", "silverbay twoharbors"),      # 120
    ("Alborn-Pengilly Railroad Trail MS84.029", "December 1 - April 14", "duluth"),        # 3
    ("Genoa Trail", "December 1 - May 14", "towermn"),                                     # 46
    ("Southeast Minnesota Trail", "October 8 - May 14", "whitewatermn"),                   # 26, to the second Sunday of October: its earliest day
    ("Mesabi Mountain Trail", "March 15 - May 28", "towermn"),                             # 58, to the Friday before Memorial Day weekend: its latest day
    # Wisconsin. Open May 1 to March 14, a Forest Service trail (so not "State record"): fs.usda.gov/r09/chequamegon-nicolet/recreation/trails/flambeau-motorized-trail, read 27 Dec 2026
    ("Flambeau ATV 1(05|21) .*", "Closed March 15 - April 30", "clamlake"),
]


def put(feats, area):
    for name, days, squares in TRAILS:
        if area not in squares.split():
            continue
        note = days if days.startswith("Closed") else "State record: closed " + days
        hit = [f["properties"] for f in feats if f["properties"].get("motor") and f["properties"].get("by") and re.fullmatch(name, f["properties"].get("name") or "", re.I)]
        if not hit:
            raise SystemExit(f"{area}: no motor trail named {name}, but tools/seasons.py has a season for it")
        for p in hit:
            if note not in (p.get("note") or ""):
                p["note"] = (p["note"] + ". " if p.get("note") else "") + note
    return feats
