# Session summary — 2026-10-04: Kunapipi Mons full-resolution check (Step 4a)

Script: `screener4a_kunapipi_fullres.py` (~55 s first run; radar crops cached in `data/kunapipi/`).
Outputs: `output/screener4a_kunapipi.png`, `output/screener4a_kunapipi_patches.csv`.

## Method
- Cut a ±220 km box out of Herrick swath3 (`dem-combined.tif`, sinusoidal CM 90°E). The whole
  150 km zone lies inside this one swath.
- Slope is computed exactly as in Step 2b (mask 7–23.5 km, 3×3 normalised smoothing, gradient,
  shear correction). The east-west tilt |dz/dx| is kept as well, because Magellan's beam runs
  roughly east-west, so E-W tilt is what changes the local incidence angle.
- C1 and C3 radar are streamed from the USGS Left-Look and Stereo-Look 75 m mosaics. Both are
  uncompressed strip TIFFs, so a window read fetches only the needed bytes (~25 s each at
  300 m with 16 threads).
- Stats are computed on the DEM grid. Sinusoidal pixels are equal area (0.36 km² each).

## Results (150 km zone, 70,677 km²)
|                        | Step 3 (0.1°) | Step 4a (600 m) |
|------------------------|---------------|-----------------|
| C3 imaged              | 85.8%         | 85.8%           |
| stereo topo            | 78.6%         | 77.4%           |
| C3 + topo + slope < 1° | 63.5%         | 61.3%           |
| median slope           | 0.59°         | 0.58°           |
- **The coarse screen holds up.** Of the judgeable ground, 80.5% is under 1° at 600 m and
  98.2% is under 3°. Only 1.4% of the zone is ≥ 3°.
- East-west tilt: 92% of the judgeable ground is under 1° and 70% is under 0.5°.
- The steep ground is (a) the rim of the summit plateau (~85.6–86.0°E, 34.0°S) and (b) a
  ridge belt to the east (~87.5–88.5°E, 34.3°S). The rest of the apron is flat.
- The flat ground is mostly ONE connected network: the largest patch is 25,700 km² and the top 3
  hold 77% of it. Patch-ranking adds little here; the whole apron qualifies.

## ⚠️ New findings / caveats
1. **The catalogue point is not the summit.** The H&B 05-88 centre (34.18°S 86.38°E) lies ~52 km
   ESE of the highest stereo point (33.88°S 85.91°E, +2.04 km). The radial fractures in C1
   converge between the two. The catalogue centre is probably the edifice-outline centroid.
   So the "slope vs distance" profile is relative to the catalogue point, not the summit.
2. **C3 has a gap through the middle of the zone**: a ~0.4°-wide un-imaged strip at ~86.6–87.1°E,
   right beside the summit, plus narrower gaps at ~85.2°E and ~87.4°E. This is why C3 = 86%.
3. **Some C3 strips are visibly noisy.** They look blocky and grainy, e.g. ~84.8°E and
   ~86.9–87.1°E south of 34.4°S, and ~86.7°E north of 33.5°S. Step 4a counts them as "imaged".
   A data-quality mask (local speckle variance, or per-orbit SNR) is needed before change
   detection. Otherwise noise could look like change.
4. The DEM only resolves slopes over ~1.8 km. Radar pixels are ~75–250 m, so sub-km roughness
   (scarps, flow fronts) is invisible to this screen.
5. Left-Look mosaic labels (USGS ISIS + PDS3) give no cycle info, so "is it C1-only?" is still
   open.

## Next steps
1. Build a C3 data-quality mask (speckle/noise) for the zone and re-run the stats.
2. Step 4 proper: predicted slope-induced ΔdB per pixel. This needs the C1 and C3 incidence
   angles at 34°S (MGN SAR User Guide DLAP tables) and the look direction (C1 = left look;
   C3 = left look at a smaller incidence angle). Use E-W tilt + aspect, per the Gao 2026 review.
3. Optionally run the same script on Toci Tholus and Anala Mons (change NAME/LAT0/LON0 and the DEM path —
   swath3 is hard-coded; Toci/Anala may sit in other swaths).

---
# Step 4b — C3 noise mask ✅ (`screener4b_c3_noise_mask.py`)
Outputs: `output/screener4b_noise_mask.png`, `data/kunapipi/c3_noise_mask.npz`
(block lat/lon, sigma_c1, sigma_c3, ratio, noisy, thresh). Cache: `data/kunapipi/radar_{c1,c3}_pairs.npz`
(every 4th 75 m row + the row below, all columns; ~35 s per mosaic with 24 threads).

