"""How labels/ was made from the research repository (kept for provenance; not needed to use the data).

Reads the research checkout at --research (default ../wind) and writes:
  labels/turbine_verdicts.csv   one row per checked candidate point
  labels/build_year_visual.csv  visually read first-seen year of small turbines
Free-text comments by the human reviewer are not exported; only fixed negative-reason codes are.
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

REASON_CODES = {'telecom_mast', 'light_pole', 'foundation_only'}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--research', default=str(Path(__file__).resolve().parents[2] / 'wind'))
    parser.add_argument('--out', default=str(Path(__file__).resolve().parents[1] / 'labels'))
    args = parser.parse_args()
    research, out = Path(args.research), Path(args.out)

    d = pd.read_csv(research / 'artifacts/inventory_v2/inventory_all_decisions.csv')
    registers = pd.read_parquet(research / 'artifacts/candidates.parquet')
    dist, j = cKDTree(registers[['x', 'y']].values).query(d[['rd_x', 'rd_y']].values)
    group = np.where(dist < 1, registers.source_group.values[j], 'other')
    source = np.select(
        [d.origin == 'rivm_gap', d.entry_id.str.startswith('U'), d.origin == 'discovery',
         group == 'both', group == 'rivm_only', group == 'osm_only'],
        ['rivm', 'human_added', 'image_discovery', 'rivm+osm', 'rivm', 'osm'], 'earlier_review')

    verdict = np.select(
        [d.status == 'turbine', d.status == 'uncertain', d.assistant_verdict == 'duplicate_offset',
         d.assistant_verdict == 'out_of_scope'],
        ['turbine', 'unsure', 'duplicate', 'out_of_scope'], 'not_turbine')
    human = d.basis == 'human'
    note = np.where(human, d.note.where(d.note.isin(REASON_CODES), ''), d.note.fillna(''))
    labels = pd.DataFrame({
        'point_id': d.entry_id, 'rd_x': d.rd_x.round(2), 'rd_y': d.rd_y.round(2),
        'candidate_source': source, 'verdict': verdict,
        'basis': np.where(human, 'human', d.basis.str.replace('assistant_', 'assistant_')),
        'note': note})
    out.mkdir(parents=True, exist_ok=True)
    labels.to_csv(out / 'turbine_verdicts.csv', index=False)

    small = pd.read_csv(research / 'annotations/assistant_small_build_year_v1.csv')
    small[['entry_id', 'visual_first_seen']].rename(columns={'entry_id': 'point_id'}).to_csv(
        out / 'build_year_visual.csv', index=False)
    print(labels.groupby(['verdict', 'basis']).size().to_string())


if __name__ == '__main__':
    main()
