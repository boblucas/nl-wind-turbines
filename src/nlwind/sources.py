"""Downloads of the public inputs. Everything lands under DATA/sources/."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import requests

from .config import DATA

SOURCES = DATA / 'sources'
RIVM_WFS = ('https://data.rivm.nl/geo/alo/wfs?service=WFS&version=2.0.0&request=GetFeature'
            '&typeNames=alo:rivm_windturbines_ashoogte_actueel&outputFormat=application/json'
            '&srsName=EPSG:28992&count=10000')
OVERPASS = 'https://overpass-api.de/api/interpreter'
GWA = 'https://globalwindatlas.info/api/gis/country/NLD/{layer}/{height}'
CBS = 'https://opendata.cbs.nl/ODataApi/odata/{table}/TypedDataSet'
NL_AREA = 'area["ISO3166-1"="NL"][admin_level=2]->.nl;'


def _get(url, path, **kw):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    response = requests.get(url, timeout=600, **kw)
    response.raise_for_status()
    path.write_bytes(response.content)
    return path


def download_rivm():
    """RIVM 'windturbines ashoogte actueel': position, hub height, rotor, kW, land/water flag."""
    return _get(RIVM_WFS, SOURCES / 'rivm_wind.geojson')


def overpass(query, name):
    path = SOURCES / name
    response = requests.post(OVERPASS, data={'data': f'[out:json][timeout:250];{NL_AREA}{query}out center tags;'},
                             timeout=600, headers={'User-Agent': 'nl-wind-turbines'})
    response.raise_for_status()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(response.content)
    return path


def download_osm():
    """OSM wind generators and the structures most often confused with turbines."""
    overpass('(node["generator:source"="wind"](area.nl);way["generator:source"="wind"](area.nl););', 'osm_wind.json')
    overpass('(node["power"="tower"](area.nl);node["man_made"~"^(windmill|mast|tower|chimney|flare)$"](area.nl);'
             'way["man_made"="windmill"](area.nl););', 'osm_lookalikes.json')


def download_wind_atlas():
    """Global Wind Atlas mean wind speed (50/100/150 m), Weibull k and air density (100 m)."""
    for height in (50, 100, 150):
        _get(GWA.format(layer='wind-speed', height=height), SOURCES / 'gwa' / f'wind-speed_{height}m.tif')
    _get(GWA.format(layer='combined-Weibull-k', height=100), SOURCES / 'gwa' / 'weibull-k_100m.tif')
    _get(GWA.format(layer='air-density', height=100), SOURCES / 'gwa' / 'air-density_100m.tif')


def cbs(table, filter_=None, select=None):
    params = {}
    if filter_:
        params['$filter'] = filter_
    if select:
        params['$select'] = select
    response = requests.get(CBS.format(table=table), params=params, timeout=120)
    response.raise_for_status()
    return pd.DataFrame(response.json()['value'])


def read_rivm(dutch_only=True):
    features = json.loads((SOURCES / 'rivm_wind.geojson').read_text())['features']
    frame = pd.DataFrame([f['properties'] for f in features])
    return frame[frame.land == 'Nederland'].reset_index(drop=True) if dutch_only else frame


def osm_points(name, keep=lambda tags: True):
    """RD coordinates of OSM elements (nodes, or way centres)."""
    from pyproj import Transformer
    to_rd = Transformer.from_crs(4326, 28992, always_xy=True)
    points = []
    for e in json.loads((SOURCES / name).read_text())['elements']:
        lat, lon = (e['lat'], e['lon']) if 'lat' in e else (e['center']['lat'], e['center']['lon'])
        if keep(e.get('tags', {})):
            points.append(to_rd.transform(lon, lat))
    return np.array(points).reshape(-1, 2)


def download_boundary():
    """Administrative Netherlands (land plus inland and coastal water), Kadaster via PDOK."""
    url = 'https://api.pdok.nl/kadaster/brk-bestuurlijke-gebieden/ogc/v1/collections/landgebied/items?f=json&limit=10'
    return _get(url, SOURCES / 'nl_boundary.geojson')
