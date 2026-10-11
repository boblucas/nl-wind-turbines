# Method

## Scope

Truth is what the 2026 PDOK orthophoto shows.

| Case | Counts |
|---|---|
| Utility-scale turbine on land | yes |
| Small farm or household turbine, any size, including vertical-axis | yes |
| Base in inland water (lakes, rivers, canals, harbours) | yes |
| Base in the IJsselmeer, or at sea | no |
| Under construction: foundation only, tower without rotor | no |
| Visible in the 2026 photo but dismantled since | yes |
| Traditional windmill (with or without generator), telecom mast, light, flare stack, pond aerator | no |
| Tiny art or experimental turbine | optional: kept if found, not counted as a miss |

Operation is not judged: a finished turbine counts whether or not it runs. A turbine's position is
its tower base; the rotor and its shadow are displaced in the photo and are not the position.

## 1. Candidates and verdicts (labels/turbine_verdicts.csv)

Candidate points came from:

- **Registers**: RIVM "windturbines ashoogte" (January 2026) and OpenStreetMap (July 2025), matched
  within 30 m. RIVM uses OSM as one of its inputs, so agreement between them is not independent truth.
- **Earlier review rounds** of a research project, including points a human reviewer added.
- **Image discovery** (section 3).

Every candidate was checked against crops of the 2026, 2025 and 2024 photos side by side (different
sun angles make a small turbine's pole and rotor shadow readable in at least one year), with known
turbines marked. A first verdict on all ~3,800 points came from an AI assistant (Claude); then a
review queue of 268 cases was ordered so the most informative came first: all cases the assistant
was unsure about, 40 random confident cases to measure the assistant's error rate, then the
medium-confidence cases. A human reviewer checked the first 192, plus 45 newly found turbines. The human verdict overrides the assistant's. The `basis` column says which
one decided.

What the review found in the older register-based list: windmills, telecom masts, power pylons and
lights recorded as turbines; second points 30-80 m from a turbine, usually on its rotor or shadow;
turbines in the IJsselmeer; and small turbines removed between 2024 and 2026. Of 92 RIVM land
turbines without a match, 88 were dismantled in repowering projects.

## 2. Verifier

`verifier.py` scores "is there a finished turbine with its base near this point". Inputs are a 64 m
and a 256 m crop at 0.25 m/px, each in four rotations, encoded by frozen DINOv2-base. The inner CLS,
mean-patch and central-patch tokens plus the context CLS go into a logistic regression (C = 0.001);
the four rotation probabilities are averaged. It was trained on 1,107 human-labelled candidate
locations with five geographic folds (no training point within 1 km of a validation point) and
reached 98.7 % F1 on 64 fresh held-out cases. It is reliable on large turbines and weak on small ones
(it catches about 72 % of known small turbines at score 0.7), and it often fires on the rotor shadow
rather than the base.

## 3. Finding unregistered turbines (discovery.py)

1. A national tile prefilter ranked 128 m tiles with a 64 m halo. For 2026 this was an image-level
   SAM3 model with a presence head fine-tuned on wind labels, run on 1.4 M of the 2.5 M tiles
   (research code, not included). Any tile score works as input.
2. In the 137,000 tiles with a positive score the verifier scored a 4x4 grid of candidate bases.
3. Points explained by a known turbine (within 200 m, or north of it within shadow reach: the photos
   are flown in early spring so shadows are long and point north), by an OSM look-alike, or outside
   the Netherlands were dropped; the rest were grouped within 50 m.
4. The best point of each group was checked visually. Hit rates by verifier score: 0.95-1.0: 64 %;
   0.9-0.95: 50 %; 0.8-0.9: 18 %; 0.7-0.8: 8 %. False hits: aircraft (museums, airfields, gliders),
   birds, railway catenary, bridges, roundabout art, riding arenas, shadows of large turbines.
5. Bases were read off a 10 m grid, because the verifier's point usually sits on the shadow.

This found 51 turbines missing from every register (mostly small farm turbines, a few large
repowered ones). Recall was estimated per turbine class: the pipeline catches 89 % of the known large
and 39 % of the known small turbines, which scales the finds to an estimated ~38 still missing.
Finishing the national prefilter over the remaining 45 % of tiles would add an expected ~2 turbines.

## 4. Specs and energy (power.py)

Capacity, rotor and hub height come from RIVM where a register turbine is within 40 m (one-to-one,
nearest first), otherwise from a ridge regression on the verifier's image features trained on the
matched turbines (cross-validated median error: rotor 10 %, hub 12 %, capacity 21 %).

Annual energy: Global Wind Atlas mean wind speed at 50/100/150 m is interpolated logarithmically to
hub height; with the atlas Weibull k and air density this gives a wind-speed distribution. A generic
power curve (Cp 0.42 up to rated power, cut-in 3 m/s, cut-out 25 m/s) and 12 % losses (wakes,
availability, electrical) turn it into energy. The atlas overestimates Dutch wind; one national scale
factor on wind speed (0.83 for 2026) makes the fleet plus the inland-water parks that CBS counts as
onshore match CBS normalised onshore production (17.4 TWh in 2025). The national total is therefore
calibrated, not predicted; the provincial comparison is the independent check.

## 5. Build year (history.py)

Every turbine location is scored with the verifier in each PDOK photo year 2016-2025 (25 cm imagery
before 2021, 8 cm from 2021). The yearly scores are fitted with an optional older turbine on the
same pad, an absent period, and the current turbine up to 2026; a gap costs 0.6 so one noisy year
does not invent a replacement. The first year of the final present run is `first_seen`. Photos are
flown in February-April, so `first_seen = 2024` means finished between spring 2023 and spring 2024.

For turbines under 500 kW the verifier agreed with a visual read only ~75 % of the time, and the
25 cm photos cannot show them. Their year is a visual read of the 2021-2026 photos
(`labels/build_year_visual.csv`); those clearly present in every year 2021-2025 are `<=2021`.

## Known gaps

- An estimated 20-70 turbines are missing, nearly all small farm turbines among buildings and trees.
- Turbines finished after the spring 2026 flight are not included.
- Three entries are flagged `check_not_a_turbine` in `first_seen_label` and need a human decision.
- Per-turbine energy ignores the turbine's real power curve, its position in a park and downtime.
