# Dataset card: release/turbines.csv (2026 edition)

One row per wind turbine standing on Dutch land or inland water (IJsselmeer and sea excluded) in the
2026 PDOK aerial photographs. 3,446 rows. Totals and calibration constants are in `metadata.json`.

| Column | Meaning |
|---|---|
| `turbine_id` | stable id of the checked candidate point (see `labels/turbine_verdicts.csv`) |
| `rd_x`, `rd_y` | tower base, RD New (EPSG:28992), metres; typical error a few metres, worse for small turbines among buildings |
| `longitude`, `latitude` | the same point in WGS84 |
| `candidate_source` | where the point came from: `rivm+osm`, `rivm`, `osm`, `earlier_review`, `human_added`, `image_discovery` |
| `basis` | who decided it is a turbine: `human`, or the assistant with `assistant_high` / `assistant_medium` confidence |
| `note` | short assistant note from the visual check (empty for human verdicts) |
| `kw` | rated capacity, kW |
| `rotor_m`, `hub_m` | rotor diameter and hub height, m |
| `spec_source` | `rivm` (register turbine within 40 m) or `image_estimate` |
| `hub_wind_ms` | calibrated mean wind speed at hub height, m/s |
| `annual_mwh` | expected production in a normal wind year, MWh |
| `capacity_factor` | `annual_mwh / (kw × 8.76)` |
| `first_seen` | first PDOK photo year in which the turbine stands (numeric; empty when not a single year) |
| `first_seen_label` | `first_seen` as text, or `<=2016` (large turbines), `<=2021` (small turbines), `unknown`, `check_not_a_turbine` |
| `replaced_older_turbine` | an older turbine stood on the same spot before a gap |
| `build_year_source` | `classifier`, `visual`, `present_2021_2025` |
| `build_year_confidence` | `high` (large turbines), `medium` (small, visual), `none` |

## Accuracy

See the README. In short: precision and recall about 99 % each; capacity per province within 1.5 %
of CBS; per-turbine energy ±25 %; large-turbine build years exact in 30 of 31 blind checks.

## Limitations

- Coverage is the 2026 photo: a turbine finished later is missing, one dismantled since is present.
- Small turbines dominate the remaining errors, both missed turbines and uncertain build years.
- Energy is modelled from a wind atlas and a generic power curve; it is not measured production.
- Three rows (`check_not_a_turbine`) are unresolved: a tall tower without a visible rotor, a
  turbine that may have been removed, and roundabout art.
- Small farm turbines sit on private farmyards. Positions are public in the photos and in OSM, but
  combined with addresses they describe a household's installation; they are published per point.

Licence: ODbL 1.0 (see LICENSE-DATA).
