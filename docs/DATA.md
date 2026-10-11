# Data sources

| Source | Used for | Publisher | Licence (check before release) |
|---|---|---|---|
| PDOK Luchtfoto RGB, `2016_ortho25` ... `2026_orthoHR` (WMS) | all visual checks, verifier, build year | Beeldmateriaal Nederland via PDOK | CC BY 4.0 |
| Windturbines ashoogte actueel (WFS) | candidate points, capacity, rotor, hub height, land/water flag | RIVM (Atlas Leefomgeving) | see data.overheid.nl entry |
| OpenStreetMap: `generator:source=wind`, and towers, masts, windmills, chimneys, flares | candidate points, look-alike filter | OpenStreetMap contributors | ODbL 1.0 |
| Global Wind Atlas 3: wind speed 50/100/150 m, Weibull k, air density | energy model | DTU / World Bank | CC BY 4.0 |
| CBS StatLine 82610NED and 70960NED | calibration and validation | CBS | CC BY 4.0 |
| Bestuurlijke gebieden, landgebied | country boundary | Kadaster via PDOK | see PDOK entry |
| DINOv2-base (`facebook/dinov2-base`) | frozen image encoder | Meta | Apache-2.0 |

The release is published under ODbL 1.0 because positions taken from OpenStreetMap make it a derived
database of OSM.