## Method
- Noise per 2.4 × 2.4 km block = mean |vertical-neighbour difference| × √π/2. A full-res
  spot check first showed that the visibly blocky strip at 87.0°E has 3.5× the jitter, and that the
  84.8°E strip I'd flagged by eye from the 300 m overview is actually clean. Eyeballing the
  downsampled image is unreliable.
- Use **vertical** differences only. The Stereo-Look mosaic is smoothed east-west (C3 horizontal
  σ ≈ 2.5 DN vs vertical ≈ 5.5 DN), which hides noise horizontally.
- Rough terrain raises σ in both cycles (C1 σ is elevated over the fractured eastern flank).
  So the mask uses the **ratio σ_C3 / σ_C1**, in which terrain cancels.
- Threshold = median + 3 robust σ of the ratio, using the lower half: 0.85 + 3×0.12 = **1.22**.
  The histogram is a tight clean peak plus a long tail (a second bump at ~3.3 = the worst blocks).

## Results (150 km zone)
- 12% of blocks are noisy. Clean C3 σ is 5.4 DN; noisy blocks have a median σ of 11.3 DN (≈2× worse).
- Noisy C3 = 11.1% of the zone (13% of the imaged ground). Clean C3 = 74.7% of the zone.
- **Flat + clean C3 + topo = 56.8%** of the zone (was 61.3% in 4a, 63.5% in Step 3). Kunapipi
  still passes comfortably.
- Many noisy pixels already lacked stereo topo (stereo matching fails on noisy data), so the
  mask removes less flat ground than its area suggests.
- Noisy ground is sharp-edged rectangular segments along orbit strips, worst at ~86.9–87.1°E
  (both sides of the central C3 gap) and ~87.5°E south of 34.6°S. Plus one ~10 km block
  near the summit at ~85.6°E 34.05°S, and a mildly noisy strip at ~85.9°E south of 34.8°S.
  The pattern points to instrument/processing segments (per-orbit data-quality), not terrain.

## Caveats
- DN → dB scaling for the USGS mosaics isn't documented in their labels (Magellan products
  usually use 0.2 dB/DN, but the mosaic may be stretched). So noise stays in DN / ratio units.
- The threshold is relative to this box's own distribution. For another target, check that the
  histogram still shows a clean peak + tail.
- Open question: what makes those segments noisy? Check the per-orbit F-BIDR labels or the
  Magellan SAR User Guide (e.g. reduced-burst or low-SNR modes, or the C3 data-rate choices).

## Next
- Step 4 proper (predicted slope-induced ΔdB) on the clean + flat mask.
- Or apply 4a + 4b to Toci Tholus / Anala Mons. Generalise the hard-coded swath3 + target constants first.

---
# Step 4c — slope-bias model (predicted ΔdB) ✅ (`screener4c_slope_bias_model.py`)
Outputs: `output/screener4c_slope_bias.png`, `data/kunapipi/slope_bias.npz`.

## Geometry — now from primary data (no more guessing)
- **GEOM.TAB** in the PDS3 full-res MIDR volumes gives per-orbit BORESIGHT_INCIDENCE_ANGLE, look
  angle, resolution, effective looks, and predicted SNR at several latitudes:
  `https://pds-geosciences.wustl.edu/mgn/mgn-v-rdrs-5-midr-full-res-v1/<vol>/<tile>/geom.tab`
  (fixed-width with NUL padding; columns are in `geom.lbl`). The PDS4 MIDR bundle dropped this table.
  Kunapipi: C1 = MG_0011 F35S083/F35S090 (orbits 909–926); C3 = MG_0122 F35S083 + MG_0101 F35S090
  (orbits 4508–4518).
- At 34.1°S: **C1 incidence 30.7°, C3 16.4°** (14.3° stereo difference). C1 range res 174 m,
  C3 330 m. Predicted SNR: C1 10.8 dB, **C3 19.5 dB**. So the planned SNR does NOT explain the
  noisy C3 blocks (C3 should be cleaner). Their cause is still open.
- Both cycles look left. The track runs N→S at 5.4° east of south (i = 85.5°), so the look azimuth is 84.6° and the radar
  is to the west. The F-BIDR label for orbit 4524 (82.0°E at 42.7°N → 91.3°E at 44.3°S) confirms the track drift.
- DN→dB: σ0_norm[dB] = (DN−1)/5 − 20 (MGN SAR User Guide, Wall et al. 1995, NASA RP-1356, p. 38),
  relative to Muhleman. So **0.2 dB/DN**. Step 4b noise in dB: clean C3 ≈1.1 dB/pixel, noisy ≈2.3 dB.
  Guide PDF: https://pds-imaging.jpl.nasa.gov/software/MGN_SAR_UserGuide.pdf

