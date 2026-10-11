"""First photo year in which each turbine is visible (2016-2026).

Every turbine location is scored with the verifier in each PDOK photo year. A turbine's
yearly scores are fitted with three phases: an optional older turbine on the same pad,
an absent period, then the current turbine until 2026 (known present). The build year is
the start of the final present run; a gap costs GAP_PENALTY so one noisy low score does
not invent a replacement. Photos are flown around February-April, so "first seen in Y"
means finished between spring Y-1 and spring Y.

Small turbines (< 500 kW) are often invisible in the 25 cm photos of 2016-2020 and the
verifier is unreliable on them, so their year comes from a visual read of the 2021-2026
photos (labels/build_year_visual.csv) where available.
"""
from concurrent.futures import ThreadPoolExecutor
from itertools import islice

import numpy as np
import pandas as pd

from .config import CURRENT_YEAR, LABELS

YEARS = list(range(2016, CURRENT_YEAR + 1))
GAP_PENALTY = 0.6
SMALL_KW = 500


def score_years(turbines, years=YEARS[:-1], batch=32, device=None):
    """Long table turbine_id, year, score (NaN where imagery is missing or incomplete)."""
    from .imagery import verifier_crops
    from .verifier import Verifier
    verifier = Verifier(device)
    jobs = [(t, y) for y in years for t in turbines[['turbine_id', 'rd_x', 'rd_y']].itertuples(index=False)]

    def fetch(job):
        (tid, x, y0), year = job
        try:
            return tid, year, verifier_crops(x, y0, year)
        except Exception:
            return tid, year, None

    rows = []
    with ThreadPoolExecutor(10) as pool:
        results = pool.map(fetch, jobs)
        while chunk := list(islice(results, batch)):
            good = [c for c in chunk if c[2] is not None and c[2][2] <= 0.02]
            scores = verifier.score([c[2][:2] for c in good]) if good else []
            rows += [(c[0], c[1], float(s)) for c, s in zip(good, scores)]
            rows += [(c[0], c[1], np.nan) for c in chunk if c[2] is None or c[2][2] > 0.02]
    return pd.DataFrame(rows, columns=['turbine_id', 'year', 'score'])


def fit(scores):
    """scores: (n, len(YEARS)) with the last column 1.0 (present now); NaN = no imagery.

    Returns index of the first year of the final present run, the margin to the second-best
    fit, and whether an older turbine stood on the pad before a gap.
    """
    filled = np.where(np.isnan(scores), 0.5, scores)          # missing imagery is neutral
    n, m = filled.shape
    cum_p = np.concatenate([np.zeros((n, 1)), np.cumsum(1 - filled, 1)], 1)   # cost of 'present'
    cum_a = np.concatenate([np.zeros((n, 1)), np.cumsum(filled, 1)], 1)       # cost of 'absent'
    fits = []
    for a in range(m):                 # older turbine on [0, a), absent on [a, b), current on [b, m)
        for b in range(a, m):
            if a == b and a > 0:
                continue
            cost = cum_p[:, a] + (cum_a[:, b] - cum_a[:, a]) + (cum_p[:, m] - cum_p[:, b])
            if 0 < a < b:
                cost = cost + GAP_PENALTY
            fits.append((a, b, cost))
    costs = np.stack([f[2] for f in fits], 1)
    order = np.argsort(costs, 1)
    best = order[:, 0]
    margin = np.take_along_axis(costs, order[:, 1:2], 1)[:, 0] - costs[np.arange(n), best]
    first = np.array([fits[i][1] for i in best])
    replaced = np.array([0 < fits[i][0] < fits[i][1] for i in best])
    return first, margin, replaced


def build_years(turbines, long_scores, kw):
    matrix = long_scores.pivot_table(index='turbine_id', columns='year', values='score').reindex(turbines.turbine_id)
    matrix[CURRENT_YEAR] = 1.0
    first, margin, replaced = fit(matrix[YEARS].values)
    out = pd.DataFrame({'turbine_id': turbines.turbine_id.values})
    out['first_seen'] = np.array(YEARS)[first].astype(float)
    out['first_seen_label'] = np.where(first == 0, f'<={YEARS[0]}', out.first_seen.astype(int).astype(str))
    out.loc[first == 0, 'first_seen'] = np.nan
    out['replaced_older_turbine'] = replaced
    out['build_year_source'] = 'classifier'
    out['build_year_confidence'] = 'high'

    small = (kw < SMALL_KW).values
    recent = matrix[[y for y in YEARS if 2021 <= y < CURRENT_YEAR]].values
    visual_path = LABELS / 'build_year_visual.csv'
    visual = pd.read_csv(visual_path).set_index('point_id').visual_first_seen if visual_path.exists() else pd.Series()
    read = out.turbine_id.map(visual)
    always = np.nan_to_num(recent, nan=0).min(1) >= 0.8       # clearly present in every HR photo
    label = np.where(read.notna(), read, np.where(always, '<=2021', 'unknown'))
    label = pd.Series(label).replace({'undecidable': 'unknown', 'not_a_turbine': 'check_not_a_turbine'})
    out.loc[small, 'first_seen_label'] = label[small].values
    out.loc[small, 'first_seen'] = pd.to_numeric(label[small], errors='coerce').values
    out.loc[small, 'replaced_older_turbine'] = False
    out.loc[small, 'build_year_source'] = np.where(read[small].notna(), 'visual',
                                                   np.where(always[small], 'present_2021_2025', 'none'))
    out.loc[small, 'build_year_confidence'] = np.where(out.first_seen_label[small].isin(['unknown', 'check_not_a_turbine']),
                                                       'none', 'medium')
    return out
