"""Finding turbines that no register lists.

1. A tile prefilter ranks 128 m tiles (with a 64 m halo) by how likely they contain a turbine.
   The 2026 edition used image-level scores from a SAM3 model with a presence head fine-tuned on
   wind labels (research code, not part of this package); any tile table with a score works.
2. `dense_scores` scores a 4x4 grid of candidate bases (32 m spacing) inside each tile with the
   verifier, using one 256 m image per tile as the context.
3. `unexplained` drops grid points explained by a known turbine (or its shadow and lean, which
   reach far north in the spring photos) or by a known look-alike, and groups the rest.
4. The remaining groups are checked visually (`sheets.py`); the verifier's point lands on the
   rotor shadow more often than on the base, so bases are read off a 10 m grid.
"""
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd
from PIL import Image
from scipy.spatial import cKDTree

OFFSETS = (-48, -16, 16, 48)   # metres from the tile centre


def _tile_inputs(x, y, core):
    from .imagery import fetch
    from .config import CURRENT_YEAR
    cx, cy = x + core / 2, y + core / 2
    image = fetch(cx, cy, 128, CURRENT_YEAR, 1024)          # 256 m at 0.25 m/px
    m_per_px = 256 / 1024
    pairs = []
    for dy in OFFSETS:
        for dx in OFFSETS:
            u, v, r = 512 + dx / m_per_px, 512 - dy / m_per_px, 32 / m_per_px
            inner = image.crop((round(u - r), round(v - r), round(u + r), round(v + r))).resize((224, 224))
            pairs.append((inner, image))
    return cx, cy, pairs


def dense_scores(tiles, device=None, batch_tiles=6):
    """tiles: DataFrame with x, y (lower-left of the core, RD) and core (m). Returns points with scores."""
    from .verifier import Verifier
    verifier = Verifier(device)
    rows = []
    with ThreadPoolExecutor(8) as pool:
        records = list(tiles[['x', 'y', 'core']].itertuples(index=False))
        for b in range(0, len(records), batch_tiles):
            inputs = list(pool.map(lambda t: _tile_inputs(*t), records[b:b + batch_tiles]))
            scores = verifier.score([p for _, _, pairs in inputs for p in pairs])
            for i, (cx, cy, _) in enumerate(inputs):
                for k, (dy, dx) in enumerate((dy, dx) for dy in OFFSETS for dx in OFFSETS):
                    rows.append((cx + dx, cy + dy, float(scores[i * 16 + k])))
    return pd.DataFrame(rows, columns=['x', 'y', 'score'])


def explained_by(points, objects, near=200, shadow=650):
    """True where a known object is within `near` m, or south of the point within shadow reach."""
    if len(objects) == 0:
        return np.zeros(len(points), bool)
    tree = cKDTree(objects)
    out = np.zeros(len(points), bool)
    for i, nbrs in enumerate(tree.query_ball_point(points, shadow)):
        if not nbrs:
            continue
        d = points[i] - objects[nbrs]
        out[i] = bool(((np.hypot(d[:, 0], d[:, 1]) < near) | ((d[:, 1] > 0) & (np.abs(d[:, 0]) < 0.8 * d[:, 1] + 100))).any())
    return out


def unexplained(scored, known, lookalikes, min_score=0.7, group_m=50):
    """Best point per group of high-scoring points that no known turbine or look-alike explains."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    c = scored[scored.score >= min_score].reset_index(drop=True)
    xy = c[['x', 'y']].values
    if len(lookalikes):
        c = c[cKDTree(lookalikes).query(xy)[0] > 40].reset_index(drop=True)
        xy = c[['x', 'y']].values
    c = c[~explained_by(xy, known)].reset_index(drop=True)
    if c.empty:
        return c
    pairs = cKDTree(c[['x', 'y']].values).query_pairs(group_m, output_type='ndarray')
    graph = coo_matrix((np.ones(len(pairs)), (pairs[:, 0], pairs[:, 1])), shape=(len(c), len(c)))
    _, c['group'] = connected_components(graph, directed=False)
    best = c.loc[c.groupby('group').score.idxmax()]
    return best.assign(points=c.groupby('group').size().reindex(best.group).values).sort_values('score', ascending=False)


def grid_tiles(core=128):
    """All 128 m tiles over the Dutch administrative area (includes water)."""
    import json
    import shapely
    from shapely.geometry import shape
    from pyproj import Transformer
    from .sources import SOURCES
    boundary = shape(json.loads((SOURCES / 'nl_boundary.geojson').read_text())['features'][0]['geometry'])
    to_rd = Transformer.from_crs(4326, 28992, always_xy=True)
    rd = shapely.ops.transform(to_rd.transform, boundary)
    x0, y0, x1, y1 = rd.bounds
    xs, ys = np.meshgrid(np.arange(x0 // core * core, x1, core), np.arange(y0 // core * core, y1, core))
    boxes = shapely.box(xs.ravel(), ys.ravel(), xs.ravel() + core, ys.ravel() + core)
    keep = shapely.intersects(boxes, rd)
    return pd.DataFrame({'x': xs.ravel()[keep], 'y': ys.ravel()[keep], 'core': core})
