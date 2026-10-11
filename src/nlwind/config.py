"""Paths and fixed constants shared by all stages."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = Path(os.environ.get('NLWIND_DATA', ROOT / 'data'))   # downloads, caches, intermediate files
RELEASE = ROOT / 'release'
LABELS = ROOT / 'labels'
MODEL_DIR = Path(__file__).resolve().parent / 'model'

WMS = 'https://service.pdok.nl/hwh/luchtfotorgb/wms/v1_0'
# PDOK orthophoto layer per photo year: 25 cm before 2021, 7.5-8 cm ("HR") from 2021.
LAYERS = {**{y: f'{y}_ortho25' for y in range(2016, 2021)}, **{y: f'{y}_orthoHR' for y in range(2021, 2027)}}
CURRENT_YEAR = 2026

# Frozen verifier: DINOv2-base features of a 64 m and a 256 m crop, logistic regression on top.
DINOV2 = 'facebook/dinov2-base'
DINOV2_REVISION = 'f9e44c814b77203eaa57a6bdbbd535f21ede1415'
CLASSIFIER_SHA256 = '70b8b6daa14a1082f2f8c8d5ac1d889eeb3e28fa5f710a74591af3c0c8e37124'
VERIFIER_THRESHOLD = 0.4888047467716206

RD = 'EPSG:28992'
