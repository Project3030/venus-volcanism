# Session 2026-11-07 — Toci Tholus set-up, Steps 4a–4b

## Target file: `targets/toci.toml`
- Hahn & Byrne 05-107: 29.50°N, 355.30°E, diameter 237 km → zone radius 119 km (Step 3 rule: radius, capped at 150).
  Box half-width 190 km (27.8–31.2°N, 353.3–357.3°E). Step 3 rank #2 of large volcanoes (62% flat).
- DEM swath `maxwella` (centre meridian 351°E): heights reach ~358°E at 28–30°N, ~356°E at 31.5°N; 74–89% valid per row.
- **Incidence:** the full-res MIDR archive has no 30°N tile at this longitude (tile list has f25n357 but no f30n35x).
  - C1 (MG_0006 F25N357, orbits 492–522) up to 27.8°N. The C1 look-angle plan is the same at all longitudes
    (at 28°N: 42.84–43.0° at 35, 85, 330, 355°E), so 29.9/32.1°N rows come from MG_0001 F30N332 (42.29°, 41.51°).
  - C3 (MG_0124 F25N357, orbits 4079–4109) up to 27.2°N. The C3 plan varies by longitude (~24° at 30°N near 85°E and
    160°E vs 32.4° at 27°N here), so rows at 29.5/32°N are a **linear extrapolation** (+0.248°/°): 32.99°, 33.61°.
  - At the summit: C1 ≈ 42.4°, C3 ≈ 33.0° (difference ~9.4°, smaller than Sif's 13.4° and Kunapipi's 14.3°).
- **No Cycle 2:** F-BIDR scan, orbits 2200–2330 over the box: left-looking C2 ends at 2218 (~341°E, 23 May 1991); 2219–2330
  are right-looking and image only the far south. Same as Sif → 4g skipped. GEOM tables and scan in the session scratchpad.

## Step 4a (`output/toci/screener4a_fullres.png`, `screener4a_patches.csv`)
| | Step 3 | Step 4a |
|---|---|---|
| imaged by C3 | 100% | 100% |
| stereo topo | 97.4% | 78.7% (DEM seam mask removes 15% of the box) |
| C3 + topo + slope < 1° | 62.0% | 56.7% |
| median slope | 0.78° | 0.65° |
- Flattest target so far: of judgeable ground 72% < 1°, 95% < 2°. Steep only within ~15 km of the summit (4.4° at 5 km).
- Two huge flat patches (12,186 km² E of summit, 7,171 km² W) hold most of the flat ground.
- DEM artefact bands masked at 353.2–353.3, 354.5–354.6, 355.0–355.1, 356.1–356.2, 356.4–356.5°E. Weaker N-S streaks
  remain in the E-W tilt map S of the summit (355.0–355.3°E, 28–29.3°N), like Sif's 351.2°E band: watch them in 4c–4f.
- C1 (Left-Look) has two gap strips at ~353.5 and ~354.1°E (west edge of the zone); C3 gaps only at the NE box corner.

## Step 4b
Noise threshold 1.34 (Sif 1.29, Kunapipi 1.22). Only 2.5% of the zone is noisy C3. Flat + clean C3 + topo: **54.8%**
(Sif 34.5%, Kunapipi ~59%).

## Next
1. Toci 4d → 4c → 4e → 4f (4g skipped).
2. Sif: consider tightening the DEM seam mask for the ~351.2°E band.
3. Optional: Niobe Planitia (Sulcanese et al.) as a second blind validation.
