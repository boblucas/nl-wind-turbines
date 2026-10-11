All wind turbines in the Netherlands as observered on aerial photography (PDOK, 2021..2026). Including year of installation and capacity estimation.

This whole repo is AI slop, but the basic idea is pretty solid and I verified all the work by hand. It's better than 99% F1 (eg: less than 1% of all wind turbines are missing, and less than 1% of all detected wind turbines are incorrect) based on verifying random samples myself. I believe it to be significantly better than the datasets available currently (RIVMs database notably). Especially if you are also interested in small turbines.

Rest of this README is AI.

# nl-wind-turbines: every wind turbine on Dutch land

`nlwind` builds an inventory of the wind turbines standing on Dutch land (including inland water
outside the IJsselmeer) as they appear in the 2026 aerial photographs of Beeldmateriaal Nederland
(via PDOK). For every turbine it gives the position of its base, rated capacity, rotor diameter, hub
height, expected annual energy in a normal wind year and the first photo year in which it stands.

Why: the public registers disagree and lag. RIVM's list still holds dismantled turbines and misses
new ones; OpenStreetMap misses many small farm turbines and contains windmills, masts and duplicates.
Aerial imagery shows what is actually standing.

## Release (2026)

[`release/turbines.csv`](release/turbines.csv): **3,446 turbines, 6,273 MW, about 15.2 TWh per year.**
One row per turbine, RD New (EPSG:28992) and WGS84 coordinates. Columns and limitations:
[docs/DATASET_CARD.md](docs/DATASET_CARD.md).

| Turbine size | Count | Capacity | Energy per year |
|---|---:|---:|---:|
| under 100 kW | 1,213 | 30 MW | 44 GWh |
| 0.1-1 MW | 615 | 461 MW | 659 GWh |
| 1-3 MW | 713 | 1,777 MW | 3,431 GWh |
| 3-6 MW | 816 | 3,388 MW | 9,510 GWh |
| over 6 MW | 89 | 617 MW | 1,579 GWh |

What counts as a turbine: a finished electricity-generating turbine (tower with mounted rotor) whose
base is on land or inland water, of any size, visible in the 2026 photo. Not counted: IJsselmeer and
sea, construction sites, traditional windmills, masts and look-alikes. Dismantled-since turbines that
still stand in the photo count. Full rules: [docs/METHOD.md](docs/METHOD.md#scope).

## Accuracy

- **Precision ≈ 99 %.** Every candidate point was checked visually against the 2026, 2025 and 2024
  photos. A human reviewer then checked 192 of the 268 ambiguous or randomly drawn cases in the
  review queue, plus 45 newly found turbines. All 40 random confident verdicts agreed with the
  reviewer (0/40 errors; with this sample the error rate is below ~7 % at 95 % confidence, the 99 %
  figure is an estimate, not a bound).
- **Recall ≈ 99 % (98-99.5 %).** 51 turbines missing from every register were found by scanning the
  imagery. Scaling by how often the scan catches known turbines (89 % of large, 39 % of small) leaves
  an estimated ~38 turbines still missing (plausible range 20-70), almost all small farm turbines.
- **Capacity** per province matches CBS 2024 within 1.5 % outside Flevoland and Fryslân (whose CBS
  totals include IJsselmeer parks). Turbines without a register match get specs from the image:
  median error 10 % rotor, 12 % hub height, 21 % capacity, but they are only 44 MW in total.
- **Energy** is calibrated to CBS normalised onshore production nationally; per-province capacity
  factors are within 1.8 percentage points of CBS on average. Treat one turbine's value as ±25 %.
- **Build year**: for large turbines a blind visual check matched 30 of 31 exactly (the other was one
  year off); new capacity per year follows the CBS commissioning pattern. Small turbines were read
  visually from the 2021-2026 photos; before 2021 they are only labelled `<=2021`.

## Quick start

```bash
git clone <repo-url> nl-wind-turbines && cd nl-wind-turbines
uv venv --python 3.13 && uv pip install -e ".[all]"
pytest

python -c "import pandas as pd; t = pd.read_csv('release/turbines.csv'); print(t.kw.sum() / 1e3, 'MW')"

# reproduce the release from the labels (one GPU, about two hours, mostly image downloads)
nlwind download            # RIVM, OSM, Global Wind Atlas, boundary
nlwind features            # image features of every turbine (specs for unregistered turbines)
nlwind history             # verifier score per turbine and photo year 2016-2025
nlwind release             # specs, energy, build year -> release/turbines.csv
nlwind validate            # compare with CBS
```

The turbine list itself comes from [labels/](labels/): one verdict per checked candidate point.
How candidates were generated and checked, and how to find turbines that no register lists, is in
[docs/METHOD.md](docs/METHOD.md). Data sources and licences: [docs/DATA.md](docs/DATA.md).

## Repository layout

```
src/nlwind/   sources (downloads), imagery (PDOK crops), verifier (DINOv2 + logistic regression,
              weights in model/), discovery (finding unregistered turbines), sheets (contact sheets for
              visual checks), inventory, power, history (build year), validate (CBS), cli
labels/       turbine_verdicts.csv (every checked point), build_year_visual.csv (small turbines)
release/      turbines.csv and metadata.json
tools/        export_from_research.py (how labels/ was made from the research repository)
docs/         METHOD, DATASET_CARD, DATA
```

## Licence and attribution

Code and classifier weights: MIT ([LICENSE](LICENSE)). Data in `release/` and `labels/`: Open Database
License 1.0 ([LICENSE-DATA](LICENSE-DATA)), because part of the positions derive from OpenStreetMap.
Maps, charts and statistics made from the data only need attribution; a redistributed modified or
extended database must stay ODbL. Credit the sources in [docs/DATA.md](docs/DATA.md): Beeldmateriaal
Nederland / PDOK, RIVM, OpenStreetMap contributors, Global Wind Atlas (DTU), CBS and Kadaster.
