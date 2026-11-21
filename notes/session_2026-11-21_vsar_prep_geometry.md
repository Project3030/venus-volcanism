# Session 2026-11-21 — Preparing for Shukrayaan-1: where Magellan already viewed Venus at ~35°

## Why
ISRO's Venus Orbiter Mission (Shukrayaan-1; launch planned 29 March 2028) carries VSAR, an S-band radar at
Magellan's exact wavelength (12.6 cm), ~30 m resolution, proposed incidence ~35°, with HH among its polarisations
(VEXAG presentation, Nov 2025; details in memory/notes, not repeated here). Its team plans "one-to-one comparisons
with Magellan observations of volcanic provinces". Our controls showed that comparing images taken at different
angles produces false alarms. So the first preparation step is a map of where Magellan already viewed the ground
at about VSAR's angle.

## Method
- `tools/magellan_geometry_crawl.py` downloads every GEOM.TAB from the 127 Magellan MIDR volumes on PDS (F-, C1-,
  C2-, C3-MIDR and polar tiles), plus the F-BIDR label of each orbit listed (mission phase, look direction).
  Result: 30,611 geometry points (orbit, lat, lon, incidence, resolution, ...). Cached in `data/magellan_geom/`.
- `tools/magellan_35deg_map.py` puts them on a 1° grid per cycle and look side (nearest point within 1.5°), maps
  the closest Magellan incidence to 35°, and reads off VSAR's named targets (USGS nomenclature centres and
  diameters) and our eight sites. Options `--angle` and `--tol` change the target angle and tolerance.
- Two quirks handled:
  - The 1991 tables store the orbit number in 3 characters, so C1 orbits ≥ 1000 lost their thousands digit.
    All such orbits belong to Cycle 1 or the first orbits of Cycle 2, which the labels show were all
    left-looking, so they are set to Cycle 1, left.
  - Orbits without a label take the phase and look of the nearest labelled orbit within 15 orbits
    (79 points dropped).
- Checked against values measured earlier at our sites: Sif C1 44.5°/C3 31.1°, Kunapipi C1 30.7°/C3 16.4°/C2 25.2°,
  Niobe C1 44.4°/C3 25.2°/C2 24.9°. All match.

## Results
`output/magellan_35deg_map.png`, `output/magellan_35deg_targets.csv`, `output/magellan_coverage_by_cycle.csv`

| Cycle and look side | share of Venus in our grid | within ±3° of 35° | median incidence |
|---|---|---|---|
| Cycle 1, left | 73% | 11.7% | 30.8° |
| Cycle 2, left | 11% | 1.8% | 30.5° |
| Cycle 2, right | 28% | 0.0% | 24.8° |
| Cycle 3, left | 23% | 1.6% | 23.4° |

- Some Magellan cycle viewed the ground within ±2° of 35° on **~9%** of Venus, within ±3° on **~14%**, within ±5° on
  ~24%. These are lower bounds: the grid only covers 84% of Venus because the tables sample every 2–5°, which leaves
  thin false gaps (the white streaks in the map).
- The 35° ground is mostly two Cycle 1 belts, about **45–55°N and 22–32°S**, all longitudes, plus a Cycle 3 patch at
  ~20–40°N, 330–360°E and around Maxwell Montes.
- **Our sites:**
  - **Toci Tholus and its control: Cycle 3 at 33.1° (1.9° from 35°).** The best-placed of our sites.
  - **Sif Mons: Cycle 3 at 31.1° (3.9° off).** Much closer than the 13–19° differences we fought with C1 vs C3, but
    not equal. Cycle 1 at Sif was 44.5°.
  - **Niobe: best is Cycle 1 at 44.4° (9.4° off).** A VSAR-vs-Magellan comparison at Niobe will still mix angle and
    change.
  - Kunapipi: Cycle 1 at 30.7° (4.3° off).
- **VSAR targets with most of their area within ±3°:** Stuart crater, Ushas Mons, Aramaiti Corona (100%), Maxwell
  Montes (86%), Alpha Regio (67%), Tellus Tessera (47%), Dione Regio (46%), Xi Wang-mu Tessera (46%),
  Tilli-Hanum Planitia (33%). Sif Mons, Gula Mons, Beta Regio and most equatorial targets: 0%.

## What this means
- A clean "same wavelength, same angle" comparison with VSAR will be possible on roughly a tenth of Venus, mostly at
  mid-latitudes. The equatorial volcanic rises (Beta, Eistla, Atla-type terrain) were seen by Magellan at 40–46°.
- At Sif the angle gap shrinks from ~13° to ~4° if VSAR is compared with Cycle 3. At Toci it is ~2°. That makes
  Sif and Toci the natural first targets for our tool when VSAR data arrive.
- **Ready-made test for the angle problem:** where Magellan's own cycles cross 35°, and VSAR will see 35°, any
  difference is not an angle effect. Those belts are also where controls should be drawn from.

## Limits
- GEOM.TAB values are the mission's predicted geometry at swath centre, not measured per pixel. Incidence across
  a 25 km swath varies by a few degrees.
- Flat-ground incidence: local slopes change it.
- **VSAR's angle (~35°) is a proposed value and its look direction (left or right) is not published.** Magellan
  Cycle 1 and 3 looked left (west-facing slopes lit). A right-looking VSAR would light opposite slopes, which
  matters as much as the angle on rough ground. Re-run with `--angle` when the design is final.
- The grid is approximate (1°, nearest point within 1.5°); for a specific site, check the tile's GEOM.TAB directly.
