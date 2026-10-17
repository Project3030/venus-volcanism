# Session summary — 2026-10-10: C1/C3 alignment check (Step 4d) ✅

Script: `screener4d_alignment_check.py` (~6 min). Outputs: `output/screener4d_alignment.png`,
`data/kunapipi/ortho_c1_c3.npz` (corrected C1 and C3 on the row-pair grid: every 4th 75 m row ×
75 m columns, float16, plus off_e, off_n, relief_km).

## Method
- Matcher: average both mosaics to 300 m (linear power), take 64 px (19 km) windows, find the 2-D
  shift (±20 px E-W, ±3 px N-S) by cross-correlating high-passed brightness, with a sub-pixel parabola
  peak. Accept z > 5 and not at the search edge. This gives ~1,100 confident matches, vs ~30–66 for
  the earlier 75 m strip matcher. C1 and C3 look different, so you need big 2-D windows.
- Honest test: the model is fitted on the even checkerboard windows and judged on the odd ones.

## ⚠️ Bug found and fixed (affects earlier numbers)
The mosaic columns are 75 m **at the equator**, so on the ground they're 75·cos(lat) wide (62 m at 34°S).
The earlier matchers (4c exploration, first 4d draft) used 75 m, overstating E-W shifts by 21%. The
"C3 ≈ 2.4 km west" figure in the 2026-10-04 notes is really **≈ 2.1 km**, and the "1.25–1.66 m/m" slopes
were inflated too. The orthorectification code itself always used true ground metres.

## Findings
1. **The sphere model is wrong.** The raw shift grows only −0.49 m per m of height above the 6051 km
   sphere, against −1.72 in theory. The naive correction (4c) gets the average right, but over-corrects high
   ground and under-corrects low ground (trend +1.25 m/m, middle half ±450 m, only 17% within 600 m).
2. **Parallax follows LOCAL relief**: height minus a ~50 km (Gaussian σ) smoothed surface. At that
   scale the free-fit slope is −1.58, close to theory's −1.72, which fits a SAR processor that used a
   smooth regional reference surface (hypothesis; not confirmed from the documentation).
3. **There's a constant C3 offset**: C3 shows features **2.12 km west** and 0.46 km north of C1, on top
   of parallax. The cause is unknown (orbit/ephemeris registration between cycles, or the reference surface
   sitting ~1.2 km off the true mean height). Which cycle is "right" in absolute terms isn't known;
   C1 is treated as the reference.
4. **The fitted model works on held-out windows**: median shift −1 m, middle half −193 to +180 m, 68% within
   300 m, **99% within 600 m**, no height trend (−0.05 m/m), N-S −25 m. Typical remaining misalignment
   ≈ 270 m, about the 300 m matching resolution. A few windows at the W edge (~84.5°E, outside the zone)
   are still 600–900 m off.
5. Visual: on the summit patch the raw overlay shows every fracture twice (red/cyan ~2 km apart). Corrected,
   they merge to grey.

## Implications
- **Step 4c's real-difference validation used the sphere model**, so up to ~1 km residual misalignment on
  high and low ground. That could have weakened the slope signal (r ≈ 0.02–0.14) and added fake
  "texture" differences along the fractures. **Re-run 4c with the fitted model before trusting those numbers.**
  The *predicted* slope-bias map (from the DEM only) is unaffected.
- The offset and the 50 km scale were fitted for Kunapipi only. Other targets need their own fit
  (or check whether the offset is global/per-cycle).
- Remaining misalignment ~270 m: compare C1/C3 at ≥ ~1 km scales, or refine locally (e.g. a dense
  per-window shift field) before pixel-level change detection.

## Next
1. Re-run Step 4c on the 4d-corrected images (`ortho_c1_c3.npz`).
2. Surface-type step: classify terrain units, compare C3−C1 per unit.
3. Kunapipi one-page write-up, then Toci Tholus / Anala Mons (fit offset + relief scale per target).

---
# Step 4c re-run on the 4d-aligned images ✅
`screener4c_slope_bias_model.py` now uses `observed_difference_fitted()`. It bins the 4d corrected images
(`ortho_c1_c3.npz`) into DEM pixels, and pushes the C3 noise mask through the same correction. The raw and sphere
variants are still printed for comparison. The *predicted* slope bias is unchanged (median 0.11 dB, 96.7% < 0.5 dB).

