"""Keep the agency line once, replacing copies in the road and trail layers.
The state inventories describe types of trails. They never supply planner permissions.
"""
from pathlib import Path
import json

import areas
import roads

SOURCES = {"Oregon Department of Forestry", "Utah UGRC / BLM", "OpenStreetMap / BLM Utah OHV area"}
VEHICLES = {201: '4-Wheel Drive', 202: 'Motorcycle', 203: 'Quad', 204: 'Side By Side', 205: 'Trials Bike'}
STATUS = {0: 'Open', 1: 'Closed', 999: 'Undesignated'}


def named_mvum(features):
    for f in features:
        p = f['properties']
        if areas.AREA == 'tahoe' and p.get('id') == '16E75' and p.get('symbol') == '5' and not p.get('name'):
            p['name'] = 'Rubicon Trail'
    return features


def merge(features, layer):
    if not (Path(areas.DATA) / 'riding.geojson').exists():         # roads.load() stops for Granite when a file is not there
        if areas.AREA in ('tahoe', 'stgeorge', 'zion', 'delta', 'vernonia', 'mcminnville'):
            raise SystemExit(areas.AREA + ': data/' + areas.AREA + '/riding.geojson is missing: without it the riding trails and their limits would be lost')
        return features
    inventory = roads.load('riding')
    if not inventory:
        return features
    from shapely import STRtree, get_parts, union_all
    from shapely.geometry import shape, mapping
    from shapely.ops import substring

    own = len(inventory)
    # An agency line may extend past the grid edge. Suppress its copies in both squares.
    other = {'mcminnville': 'vernonia', 'vernonia': 'mcminnville', 'stgeorge': 'zion', 'zion': 'stgeorge'}
    if areas.AREA in other:
        path = Path(areas.DATA).parent / other[areas.AREA] / 'riding.geojson'
        if path.exists():
            inventory.extend(json.loads(path.read_bytes())['features'])
    county = areas.AREA == 'tahoe'
    if county:
        west = shape(inventory[0]['geometry'])
        # Retain only the two named OSM approaches, outside the county and FS lines.
        inventory = [inventory[0]] + sorted(inventory[1:], key=lambda f: f['properties']['record'])
    lines = [shape(f['geometry']) for f in inventory]
    if county:
        # Keep all of the MVUM, including seasonal spurs that share the alignment.
        mvum = [shape(f['geometry']) for n in ('mvum_roads', 'mvum_trails') for f in roads.load(n)]
        routes = STRtree(mvum)
        for i, line in enumerate(lines):
            hits = routes.query(line, predicate='dwithin', distance=.00012)
            mask = union_all([mvum[j].buffer(.00012) for j in hits])
            if i:
                mask = mask.union(west.buffer(.00012))
            lines[i] = line.difference(mask)
    tree = STRtree(lines)
    keep = []
    for f in features:
        line = shape(f['geometry'])
        hits = tree.query(line, predicate='dwithin', distance=.00015)
        if not len(hits) or line.geom_type != 'LineString' or f['properties'].get('wilderness') or f['properties'].get('kind') in ('main', 'closed'):
            keep.append(f)
            continue
        # Short crossings and nearby junctions alone are insufficient.
        near = union_all([lines[i].buffer(.00015) for i in hits])
        overlap = line.intersection(near).length
        if overlap >= .7 * line.length:
            continue
        if overlap < .00045:
            keep.append(f)
            continue
        # A longer road may follow the trail for part of its length. Keep
        # its other pieces, including short crossings of the trail.
        start = 0
        for part in get_parts(line.intersection(near)):
            if part.geom_type != 'LineString' or part.is_ring or part.length < .00045:
                continue
            a, b = sorted(line.project(point) for point in (part.boundary.geoms))
            if b - a < .00045 or a < start:
                continue
            if a - start > .00002:
                keep.append({**f, 'geometry': mapping(substring(line, start, a))})
            start = b
        if not start:
            keep.append(f)
        elif line.length - start > .00002:
            keep.append({**f, 'geometry': mapping(substring(line, start, line.length))})
    if layer == 'trails':
        for f, line in zip(inventory[:own], lines):
            p = f['properties']
            props = dict(name=p.get('name'), by=p['by'])
            props.update(motor=True, wilderness=False)
            if county:                      # the Rubicon: the county calls it a 4-wheel drive route; no record gives classes or dates (rubiconSays in js/map.js)
                props.update(vehicle='4x4 route')
            else:
                if p['code'] != 'OHV':
                    props.update(vehicle=VEHICLES[p['code']], status=STATUS[p['status']])
                elif areas.AREA == 'delta':
                    props.update(by='OpenStreetMap / BLM Utah OHV area')
            for part in get_parts(line):
                if part.geom_type == 'LineString' and part.length > .00002:
                    keep.append(dict(type='Feature', properties=props, geometry=mapping(part)))
    return keep
