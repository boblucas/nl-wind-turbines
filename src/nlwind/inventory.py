"""The turbine list: every checked candidate point whose verdict is 'turbine'."""
import pandas as pd
from pyproj import Transformer

from .config import LABELS


def turbines(labels=None):
    verdicts = pd.read_csv(labels or LABELS / 'turbine_verdicts.csv')
    t = verdicts[verdicts.verdict == 'turbine'].drop(columns='verdict').reset_index(drop=True)
    lon, lat = Transformer.from_crs(28992, 4326, always_xy=True).transform(t.rd_x.values, t.rd_y.values)
    return t.assign(longitude=lon.round(6), latitude=lat.round(6)).rename(columns={'point_id': 'turbine_id'})


def match_one_to_one(a, b, radius):
    """Indices into b for each row of a, nearest pairs first, each b used once; -1 if none within radius."""
    import numpy as np
    from scipy.spatial import cKDTree
    d, j = cKDTree(b).query(a)
    match = np.full(len(a), -1)
    taken = set()
    for i in np.argsort(d):
        if d[i] < radius and j[i] not in taken:
            match[i] = j[i]
            taken.add(j[i])
    return match