| (3 km blocks, strip levels removed) | none | sphere (old 4c) | fitted (4d) |
|---|---|---|---|
| real C3−C1 spread = noise floor | 0.97 dB | 0.75 dB | **0.61 dB** |
| r with slope prediction | 0.00 | 0.07 | **0.11** |
| response (1 = as predicted) | 0.02 | 0.23 | **0.32** |
- 600 m spread fell from 2.07 to **1.35 dB**, so misalignment had been a large part of the "noise". At 9 km it's 0.33 dB (was 0.43).
- The slope signal is real but weak: ~0.3 of the Muhleman+foreshortening prediction at all scales (r 0.06–0.14).
  A joint fit with surface brightness gives ~0.45–0.47 for the slope term.

## Surface-texture effect — re-measured, with a regression-to-the-mean trap avoided
- The radial fractures are still dark in C3 after alignment, mostly dark rather than paired dark/bright edges, so this
  isn't leftover misalignment.
- ⚠️ Regressing C3−C1 on **C1** brightness is biased by regression to the mean (C1's own speckle): slope −0.56,
  r −0.60. On C3 brightness it even flips (+0.34). **Use the symmetric average (C1+C3)/2**, or brightness from
  neighbouring pixels (independent speckle).
- Fair estimate: **−0.23 to −0.28 dB of C3−C1 per dB of relative brightness**, stable at 0.6, 3 and 5.4 km.
  The neighbour test: ground >1.5 dB brighter than its surroundings is **−0.58 dB** darker in C3; darker-than-
  surroundings ground is +0.1–0.2 dB.
- The 2026-10-04 claim "fractures ~1 dB darker in C3" overstated it. The real effect is ~0.6 dB for the brightest
  (rough) features. That's still comparable to or larger than the slope bias, so it's a real confound for change
  detection: bright/rough terrain looks like it "darkened"; smooth dark plains look like they "brightened" a little.

## Updated noise floor at Kunapipi (aligned, clean C3, flat ground)
≈ 0.6 dB at 3 km, ≈ 0.33 dB at 9 km. Correcting for brightness (texture) and slope lowers the 3 km spread to ≈ 0.54 dB.

## Next
- Surface-type step: use (C1+C3)/2 texture/brightness classes (not C1 alone!), fit the per-class C3−C1 response,
  and take the within-class residual as the change-detection noise floor.
- Kunapipi write-up; then Toci Tholus / Anala Mons.

---
# Step 4e — terrain-type correction, true noise floor, first candidate list ✅
Script: `screener4e_surface_types.py` (~25 s). Outputs: `output/screener4e_surface_types.png`,
`output/screener4e_candidate_chips.png`, `output/screener4e_candidates.csv`, `data/kunapipi/surface_types.npz`.

## Method
- Per 600 m DEM pixel: C1 and C3 mean power from the 4d-aligned images (clean C3 only, via the new
  `s4c.bin_aligned`). D = C3 − C1 with strip levels removed.
- Terrain class from the **8 neighbours, centre excluded** (so the pixel's own speckle can't leak in): mean
  relative brightness of (C1+C3)/2 → 5 quantile levels; std of the neighbours (≈ roughness at 1–2 km) → 3 levels. 15 classes.
- Fit D = offset[class] + b·pred_slope_bias on a 30 km checkerboard (train) and evaluate on the other squares (test).
- Candidates: the 3 km-averaged residual beyond ±3 robust σ. "Trustworthy ground" = |pred| < 0.5 dB and slope < 2°.

## ⚠️ Bug fixed in `s4c.local_offset_removed` (strip leveling)
It filled gaps with the global median before a 19 km median filter. For narrow C3 strips between gaps
(86.9–87.5°E), the fill dragged the local level toward 0 and left whole-strip offsets (~−1 dB) in place,
producing a cluster of fake "darker in C3" outliers. It's now a gap-aware, outlier-resistant local mean (3 passes,
2.5σ clipping). Step 4c re-run: 3 km std 0.58 dB (was 0.61), r 0.12, response 0.32. Unchanged in substance.

## Results
- **Class offsets** (the terrain effect, no change involved): darkest/smooth +0.22 dB … brightest/rough
  **−0.73 dB**. Rough and bright → darker in C3; smooth and dark → slightly brighter. Most classes are within ±0.2 dB.
