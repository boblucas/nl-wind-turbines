"""nlwind <command>: the stages that turn public data and the labels into release/turbines.csv."""
import argparse
import json

import numpy as np
import pandas as pd

from .config import DATA, RELEASE


def cmd_download(args):
    from . import sources
    sources.download_rivm()
    sources.download_osm()
    sources.download_wind_atlas()
    sources.download_boundary()


def cmd_features(args):
    from .inventory import turbines
    from .power import DATA_FEATURES, image_features
    t = turbines()
    DATA.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(DATA_FEATURES, turbine_id=t.turbine_id.values, features=image_features(t))


def cmd_history(args):
    from .history import score_years
    from .inventory import turbines
    score_years(turbines()).to_csv(DATA / 'history_scores.csv', index=False)


def cmd_release(args):
    from .history import build_years
    from .inventory import turbines
    from .power import DATA_FEATURES, cbs_onshore, estimate
    t = turbines()
    z = np.load(DATA_FEATURES, allow_pickle=True)
    features = pd.DataFrame(z['features'], index=z['turbine_id']).loc[t.turbine_id].values
    twh, mw = cbs_onshore(args.cbs_year)
    power, meta = estimate(t, twh, features)
    years = build_years(t, pd.read_csv(DATA / 'history_scores.csv'), power.kw)
    release = pd.concat([t, power.round({'kw': 1, 'rotor_m': 1, 'hub_m': 1}), years.drop(columns='turbine_id')], axis=1)
    RELEASE.mkdir(parents=True, exist_ok=True)
    release.to_csv(RELEASE / 'turbines.csv', index=False)
    meta.update(turbines=len(release), capacity_mw=round(release.kw.sum() / 1000, 1),
                annual_twh=round(release.annual_mwh.sum() / 1e6, 2), cbs_year=args.cbs_year,
                cbs_capacity_mw=mw)
    (RELEASE / 'metadata.json').write_text(json.dumps(meta, indent=1))
    print(json.dumps(meta, indent=1))


def cmd_validate(args):
    from .validate import additions_by_year, by_province
    release = pd.read_csv(RELEASE / 'turbines.csv')
    print(by_province(release).to_string())
    print(additions_by_year(release).to_string())


def cmd_sheets(args):
    from .sheets import render
    cases = pd.read_csv(args.cases)
    markers = pd.read_csv(RELEASE / 'turbines.csv')[['rd_x', 'rd_y']].values if args.markers else None
    n = render(cases, args.out, years=args.years, half=args.half, px=args.px, rows=args.rows,
               cols=args.cols, markers=markers, grid=args.grid)
    print(n, 'sheets in', args.out)


def main():
    parser = argparse.ArgumentParser(prog='nlwind')
    sub = parser.add_subparsers(required=True)
    sub.add_parser('download', help='RIVM, OSM, Global Wind Atlas, NL boundary').set_defaults(func=cmd_download)
    sub.add_parser('features', help='image features of every turbine (GPU)').set_defaults(func=cmd_features)
    sub.add_parser('history', help='verifier score per turbine and photo year 2016-2025 (GPU)').set_defaults(func=cmd_history)
    p = sub.add_parser('release', help='specs, energy and build year -> release/turbines.csv')
    p.add_argument('--cbs-year', type=int, default=2025)
    p.set_defaults(func=cmd_release)
    sub.add_parser('validate', help='compare the release with CBS').set_defaults(func=cmd_validate)
    p = sub.add_parser('sheets', help='contact sheets for visual checks (CSV with case,x,y[,note])')
    p.add_argument('cases')
    p.add_argument('out')
    p.add_argument('--years', type=int, nargs='+', default=[2026, 2025, 2024])
    p.add_argument('--half', type=float, default=50)
    p.add_argument('--px', type=int, default=300)
    p.add_argument('--rows', type=int, default=4)
    p.add_argument('--cols', type=int, default=1)
    p.add_argument('--markers', action='store_true', help='mark released turbines in cyan')
    p.add_argument('--grid', action='store_true', help='10 m ticks for reading base offsets')
    p.set_defaults(func=cmd_sheets)
    args = parser.parse_args()
    args.func(args)


if __name__ == '__main__':
    main()
