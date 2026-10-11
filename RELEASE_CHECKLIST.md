# Release checklist

**decision** items need the author, **check** items need a look.

- [x] **decision: code licence**: MIT (`LICENSE`).
- [x] **decision: classifier weights** (`src/nlwind/model/classifier.joblib`, 100 KB, logistic regression
      on DINOv2 features): MIT, with the code. DINOv2 itself is Apache-2.0.
- [x] **decision: dataset licence**: ODbL 1.0 (`LICENSE-DATA`). 2,296 turbine positions come from
      RIVM+OSM or OSM matches, which makes the release a derived database of OpenStreetMap.
- [x] **decision: privacy**: small farm turbines are published per point.
- [ ] **check: RIVM and Kadaster terms** on their publisher pages.
- [ ] **check: the three `check_not_a_turbine` rows** before a public release.
- [ ] **check:** `labels/turbine_verdicts.csv` holds assistant notes only; the human reviewer's free-text
      comments were deliberately not exported (tools/export_from_research.py).
