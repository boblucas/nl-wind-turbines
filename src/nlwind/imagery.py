"""PDOK orthophoto crops around a point, cached on disk."""
import hashlib
import io
from pathlib import Path

import numpy as np
import requests
from PIL import Image

from .config import DATA, LAYERS, WMS


def fetch(x, y, half, year, px, cache=None):
    """North-up crop of 2*half metres centred on RD (x, y) from the given photo year."""
    cache = Path(cache or DATA / 'imagery')
    key = hashlib.sha256(f'{LAYERS[year]}:{x:.2f}:{y:.2f}:{half:g}:{px}'.encode()).hexdigest()[:24]
    path = cache / LAYERS[year] / f'{key}.jpg'
    if path.exists():
        return Image.open(path).convert('RGB')
    params = dict(service='WMS', version='1.3.0', request='GetMap', layers=LAYERS[year], styles='',
                  crs='EPSG:28992', bbox=f'{x - half},{y - half},{x + half},{y + half}',
                  width=px, height=px, format='image/jpeg')
    response = requests.get(WMS, params=params, timeout=60)
    response.raise_for_status()
    image = Image.open(io.BytesIO(response.content)).convert('RGB')
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path, quality=92)
    return image


def blank_fraction(image):
    """Share of pure white or black pixels: PDOK returns these where it has no coverage."""
    a = np.asarray(image)
    return float(((a == 255).all(-1) | (a == 0).all(-1)).mean())


def verifier_crops(x, y, year, cache=None):
    """The verifier's inputs: a 64 m inner crop and a 256 m context crop, both centred on the point.

    Returns (inner, context, blank_fraction). The canvas is 256 m at 0.25 m/px, matching training.
    """
    x, y = round(x * 4) / 4, round(y * 4) / 4
    canvas = fetch(x, y, 128, year, 1024, cache)
    inner = canvas.crop((384, 384, 640, 640)).resize((224, 224), Image.Resampling.LANCZOS)
    context = canvas.resize((448, 448), Image.Resampling.LANCZOS)
    return inner, context, blank_fraction(canvas)