- Slope response b = 0.43 (joint fit).
- **Noise floor (robust spread, held-out squares), after slope + terrain correction:**
  0.6 km 1.16 dB · 1.8 km 0.60 · **3 km 0.47** · 5.4 km 0.32 · **9 km 0.23 dB**.
  The terrain correction only lowers the floor 0–15%. The effect is concentrated in the rough/bright tail,
  so it matters for outliers more than for the bulk spread.
  (Plain std from 4c is higher, 0.58 dB at 3 km, because the tails are heavy.)
- **Outliers at 3 km beyond ±3σ:** 28 brighter vs 70 darker in C3, from 5,419 independent blocks (a Gaussian
  would give ~7 each). The tails are heavy and lopsided toward "darker in C3".
- 26 patches ≥ 9 km². The strongest ones sit on the summit plateau rim (steep, untrustworthy ground). **17
  are on trustworthy ground** (7 brighter, 10 darker).

## Eyeballing the top 6 trustworthy candidates (chips)
All six are **small topographic features that look the same shape in both cycles**: #2 and #3 are small
pits/cones 3–5 km across (bright rim in C1, dark interior in C3), #4 is a short scarp/ridge, and #1, #5, #6
are fractures or graben. **No new deposits, changed outlines, or flow fronts.** These are geometric
artefacts. Their slopes are too small-scale for the ~1.8 km-baseline stereo DEM, so the slope model can't
predict them, and their walls look very different at 16° vs 31°.

