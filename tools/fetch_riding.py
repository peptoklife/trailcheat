"""AREA=<id> python tools/fetch_riding.py. Public agency inventories and cached OSM.
See riding.py for the display rules. Keep the underlying roads and trails for later refreshes.
"""
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

from shapely import make_valid
from shapely.geometry import LineString, Polygon, mapping

import areas

ODF = 'https://services.arcgis.com/uUvqNMGPm7axC2dD/arcgis/rest/services/Recreation_Inventory_Public_View/FeatureServer/13'
UGRC = 'https://services1.arcgis.com/99lidPhWCzftIe9K/arcgis/rest/services/TrailsAndPathways/FeatureServer/0'
COUNTY = 'https://services.arcgis.com/UHg8l1wC48WQyDSO/arcgis/rest/services/Rubicon_Trail/FeatureServer/13'
BLM = 'https://gis.blm.gov/utarcgis/rest/services/Transportation/BLM_UT_OHV/FeatureServer/0'


def query(url, fields, where):
    args = dict(f='json', where=where, outSR=4326)
    if url == ODF:
        args.update(geometry=','.join(map(str, areas.BOX)), inSR=4326, geometryType='esriGeometryEnvelope')

    def ask(**extra):
        with urlopen(url + '/query?' + urlencode(dict(args, **extra)), timeout=60) as response:
            return json.load(response)

    count = ask(returnCountOnly='true')['count']
    data = ask(outFields=fields)
    if not count or data.get('exceededTransferLimit') or len(data['features']) != count:
        raise ValueError(f'{url}: incomplete response, expected {count}')
    return data['features']


def feature(line, **props):
    return dict(type='Feature', geometry=mapping(line), properties=props)


def inventory():
    if areas.AREA in ('mcminnville', 'vernonia'):
        for f in query(ODF, 'OBJECTID,trailname,trailuse,trailstatus', 'stateforest=3 AND trailtype=1'):
            p = f['attributes']
            for path in f['geometry']['paths']:
                yield feature(LineString(path), name=p['trailname'], code=p['trailuse'],
                              status=p['trailstatus'], record=p['OBJECTID'], by='Oregon Department of Forestry')
    elif areas.AREA in ('stgeorge', 'zion'):
        where = "RecreationArea='Sand Mountain' AND MotorizedAllowed='Yes' AND DataSource='BLM' AND Status='EXISTING'"
        for f in query(UGRC, 'OBJECTID,PrimaryName,Comments,OtherRestrictions', where):
            p = f['attributes']
            if p['OtherRestrictions'] or 'OHV' not in p['Comments']:
                raise ValueError('Review changed Sand Mountain restrictions')
            for path in f['geometry']['paths']:
                yield feature(LineString(path), name=p['PrimaryName'], record=p['OBJECTID'],
                              by='Utah UGRC / BLM', code='OHV')
    else:
        # Only the explicitly named alignment. The service also contains proposed lines.
        if areas.AREA == 'tahoe':
            for f in query(COUNTY, 'OBJECTID,NameDescription', "NameDescription='Rubicon Trail Alignment'"):
                for path in f['geometry']['paths']:
                    yield feature(LineString(path), name='Rubicon Trail', by='El Dorado County',
                                  record=f['attributes']['OBJECTID'])
        else:
            area = query(BLM, 'OHV_AREA_ID,LUP_OHV_DSGNTN',
                         "OHV_AREA_ID='OHV-UT-UTW02000-140' AND LUP_OHV_DSGNTN='Open'")[0]
            rings = area['geometry']['rings']
            # Esri outer rings run clockwise. Keep the main polygon and its holes.
            boundary = Polygon(rings[0], [r for r in rings[1:] if Polygon(r).exterior.is_ccw])
            if not boundary.is_valid:
                boundary = make_valid(boundary)
        cache = Path('~/.cache/trailcheat/osm').expanduser() / (areas.AREA + '.json')
        data = json.loads(cache.read_bytes())
        for key, way in data['ways'].items():
            tags = way['tags']
            if tags.get('highway') != 'track':
                continue
            if areas.AREA == 'tahoe':
                if tags.get('name') != 'Rubicon Trail' or key not in ('422709998', '10479903'):
                    continue
            elif key not in ('10108992', '10109218', '1377670977'):
                continue
            line = LineString([data['nodes'][str(node)][:2] for node in way['nodes']])
            if areas.AREA == 'delta':
                if any(tags.get(k) in ('no', 'private') for k in ('access', 'vehicle', 'motor_vehicle', 'ohv')):
                    continue
                line = line.intersection(boundary)
            if line.length:
                yield feature(line, name=tags.get('name'), by='OpenStreetMap', record=int(key),
                              code='OHV' if areas.AREA == 'delta' else None)


def belongs(f):
    # The complete line belongs to the square containing its midpoint.
    if areas.AREA not in ('stgeorge', 'zion', 'mcminnville', 'vernonia'):
        return True
    from shapely.geometry import shape
    point = shape(f['geometry']).interpolate(.5, normalized=True)
    if areas.AREA in ('stgeorge', 'zion'):
        return (point.x < -113.40) == (areas.AREA == 'stgeorge')
    return (point.y < 45.645) == (areas.AREA == 'mcminnville')


if __name__ == '__main__':
    if areas.AREA not in ('mcminnville', 'vernonia', 'stgeorge', 'zion', 'delta', 'tahoe'):
        raise SystemExit('Choose a riding area')
    features = [f for f in inventory() if belongs(f)]
    if not features:
        raise SystemExit('Empty inventory')
    path = Path(areas.DATA) / 'riding.geojson'
    path.write_text(json.dumps(dict(type='FeatureCollection', features=features), separators=(',', ':')))
    print(areas.AREA, len(features))
