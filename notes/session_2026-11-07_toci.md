# Session 2026-11-07 — Toci Tholus, Steps 4a–4f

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

## Step 4d
- Parallax is small here (theory 0.45 m/m, 399 m at the median height): the angle difference is only ~9°.
- Relief scale 150 km (top of the range: with weak parallax the choice hardly matters). C3 offset −2.76 km E / +0.04 km N;
  strips E −3.03…−2.53 km, N −0.61…+0.31 km (a smaller N-S staircase than Sif/Kunapipi).
- Held-out (checkerboard): constant 49% ≤300 m / 78% ≤600 m; strip-local **100% / 100%**, 26 m E-W spread.

## Step 4c
- C1 42.4°, C3 33.0° (extrapolated), look azimuth 84.8°. 1° toward the radar = **+0.09 dB** (Sif 0.14, Kunapipi 0.37).
- 99.0% of clean judgeable ground has |predicted bias| < 0.25 dB; 99th percentile 0.25 dB. Slope is a non-issue at Toci,
  so the C3 extrapolation error (a few tenths of a degree) doesn't matter.
- Calibration offset −0.59 dB. Real C3−C1 spread at 3 km **0.23 dB** (Sif 0.36, Kunapipi 0.56).

## Step 4e
- 91,941 usable pixels; b = 0.44. Noise floor 0.87 / 0.34 / **0.23** / 0.14 / **0.09 dB** at 0.6 / 1.8 / 3 / 5.4 / 9 km:
  the quietest target by far (half of Kunapipi). Terrain classes gain nothing here.
- Beyond ±3σ at 3 km: 5 brighter / 13 darker (chance ~5 each).
- Only 4 patches ≥ 9 km², all darker in C3, all 16–20 km from the summit on the brightest/roughest class (B5/R3):
  #1 29.38/355.43 (23.8 km², −1.47 dB), #2 29.37/355.24 (19.8, −1.14) trustworthy; #3, #4 on slopes 3.0°/1.6° (not).
- Chips: #1 and #2 sit on bright E-W fracture lines/scarps south of the summit, present in both cycles, just dimmer in C3.

## Step 4f
- Planted fakes: detected **96–100% at ±2 to ±4 dB** (median ~24 km²): the best sensitivity of any target.
  Held-out survival 88%. Thresholds: E-W dipole > 0.44, shape %ile > 89, edge %ile > 91.
- **Both trustworthy candidates flagged as topography** (shape 100th / edge 100th percentile: they ARE the fracture walls).
  **0 survivors.** 4g skipped (no C2).

## Verdict for Toci
**No change detected between Sep 1990 and Feb 1992**, with the best sensitivity so far: a new 20–25 km² flow changing
brightness by ±2 dB anywhere on trustworthy ground (~55% of the zone) would have been found ~96–100% of the time.
Caveat: only one later date (no C2), and ~45% of the zone (DEM gaps/bands, C1 gap strips, steep summit) isn't covered.

## Next
1. Write up the three-target comparison (Kunapipi null, Sif = Sulcanese flow re-found, Toci null) as a summary.
2. Sif: consider tightening the DEM seam mask for the ~351.2°E band.
3. Optional: Niobe Planitia (Sulcanese et al.) as a second blind validation.
4. Pipeline weak spot: C2 alignment (35% ≤600 m at Kunapipi).
