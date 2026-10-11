"""Comparisons against CBS statistics (independent of the national calibration)."""
import pandas as pd
from scipy.spatial import cKDTree

from .sources import cbs, read_rivm

PROVINCES = dict(PV20='Groningen', PV21='Fryslân', PV22='Drenthe', PV23='Overijssel', PV24='Flevoland',
                 PV25='Gelderland', PV26='Utrecht', PV27='Noord-Holland', PV28='Zuid-Holland',
                 PV29='Zeeland', PV30='Noord-Brabant', PV31='Limburg')
# CBS counts IJsselmeer parks as onshore; the inventory excludes them, so these two differ by design.
IJSSELMEER_PROVINCES = ('Flevoland', 'Fryslân')


def by_province(release, year=2024):
    """Capacity and capacity factor per province vs CBS table 70960NED."""
    t = cbs('70960NED', filter_=f"Perioden eq '{year}JJ00'")
    t['province'] = t.RegioS.str.strip().map(PROVINCES)
    t = t.dropna(subset=['province']).set_index('province')
    register = read_rivm()
    register = register[register.prov_naam.notna()]
    names = register.prov_naam.map(lambda s: s.encode('latin1').decode('utf8') if 'Ã' in s else s)
    _, j = cKDTree(register[['x', 'y']].values).query(release[['rd_x', 'rd_y']].values)
    g = release.assign(province=names.values[j]).groupby('province').agg(
        mw=('kw', lambda s: s.sum() / 1000), gwh=('annual_mwh', lambda s: s.sum() / 1000))
    g['cf'] = g.gwh / (g.mw * 8.76)
    out = g.join(t[['OpgesteldVermogenEindeJaar_9', 'Productiefactor_12']].rename(
        columns={'OpgesteldVermogenEindeJaar_9': f'cbs_mw_{year}', 'Productiefactor_12': 'cbs_cf_pct'}))
    out['cbs_cf'] = out.pop('cbs_cf_pct') / 100
    return out.round(3).sort_values('mw', ascending=False)


def additions_by_year(release):
    """New large-turbine capacity per build year vs CBS commissioned capacity (70960NED, NL)."""
    t = cbs('70960NED', filter_="startswith(RegioS,'NL01')", select='Perioden,InGebruikGenomenVermogen_7')
    c = {int(p[:4]): v for p, v in zip(t.Perioden, t.InGebruikGenomenVermogen_7)}
    big = release[(release.build_year_confidence == 'high') & release.first_seen.notna()]
    built = (big.groupby(big.first_seen - 1).kw.sum() / 1000).round(0)
    return pd.DataFrame({'inventory_mw': built, 'cbs_mw_incl_ijsselmeer': pd.Series(c)}).loc[2016:]
