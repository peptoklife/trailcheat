---
name: ski-map
description: Make, bring in, check or fix a ski mountain's 3D map on Trailcheat. Use for every new ski area, and whenever something looks missing or wrong on one (lifts, stations, towers, buildings, signs).
---

# A ski mountain on Trailcheat

The map itself is made in the ski project on the owner's computer (its `NEW-RESORT.md`, top to bottom), then brought in here with
`tools/import_ski.py`. Never edit `ski/` by hand. The rules about ski maps in `CLAUDE.md` hold. This page lists what went wrong before, so it is checked on every mountain.

## Every lift, both ends
- [ ] A station stands at the bottom AND the top. OpenStreetMap maps few of them (Bogus Basin: 5 of 22), so `tools/ski_cable.js` draws a usual one wherever
      no mapped building stands (`properties.housed`, set by `import_ski.py`). Moving carpets have none.
- [ ] The cable is straight from tower to tower, runs into the station, and does not sag through the hill. Real towers are used where they are mapped.
- [ ] Seats, type and name match the resort's own lift list.

## Buildings
OpenStreetMap alone is not enough: Bogus Basin lacked about ten real buildings.
1. `python3 tools/ski_buildings.py <slug> --look` compares with the national list (USA Structures) and draws every new outline in red on the page's own photo.
2. Look at every picture. A parked machine, a pile of gravel or an empty lot is not a building: put a point inside it in `WRONG`.
   Where a town of houses reaches the runs, set a shorter distance for the resort in `NEAR` and say how many were left out.
3. Run it again without `--look`, then `python3 tools/import_ski.py --towers`.
   A map whose pictures are in the storage gets a new version folder: it must be uploaded before the page goes live.
   Importing a map again starts from OpenStreetMap's buildings: do these steps again after it.
4. Look at the photo of the base area once more: is there a roof that neither list has? Say so; never invent one.
- The credit for USA Structures (CC BY 4.0) must show on the page.
- Never name a building or say whose it is, unless the resort itself does (lodge, ski patrol, restrooms, food).
- Outside the US the national list does not exist: say what is missing.

## The rest
- [ ] Runs with arrows that point downhill, colors as the resort rates them.
- [ ] Restrooms, food, ski patrol and first aid from the resort's own pages.
- [ ] Reachable from the main map: badge, card, list of ski areas (`SKI` in `js/map.js`, with `state` and `acres`).
- [ ] "Unofficial. Follow ski patrol, ropes and signs." and all credits.

## Look at it yourself, in 3D
Zoom in close on the base area, on the bottom and top of three lifts and on the busiest summit, at 375 px and on a wide screen. Compare with the photo. No errors in the console.
A picture from far out hides exactly these faults.
