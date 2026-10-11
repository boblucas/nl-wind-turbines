"""Rated capacity, rotor and hub height per turbine, and expected annual energy.

Specs come from the RIVM register when a register turbine lies within 40 m of the base
(one-to-one), otherwise from a ridge regression on DINOv2 features of the 2026 image,
trained on the matched register turbines.

Energy: Global Wind Atlas mean wind speed interpolated (log-height) to hub height and a
Weibull distribution give a wind-speed histogram; a generic power curve (Cp 0.42 up to rated
power, cut-in 3 m/s, cut-out 25 m/s) with 12 % losses turns it into energy. The atlas runs high
over the Netherlands, so one wind-speed scale factor is fitted so that the fleet, plus the
inland-water parks CBS counts as onshore, matches CBS normalised onshore production.
"""
import numpy as np
import pandas as pd
from scipy.special import gamma

from .config import DATA
from .inventory import match_one_to_one
from .sources import SOURCES, read_rivm

CP, CUT_IN, CUT_OUT, LOSSES = 0.42, 3.0, 25.0, 0.88


def image_features(turbines, year=2026, device=None):
    """Rotation-averaged verifier features (inner all tokens + context all tokens) per turbine."""
    from .imagery import verifier_crops
    from .verifier import Verifier
    import torch
    v = Verifier(device)
    out = []
    for x, y in turbines[['rd_x', 'rd_y']].values:
        inner, context, _ = verifier_crops(x, y, year)
        tensors = []
        from .verifier import MEAN, STD
        from PIL import Image
        for im in (inner, context):
            a = (np.asarray(im.resize((224, 224), Image.Resampling.BICUBIC), np.float32) / 255 - MEAN) / STD
            tensors.append(torch.from_numpy(a.transpose(2, 0, 1).copy()))
        x4 = torch.cat([torch.rot90(torch.stack(tensors), k, (-2, -1)) for k in range(4)])
        out.append(v.features(x4).cpu().numpy().reshape(4, 2, -1).mean(0).reshape(-1))
    return np.stack(out)


def specs(turbines, register, features):
    from sklearn.ensemble import HistGradientBoostingRegressor
    from sklearn.linear_model import RidgeCV
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    j = match_one_to_one(turbines[['rd_x', 'rd_y']].values, register[['x', 'y']].values, 40)
    matched = j >= 0
    s = pd.DataFrame({'kw': np.nan, 'rotor_m': np.nan, 'hub_m': np.nan}, index=turbines.index)
    s.loc[matched, ['kw', 'rotor_m', 'hub_m']] = register.loc[j[matched], ['kw', 'diam', 'ash']].values
    s['spec_source'] = np.where(matched, 'rivm', 'image_estimate')
    y = np.log(s.loc[matched, ['kw', 'rotor_m', 'hub_m']].values.astype(float))
    ridge = make_pipeline(StandardScaler(), RidgeCV(alphas=np.logspace(1, 5, 9))).fit(features[matched], y)
    pred = ridge.predict(features[~matched])
    tab = HistGradientBoostingRegressor(max_iter=300, random_state=0).fit(y[:, 1:], y[:, 0])
    s.loc[~matched, 'kw'] = np.exp((pred[:, 0] + tab.predict(pred[:, 1:])) / 2)
    s.loc[~matched, 'rotor_m'] = np.exp(pred[:, 1])
    s.loc[~matched, 'hub_m'] = np.exp(pred[:, 2])
    return s


def _sample(path, lon, lat):
    import rasterio
    with rasterio.open(path) as r:
        return np.array([v[0] for v in r.sample(zip(lon, lat))], float)