## Model
bias = 10log10[Muhleman(θ_local)/Muhleman(θ_nominal) × sinθ/cosψ] (scattering + foreshortening
area term; ψ = angle between the surface normal and the radar imaging plane). Fake change = bias_C3 − bias_C1.
- A slope facing the radar: 1° → **+0.37 dB**, 3° → +1.19, 5° → +2.19 (scattering-only: +0.23/+0.74/+1.34).
- A slope facing away: 1° → −0.34, 3° → −0.94, 5° → −1.46. **Sign depends on aspect.** The July note
  ("always C3 brighter", 1° = +0.15 dB) was wrong on the sign and low on the magnitude.

## Results (clean C3 + stereo topo, 150 km zone)
- Predicted |fake change|: median **0.11 dB**; 83% < 0.25 dB, **96.6% < 0.5 dB**, 99.4% < 1 dB.
- High-bias ground (≥0.5 dB) = the summit plateau rim (85.6–86.0°E) and the eastern ridge belt. Same
  places as the slope map. Every pixel with slope < 1° also has bias < 0.5 dB. A further 16.7% of the ground
  is steeper than 1° but still under 0.5 dB, because it's tilted N–S, which the radar barely notices. So a
  bias-based mask is less wasteful than the slope<1° rule.

## ⚠️ Validation against the real C3 − C1 difference — big lessons
1. **Stereo parallax misregisters the mosaics by kilometres.** The mosaics are projected on a 6051 km
   sphere, so ground at height h shifts toward the radar by h·cotθ. Cross-correlation measured C3 ≈ 2.4 km [CORRECTED 2026-10-10: ≈2.1 km — column-width bug; see session_2026-10-10_alignment.md]
   WEST of C1 around Kunapipi. The shift grows by 1.25–1.66 m per m of height (theory 1.72), and is zero at
   z ≈ 10.6–11.3 km (≈ the 6051 km sphere). Only 30–66 windows matched confidently, because C1 and C3 look different.
   **Any C1/C3 pixel comparison must be orthorectified with the DEM first.** 4c does this (shift each
   DEM pixel by h·cotθ per cycle, h = z − 11 000 m).
2. Each C3 strip has its own calibration level (±1 dB blocks). It's removed with a 19 km running median.
   There's an overall C3−C1 offset of +1.5 dB.
3. At 600 m the real difference is speckle-dominated (2.1 dB spread, ~16 samples/pixel). Averaged to 3 km,
   0.75 dB; at 9 km, 0.43 dB.
4. **The prediction shows up only weakly in the real data**: correlation r = 0.02–0.14, and the response is
   0.2–0.35 of predicted, at block sizes from 0.6 to 9 km. Possible reasons (not yet separated): the real
   angular law is flatter than Muhleman; DEM slope noise dilutes the predictor; the strip-level filter
   removes some signal; parallax residuals.
5. **The dominant real C3−C1 signal is surface texture** [REVISED 2026-10-10: ~0.6 dB for the brightest features, not ~1 dB; the C1-sorted view was inflated by regression to the mean]: at 3 km, the radial fractures/lineaments are
   ~1 dB darker in C3. Rough terrain has a flatter angular curve than Muhleman, so it's over-corrected at
   16°. (Part of this could be residual misregistration of thin bright lines.) This "surface-type" effect is
   ~5–10× bigger than the slope bias, and it is a confound in its own right. A change detector must
   compare like-with-like textures or model unit-specific angular laws.

## Takeaway for the screener
- Slope bias is small at Kunapipi and can be masked (|pred| ≥ 0.5 dB → ~3% of the ground). It's **not**
  the limiting factor. The limits are, in order: speckle (needs km-scale averaging), surface-type angular
  response, per-strip calibration, and co-registration.
- The noise floor for a C3−C1 change at Kunapipi is ≈0.75 dB at 3 km and ≈0.45 dB at 9 km. A real new lava
  flow (typically several dB brighter) over several km² would still clear it.

## Next
- Validate the parallax correction properly (cross-correlate after correction; expect ~0 shift).
- Model surface-type: classify units (e.g. by C1 brightness/texture) and compare C3−C1 per unit, using
  the residual spread *within* a unit as the change-detection noise floor.
- Write up the Kunapipi result (Steps 4a–c) as a one-page summary. Then generalise to Toci Tholus / Anala Mons.