## Conclusions for Kunapipi
- After alignment, slope and terrain correction, **nothing on trustworthy ground looks like a real surface
  change between 1990–91 and 1992**. Every strong outlier inspected so far is unresolved small-scale
  topography. (This doesn't exclude changes below ~0.5 dB at 3 km, or ones hidden in gaps/noisy strips.)
- **The main remaining false-alarm source is sub-DEM-scale topography** (pits, cones, scarps, graben), which is
  what makes the tail lopsided. Brightness-difference thresholding alone will keep flagging these.
  Morphological checks (shape change, not just brightness) are essential, as the critique argued.

## Next
1. A "small-topography" filter: flag outliers whose C1 and C3 shapes match (high local correlation) or which
   show a bright/dark dipole along the look direction. Or use the stereo tie-point heights at finer scale.
2. Inspect the remaining 11 trustworthy candidates, especially the 7 "brighter in C3" ones (#9–14 cluster
   at 87.5–87.8°E near a strip edge, so check for a strip-edge artefact).
3. Write up Kunapipi (Steps 4a–4e) as a summary. Then generalise the pipeline to Toci Tholus / Anala Mons.

---
# Step 4f — small-topography filter, calibrated with planted fake flows ✅
Script: `screener4f_topo_filter.py` (~30 s). Outputs: `output/screener4f_topo_filter.png`,
`output/screener4f_survivors.png`, `output/screener4f_candidates.csv`.
Refactors: `s4c.bin_aligned(..., images=)` accepts a modified C3 (the noise mask is cached); `s4e.find_candidates()`
is now a function; `s4e.candidate_chips(..., png=, title=)`.

## Scores (per candidate)
1. **E-W dipole**: the opposite-sign lobe within ±7 km E-W of the peak ÷ the main lobe (1.8 km smoothing), with N-S as a control.
2. **Shape match**: correlation of high-passed C1 vs C3 (~250 m) in a ±4 km window, as a percentile of 400 random
   trustworthy spots (background median r = 0.16).
3. **Edge**: the strongest gradient in the (C1+C3)/2 image within 1.5 km of the peak (on ORIGINAL images, so a planted
   flow's own outline doesn't count), as a percentile of the random spots.
Topography if (dipole > T and E-W > N-S) OR shape > T OR edge > T.

## Calibration with fake flows (no tuning on the real candidates)
- 240 irregular synthetic flows, 10–40 km², at +4/+3/+2/−2/−3 dB, planted in C3 at random trustworthy spots (≥15 km
  from real outliers and ≥40 km apart). The full 4e residual and candidate search is re-run per batch.
- **Detection**: +4 dB 98%, +3 dB 94%, −3 dB 90%, +2 dB 46%, −2 dB 31% (median area ~23 km²).
  So the detector reliably finds **≥3 dB changes over ≳15 km²**, and ~2 dB ones only if ≳35 km².
- Thresholds = the 98th percentile on half the detected fakes: dipole 0.68, shape pct 91, edge pct 95.
  **Held-out fakes surviving the filter: 92%.**
- Caveat: planted fakes are *additive*. They don't bury pre-existing structure the way a real flow would, so their
  shape-match scores are, if anything, too high, which makes the test conservative.

## Results on the 17 trustworthy candidates
- **11 flagged as small topography** (incl. 5 of the 6 eyeballed in 4e: #1–#4, #7). Edge and shape do most of the
  work. The dipole score rarely fires: pits and graben mostly leave a one-sided dark band in C3.
- **6 survive**: by eye, #5 (lineament, borderline 91/94), #6 (at a C3 gap, so scores are NaN) and #8 (graben wall
  ~2 km from the bright line, just outside the edge radius) still look topographic. **#9, #14, #15 are faint, diffuse
  +2 dB brightenings of 11–18 km²**, at the detection limit, with nothing convincingly new in their shape. #14 sits in a
  speckly patch of C1.

## Conclusion for Kunapipi (Steps 4a–4f)
**No convincing surface change between 1990–91 and 1992** on the ~56% of the 150 km zone that is trustworthy.
The detector would have found a ≥3 dB change over ≳15 km² ~90–98% of the time. Every strong outlier is explained
by unresolved small topography; the weak leftovers sit at the noise limit.
Limits: changes < ~2 dB or < ~15 km², and anything in C3 gaps, noisy strips, or on steep ground, are not tested.

## Next
- Optional tightening: widen the edge radius to ~2.5 km, and treat NaN-score candidates at strip edges as
  "can't judge" rather than "survives".
- Kunapipi write-up (4a–4f): method, detection limits, null result. A worked, reproducible example.
- Generalise the pipeline (target constants, DEM swath, per-target alignment fit) and run Toci Tholus / Anala Mons.

---
# 4f tightened + Kunapipi write-ups ✅
- Edge radius 1.5 → 2.5 km; candidates with undefined scores (window hits a C3 gap) are now "can't judge".
  Thresholds: dipole 0.68, shape pct 91, edge pct 93. Held-out fakes surviving: 91%.
  Result: 11 topography, 1 can't judge (#6), 5 survive (#5, #8 topographic by eye; #9, #14, #15 faint +2 dB diffuse).
  **The conclusion is unchanged.**
- Trustworthy ground (4e/4f definition: aligned, clean C3, stereo topo, |pred| < 0.5 dB, slope < 2°) = 47,100 km² = 67% of
  the zone.
- Dates: C3 orbit 4510 = 1992-03-30 (F-BIDR label). The C1 orbits 909–926 aren't in the PDS4 F-BIDR listing; ~late Nov 1990
  is estimated from the orbit count (3.26 h period).
- Write-ups: `writeups/kunapipi_simple.md` (high-school level) and `writeups/kunapipi_technical.md` (full report).
- Write-ups now explain why C2 wasn't used: C2 data exist here (C1-MIDR 30S081_201, 225 m, right-look; no full-res C2 F-MIDR); excluded because of the opposite look direction (slope effects reverse and add), opposing parallax (~3.8 m/m), and pipeline scope. C2 is a future third-epoch check.

---
# Step 4g — Cycle 2 (Aug 1991) as a third date ✅ (`screener4g_cycle2_check.py`)
Outputs: `output/screener4g_cycle2.png`, `output/screener4g_cycle2_chips.png`, `output/screener4g_cycle2.csv`;
cache `data/kunapipi/c2/` (linemeta, image lines, raw grid, alignment).

## Data
- C2 F-BIDR orbits **2735–2771** (2750 missing), **2–8 Aug 1991**, right-looking, each strip 0.44° wide at 34°S, stepping
  0.2°, so continuous coverage of the zone. (The rough lon from label start/stop was ~4° off. Always use linemeta.)
- C2 geometry at 34°S (GEOM.TAB, MG_0091 / C130S081): **incidence 25.2°**, range resolution 210 m, predicted SNR 13.9 dB.
- Only the needed lines were range-requested (~115 MB total). Binned to the 4d grid. Every 6th column was empty
  (75 m pixels vs 62 m columns), so single-cell gaps were filled.

## Alignment (hard: opposite look direction)
- Fine-scale and edge matching both FAIL C1 vs C2: slope shading is inverted (median z ~3). What worked: band-pass
  (~0.5–4 km) brightness in 38 km windows, confidence = peak r > 0.4 (the peaks are broad, so z is low).
- Whole-box NCC: **C2 is 2.1 km NORTH of C1** (0.2 km E). That's beyond a normal ±1.8 km window search, which is why every
  window hit the search edge at first.
- After the bulk shift, the relief fit is poor: free slope +1.0 m/m vs theory +2.13 (30 km reference), residual ~830 m.
  **Held-out: median +69 m, middle half −580 to +968 m, only 35% within 600 m** (C1 vs C3 control: 91%). The shift
  histogram is **bimodal (~−500 and ~+1,100 m)**, probably per-orbit navigation offsets. Next refinement: a per-orbit fit.
  Locally the chips look well aligned (fractures and pits line up).

## Three-date test
Contrast of each candidate disk vs a 2–8 km ring in C1, C2, C3. **Noise = spread of the between-cycle differences at 80
random same-size disks in the ring** (shared terrain cancels; speckle, misalignment and look-direction effects stay in). An
earlier version used per-cycle errors, which overstated the noise.
- Survivors **#9, #14, #15 → C2 like C1** (C2−C1 ≈ 0 ± 0.5–0.9 dB; differs from C3 by 1.5–3.0 dB).
- **#5, #6, #8 → C2 visibly confirms topography in the chips** (illuminated from the east, the shading flips: #5 a small
  pit rim/shadow, #8 graben walls). By numbers: #5 and #6 inconclusive, #8 matches neither.
- Controls (11 known topography): like C1 3, like C3 1, neither 2, inconclusive 5. So "like C1" is common for artefacts
  too: C3 is the odd angle out (16° vs 25°/31°), so any angle-driven artefact shows up in C3 only.
- C3 data quality is clean at #9 and #14; #15 is next to a noisy block (6% of nearby blocks flagged).
- **The smooth-surface effect is real zone-wide** (classified by C2 brightness, so no regression to the mean): C2-dark ground
  brightens in C3 even after the 4e correction: −0.22 dB per dB, darkest bin +0.42 dB median (95th pct +1.30), brightest
  −0.25 dB. Smooth (radar-dark) surfaces give stronger near-vertical echoes at 16°. The survivors (+2.1–2.25 dB) exceed
  their class's 95th percentile, but they're the 3 most extreme of ~4,800 blocks. #15 (dark in C1 and C2) fits best;
  #14 (not dark in C2) fits least.

## Conclusion
C2 doesn't turn any survivor into a change candidate. #5, #6 and #8 are confirmed as topography. #9, #14 and #15 were
unchanged as of Aug 1991, and are C3-only diffuse brightenings with no new outline. They're consistent with C3's steep
angle on unusually smooth ground (best for #15), though a change between Aug 1991 and Mar 1992 that left no visible
outline can't be strictly excluded. **Overall Kunapipi conclusion unchanged.** These three are a "watch list" for future
radar (VERITAS/EnVision).

---
# Sharing package ✅
- `share/kunapipi_research_2026-10.zip` (47 files, ~11 MB): README (result, reading guide, figure index, re-run
  instructions, credits/licences), write-ups (.md + .pdf), 13 figures, 5 CSV tables, the 11 screener scripts +
  requirements.txt (Python 3.11.16, numpy 2.4.6, scipy 1.17.1, rasterio 1.4.4, matplotlib 3.11.2), and the selected notes.
  Large data (~2.4 GB DEM/radar caches) is excluded; the scripts re-download it. The Hahn & Byrne catalogue needs a manual
  download (bot check). The old July "stage" scripts are excluded (invalid). Paths in the packaged write-ups are relative.
- PDFs: `writeups/kunapipi_simple.pdf` (4 pp) and `writeups/kunapipi_technical.pdf` (7 pp), built with reportlab + DejaVu
  Sans (covers σ ≳ ⁰ ₁₀ etc.); visually checked. Converter saved as `tools/md2pdf.py` (usage: python3 tools/md2pdf.py in.md out.pdf "footer title").

---
# END OF DAY SUMMARY — 2026-10-10

## What got done today
1. **4d alignment check.** Found that the sphere-parallax model was wrong. Parallax follows LOCAL relief (50 km
   reference) plus a constant C3 offset (2.12 km W / 0.46 km N). Held-out: 99% within 600 m. Found and fixed the
   75·cos(lat) column-width bug (earlier shifts were 21% too large).
2. **4c re-run on aligned images.** 3 km noise floor 0.75 → 0.58 dB; slope response ~0.3 of predicted. Avoided a
   regression-to-the-mean trap: the texture effect is ~0.6 dB, not ~1 dB.
3. **4e terrain-type correction.** Neighbour-based classes (centre excluded); offsets from +0.22 to −0.73 dB. Robust
   noise floor 0.47 dB at 3 km, 0.23 dB at 9 km. Fixed the strip-leveling gap-fill bug. 17 outliers on trustworthy ground.
4. **4f small-topography filter.** Dipole, shape-match and edge scores, calibrated on 240 planted fake flows. Detection:
   90–98% for ±3–4 dB / 10–40 km², 31–46% for ±2 dB. 11 of 17 flagged as topography, 1 can't judge, 5 survive.
5. **Kunapipi write-ups**, high-school and technical, then updated for C2.
6. **4g Cycle 2 third date.** Orbits 2735–2771, 2–8 Aug 1991, right-looking, 25.2°. C2 sits 2.1 km N; opposite-look
   alignment only ±0.8 km. #5/#6/#8 confirmed as topography; #9/#14/#15 match C1 (C3-only brightenings, consistent with
   steep-incidence returns from smooth surfaces, which are under-corrected zone-wide). They go on a watch list.
7. **Sharing package** (zip + PDFs).

**Bottom line: no convincing surface change at Kunapipi between Nov 1990 and Mar 1992, with measured detection limits.
The dominant false-alarm source is sub-DEM-scale topography; the second is smooth-surface steep-incidence brightening.**

## Next steps, in order, and why

1. **Make the pipeline reusable (one target config).**
   *Why first:* everything is hard-wired to Kunapipi: coordinates, DEM swath (swath3), GEOM.TAB orbits and incidence
   angles, and the C2 orbit range. Every later step needs this. It also lets us test whether the fitted constants (C3
   offset 2.12 km W, 50 km relief scale, C2 offset 2.1 km N, noise-ratio threshold 1.22) are global or site-specific. That
   matters for anyone reusing the method.

2. **Run Sif Mons, and Toci Tholus alongside it.**
   *Why next:* Sif Mons is the site of the disputed Sulcanese et al. (2024) claim. A calibrated null result or detection
   there, with measured detection limits, is the most valuable thing this project can produce, and neither the claim nor
   the critique had one. Toci Tholus (#2 in our ranking) is in the same DEM swath (maxwella), so it costs little extra.
   *Prep:* get the coordinates and sizes of the claimed changes from Sulcanese et al. (2024), and read Stofan et al. (2001)
   on Sif/Gula/Kunapipi. maxwella has junk DEM pixels, which the 7–23.5 km mask handles. Sif is at 21.8°N, so the incidence
   angles differ a lot from Kunapipi (C1 near its ~45° maximum, C3 near 25°).

3. **Per-orbit Cycle 2 alignment.**
   *Why:* the C2 residuals are bimodal (~−500 / +1,100 m), which points to per-orbit navigation offsets. At ±0.8 km the
   three-date test is weak, yet it's our best independent check. Fix it before relying on C2 at Sif, where a third date
   would matter most.

4. **Add a smooth-surface (quasi-specular) term to the terrain model.**
   *Why:* zone-wide, C2-dark ground still brightens in C3 after correction (+0.42 dB for the darkest class, −0.22 dB/dB).
   This under-correction feeds the bright outlier tail, and probably explains the three watch-list patches. Modelling it
   (e.g. a Hagfors-type term, or classes using the patch's own C2 brightness, which is free of C1/C3 speckle) should cut
   false alarms everywhere.

5. **Smaller items, when convenient.**
   - Find the cause of the noisy C3 segments (per-orbit F-BIDR metadata). They cost 13% of C3 ground.
   - Finer topography for the filter (Herrick tie-point heights or radarclinometry). Unresolved topography is still the
     #1 false-alarm source.
   - Housekeeping: put the project under git (many scripts, several bug fixes), and
     consolidate the long screener-progress memory.