def wind_at_hub(lon, lat, hub):
    gwa = SOURCES / 'gwa'
    heights = np.array([50, 100, 150])
    speeds = np.stack([_sample(gwa / f'wind-speed_{h}m.tif', lon, lat) for h in heights], 1)
    lo = np.clip(np.searchsorted(heights, np.clip(hub, 50, 150)) - 1, 0, 1)
    x0, x1 = np.log(heights[lo]), np.log(heights[lo + 1])
    rows = np.arange(len(hub))
    y0, y1 = speeds[rows, lo], speeds[rows, lo + 1]
    v = y0 + (y1 - y0) * (np.log(np.clip(hub, 5, 200)) - x0) / (x1 - x0)
    k = _sample(gwa / 'weibull-k_100m.tif', lon, lat)
    rho = _sample(gwa / 'air-density_100m.tif', lon, lat)
    return np.clip(v, 2, None), np.where(k > 0, k, 2.2), np.where(rho > 0, rho, 1.225)


def gross_energy_mwh(kw, rotor, mean_v, k, rho):
    """Generic power curve integrated over a Weibull wind-speed distribution, MWh per year."""
    v = np.linspace(0, 30, 301)[None, :]
    c = mean_v[:, None] / gamma(1 + 1 / k[:, None])
    pdf = (k[:, None] / c) * (v / c) ** (k[:, None] - 1) * np.exp(-(v / c) ** k[:, None])
    area = np.pi * (rotor[:, None] / 2) ** 2
    p = np.minimum(0.5 * rho[:, None] * area * CP * v ** 3 / 1000, kw[:, None])
    p = np.where((v >= CUT_IN) & (v <= CUT_OUT), p, 0)
    return np.trapezoid(p * pdf, v, axis=1) * 8760 / 1000


def estimate(turbines, cbs_normalised_twh, features):
    from pyproj import Transformer
    register = read_rivm()
    s = specs(turbines, register, features)
    to_ll = Transformer.from_crs(28992, 4326, always_xy=True)
    lon, lat = to_ll.transform(turbines.rd_x.values, turbines.rd_y.values)
    v, k, rho = wind_at_hub(lon, lat, s.hub_m.values)

    # CBS counts inland-water parks (IJsselmeer) as onshore; include them for calibration only.
    inland = register[register.ondergrond == 'binnenwater'].reset_index(drop=True)
    from scipy.spatial import cKDTree
    inland = inland[cKDTree(turbines[['rd_x', 'rd_y']].values).query(inland[['x', 'y']].values)[0] >= 40]
    ilon, ilat = to_ll.transform(inland.x.values, inland.y.values)
    iv, ik, irho = wind_at_hub(ilon, ilat, inland.ash.values.astype(float))
    ikw, irotor = inland.kw.values.astype(float), inland.diam.values.astype(float)

    def total_twh(scale):
        return LOSSES * (gross_energy_mwh(s.kw.values, s.rotor_m.values, v * scale, k, rho).sum()
                         + gross_energy_mwh(ikw, irotor, iv * scale, ik, irho).sum()) / 1e6

    lo, hi = 0.6, 1.2
    for _ in range(40):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if total_twh(mid) < cbs_normalised_twh else (lo, mid)
    scale = (lo + hi) / 2
    energy = LOSSES * gross_energy_mwh(s.kw.values, s.rotor_m.values, v * scale, k, rho)
    out = s.assign(hub_wind_ms=(v * scale).round(2), annual_mwh=energy.round(0))
    out['capacity_factor'] = (out.annual_mwh / (out.kw * 8.76)).round(3)
    meta = dict(wind_scale=round(scale, 3), losses=LOSSES, inland_parks_mw=round(ikw.sum() / 1000, 1),
                cbs_normalised_twh=cbs_normalised_twh)
    return out, meta


def cbs_onshore(year):
    """CBS 82610NED: normalised gross onshore wind production (TWh) and capacity (MW)."""
    from .sources import cbs
    t = cbs('82610NED', filter_=f"Perioden eq '{year}JJ00'")
    row = t[t.BronTechniek.str.strip() == 'E006637'].iloc[0]
    return row.GenormaliseerdeBrutoProductie_1 / 1000, row.OpgesteldElektrischVermogenEindeJaar_8


DATA_FEATURES = DATA / 'features_2026.npz'
