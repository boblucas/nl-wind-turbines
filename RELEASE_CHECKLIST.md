# Release checklist

Nothing has been published under a licence yet. **decision** items need the author, **check** items
need a look.

- [x] **decision: code licence**: MIT. (MIT or Apache-2.0); replace `LICENSE` and the `license` field.
- [x] **decision: dataset licence**: ODbL 1.0. CC BY 4.0 fits the imagery, wind atlas and CBS inputs, but see
      the next item.
- [x] **check: OpenStreetMap / ODbL**: resolved by publishing under ODbL. 2,296 turbine positions come from RIVM+OSM or OSM matches.
      Either publish the dataset under ODbL, or replace OSM-derived positions with image-read bases.
- [ ] **check: RIVM and Kadaster terms** on their publisher pages.
- [x] **decision: model weights**: MIT, with the code. (`src/nlwind/model/classifier.joblib`, 100 KB, logistic regression
      on DINOv2 features). DINOv2 is Apache-2.0.
- [x] **decision: privacy**: publish per point. Small farm turbines identify a farm when combined with addresses. They are
      visible in public imagery and in OSM; decide whether to publish them per point.
- [ ] **check: the three `check_not_a_turbine` rows** before release.
- [ ] **check:** `labels/turbine_verdicts.csv` holds assistant notes only; the human reviewer's free-text
      comments were deliberately not exported (tools/export_from_research.py).
