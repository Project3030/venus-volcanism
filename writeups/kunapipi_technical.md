# A slope-, alignment- and terrain-corrected Magellan C1–C3 change search at Kunapipi Mons, Venus

*Citizen-science technical report, October 2026; November 2026 update added below the Summary. Scripts and logs are
in `/Users/kt/venus-volcanism/` (screener steps 1–3, 4a–4g; session notes 2026-09-26, 2026-10-04, 2026-10-10, 2026-11-05).*

## Summary

We searched for surface change between Magellan Cycle 1 (C1, ~late Nov 1990) and Cycle 3 (C3, 30 Mar 1992)
over a 150 km-radius zone (70,677 km²) centred on Kunapipi Mons (34.2°S, 86.4°E). Kunapipi was the top-ranked
large volcano in our global screen for "trustworthy" C1/C3 ground. The pipeline does five things:
- masks degraded C3 data
- predicts slope-induced backscatter bias from the Herrick stereo DEM, using the per-orbit incidence angles
  (C1 30.7°, C3 16.4°)
- co-registers the mosaics with an empirically constrained stereo-parallax model
- removes per-strip calibration levels and terrain-type angular-response offsets
- screens outliers with a small-topography filter whose thresholds come only from 240 planted synthetic flows

*(October run; see the November update below for the re-run numbers.)* On 47,100 km² of trustworthy ground (67% of the zone), the corrected 3 km noise floor is 0.47 dB (robust σ). The
detector recovers ±3–4 dB changes of 10–40 km² 90–98% of the time, and ±2 dB changes 31–46% of the time. Of 17 outlier
patches on trustworthy ground, 11 are classified as unresolved small topography and 1 can't be judged. Of the
remaining 5, two are topographic by inspection and three are faint (+2 dB), diffuse and at the detection limit, with
no morphological change. A third epoch, Cycle 2 (2–8 Aug 1991, right-looking, 25.2°), confirms the two topographic
survivors (their shading inverts with illumination) and shows the three faint ones unchanged as of Aug 1991. They're
C3-only brightenings consistent with steep-incidence returns from unusually smooth surfaces.
**We find no convincing evidence of surface change at Kunapipi between 1990 and 1992.**
The dominant false-alarm source in C1–C3 comparisons is sub-DEM-resolution topography, which supports the case for
requiring morphological, not purely radiometric, evidence.

## Update, November 2026: re-run with per-strip C3 offsets

> **The conclusion is unchanged: no convincing evidence of surface change at Kunapipi.** Sections 3–4 below describe the October run and keep its candidate numbering. This section gives the corrected numbers.

**What changed.** At Sif Mons we found that the C3−C1 offset beyond local-relief parallax isn't constant. It steps between N-S orbit strips (C3 orbit groups). The October Step 4d searched only ±900 m N-S and silently dropped windows beyond that as edge hits. At Kunapipi the strip offsets are +0.30 to +1.23 km N-S (E-W −2.46 to −1.82 km), so the "99% within 600 m" in §3.5 was measured only where the constant offset already fitted. In the most-offset strips, C1 and C3 were compared up to ~700 m out of line. Step 4d now searches ±3 km N-S and uses a local offset at each point (median of the 7 nearest training windows, E-W distance weighted ×4). Held-out: constant offset 54% ≤ 300 m / 87% ≤ 600 m; per-strip **99% / 100%**, 35 m E-W spread. (This is a checkerboard holdout, which is mildly optimistic; at Sif, a stricter latitude-band holdout gave 87% / 100%.)

| | October | November re-run |
|---|---|---|
| Real C3−C1 spread at 3 km after alignment (4c) | 0.58 dB | 0.56 dB |
| Noise floor after all corrections, 0.6 / 1.8 / 3 / 5.4 / 9 km (4e) | 1.16 / 0.60 / 0.47 / 0.32 / 0.23 dB | 1.10 / 0.59 / **0.45** / 0.33 / 0.24 dB |
| Blocks beyond ±3σ (bright / dark) | 28 / 70 | 35 / 64 |
| Outlier patches ≥ 9 km² (on trustworthy ground) | 26 (17) | 26 (18), mostly the same places |
| Planted flows found, +4 / +3 / +2 / −2 / −3 dB | 98 / 94 / 46 / 31 / 90% | 96 / 88 / 54 / 35 / 83% |
| Filter thresholds re-derived from fakes; held-out fake survival | 91% | 89% |
| Small topography / can't judge / survive (4f) | 11 / 1 / 5 | **15 / 2 / 1** |
| Survivor(s) vs Cycle 2 (4g) | 3 faint ones "C2 like C1" | the 1 survivor (−33.47°, 87.77°E, +2.1 dB; October #14) "C2 like C1"; the 2 can't-judge are inconclusive |

The surviving patch is October's #14. October's #9 and #15 are now flagged by the re-derived filter thresholds. The Cycle 2 alignment was the weakest step (35% within 600 m). **Update 2026-11-09:** after levelling the C2 strips' cross-track brightness ramp and switching to place-by-place offsets, it is 96% within 600 m; the survivor still reads "C2 like C1" (C2−C1 +0.49 ± 0.63, C2−C3 −1.23 ± 0.54 dB). See `notes/session_2026-11-09_cycle2_fix.md`. Outputs in `output/kunapipi/` are from the November re-run. The same pipeline has since run on Sif Mons, where it independently recovered the new flow reported by Sulcanese et al. (2024), on Toci Tholus (no change), and on Niobe Planitia (the second published change, re-found blind); see `writeups/four_targets_summary.pdf`.

## 1. Context

C1 vs C3 comparisons share a look direction (left) but differ in incidence angle **by design**: C3 was flown to
build stereo pairs. Sulcanese et al. (2024, *Nature Astronomy*) reported C1–C3 backscatter changes at Sif Mons
and Niobe Planitia. A 2026 *Nature Astronomy* critique ("Challenges to detecting present-day volcanism on Venus")
attributed such changes to incidence-angle effects on slopes. Gao et al. (2026, *JGR Planets*) list slope masking as
a required step but used only the 4.6 km GTDR. Herrick & Hensley (2023, *Science*) documented a vent change at Maat
Mons using C1 vs C2. Maat has no C3 coverage. Our aim was not to claim a detection but to quantify, at one
well-covered volcano, what a carefully corrected C1–C3 comparison can and can't detect.

## 2. Data

| Product | Use |
|---|---|
| USGS Magellan Left-Look and Stereo-Look global mosaics, 75 m (equirectangular, R = 6051 km), streamed from S3 | C1 and C3 imagery |
| Herrick stereo-derived DEM, swath3 (`dem-combined.tif`, 600 m, sinusoidal; Herrick, Stahlke & Sharpton 2012) | Slopes, parallax heights |
| F-MIDR `GEOM.TAB` (PDS3 volumes MG_0011, MG_0101, MG_0122; tiles F35S083/F35S090) | Per-orbit incidence angle, resolution, looks, predicted SNR |
| Hahn & Byrne (2023) volcano catalogue v2; USGS Gazetteer | Target definition and naming |
| Magellan SAR User Guide (Wall et al. 1995, NASA RP-1356) | DN→σ⁰ (0.2 dB/DN, Muhleman-normalised) |

Geometry at 34.1°S: C1 orbits 909–926, incidence 30.7°, range resolution 174 m, predicted SNR 10.8 dB. C3 orbits
4508–4518, incidence 16.4°, range resolution 330 m, predicted SNR 19.5 dB. Both look left from a southbound track
5.4° east of south, so the look azimuth is 84.6° (the radar is to the west). Only ~2% of 75 m pixels are identical between
the two mosaics here, so the Left-Look mosaic is genuinely C1 at this site.

**Cycle 2: used as a third epoch, not in the main search.** C2 F-BIDR orbits 2735–2771 (orbit 2750 missing;
2–8 Aug 1991) are right-looking, with incidence 25.2° (GEOM.TAB, MG_0091/C130S081), range resolution 210 m and predicted SNR
13.9 dB. Strips are 0.44° wide and step 0.2°, so coverage of the zone is continuous. C2 was kept out of the main
search because:
1. its **opposite look direction** reverses the sign of slope effects, so they add instead of partly cancelling. This
   is the failure mode the 2026 critique highlights, and it swaps the bright and dark walls of small relief.
2. relief displaces each image toward its own radar, giving **opposing parallax**.
3. the Herrick DEM exists only in the C1–C3 stereo footprint.

It is used in §4.1 to re-examine the final candidates.

## 3. Methods

**3.1 Target selection (Steps 1–3).** The global C3 footprint was taken from the Stereo-Look mosaic. Slope
statistics on a 0.1° grid were computed from all 17 Herrick swaths, with an exact sinusoidal shear correction.
Catalogue volcanoes were ranked within size classes by the share of their zone that is C3-imaged, has stereo topography
and has slope < 1°. Kunapipi ranked 1st of 7 eligible large volcanoes (63%); Sif Mons ranked 6th (41%). The
catalogue centre (05-88) lies ~52 km ESE of the topographic summit (33.88°S, 85.91°E, +2.04 km).

**3.2 Full-resolution slope (4a).** At 600 m, 80.5% of judgeable zone ground is < 1° and 98.2% < 3°. Only the
summit-plateau rim and an eastern ridge belt are steep.

**3.3 C3 data-quality mask (4b).** Speckle σ per 2.4 km block came from vertical-neighbour differences. Because
terrain texture inflates σ in both cycles, the mask uses the ratio σ_C3/σ_C1. Blocks with a ratio > median + 3 robust σ
(1.22) are flagged. 13% of imaged C3 ground is noisy, in sharp-edged along-track segments (per-pixel σ ≈ 2.3 dB vs
1.1 dB clean). The predicted SNR doesn't explain them; their cause is unknown.

**3.4 Slope-bias model (4c).** Bias = 10 log₁₀[M(θ_loc)/M(θ)·sinθ/cosψ], where M is the Muhleman law and the second
term is foreshortening. Predicted C3 − C1 change = bias₃ − bias₁. A slope of 1° facing the radar gives +0.37 dB, 3° gives
+1.19 dB; facing away, −0.34 and −0.94 dB. **The sign depends on aspect.** Over clean judgeable ground the median
|bias| is 0.11 dB and 96.7% is < 0.5 dB. Against the aligned data the observed response is 0.3–0.45 of predicted
(r = 0.06–0.15 at 0.6–9 km), so the model is a conservative upper bound.

**3.5 Co-registration (4d).** The mosaics are offset by stereo parallax. 2-D cross-correlation (300 m, 19 km windows,
~1,100 confident matches) shows C3 a median 2.17 km west of C1. A sphere-parallax model (h·cotθ relative to 6051 km)
gets the mean right but leaves a +1.25 m/m height trend. The best model (fitted on a training checkerboard, judged on
held-out windows) has two parts:
- parallax on **local relief**, i.e. height minus a 50 km Gaussian-smoothed surface. The fitted slope is −1.58 m/m vs
  −1.72 in theory. This is consistent with a processor reference surface that follows regional topography
  (hypothesis).
- a constant C3 offset of 2.12 km W / 0.46 km N, of unknown origin.

On held-out windows the median residual is −1 m, the middle half falls within ±190 m, 99% is within 600 m and there's no
height trend.

**3.6 Strip levels and terrain types (4e).** Per-strip calibration levels are removed with a gap-aware,
outlier-resistant 19 km local mean. Terrain classes come from the **eight neighbours of each 600 m pixel (centre
excluded)**: 5 relative-brightness levels of (C1+C3)/2 × 3 roughness levels. Excluding the centre avoids regression
to the mean: sorting on C1 alone inflates the apparent terrain effect about 2.5×. We fit
D = offset[class] + b·pred on a 30 km training checkerboard. Class offsets range from +0.22 dB (dark, smooth) to −0.73 dB
(bright, rough), and b = 0.43.

**3.7 Outliers and small-topography filter (4f).** Candidates are patches ≥ 9 km² where the 3 km-averaged residual
exceeds 3σ. "Trustworthy" means |pred| < 0.5 dB and slope < 2°. Each candidate gets three scores:
- E-W dipole: the opposite lobe ÷ the main lobe within ±7 km, with N-S as a control
- C1/C3 fine-structure correlation (±4 km), as a percentile of random trustworthy spots
- strongest edge in (C1+C3)/2 within 2.5 km, as a percentile

Thresholds are the 98th percentiles of these scores on half of the detected planted flows (240 irregular flows,
10–40 km², +4/+3/+2/−2/−3 dB, with the full pipeline re-run). They're validated on the other half.

## 4. Results (October run; see the November update after the Summary)

**Noise floor** (robust σ of block means on held-out squares, after all corrections):

| Block | 0.6 km | 1.8 km | 3 km | 5.4 km | 9 km |
|---|---|---|---|---|---|
| σ (dB) | 1.16 | 0.60 | 0.47 | 0.32 | 0.23 |

The terrain correction lowers the bulk σ by only 0–15%. Its effect is concentrated in the bright/rough tail.

**Outlier statistics.** Of 5,419 independent 3 km blocks, 28 are > +3σ and 70 are < −3σ (a Gaussian would give ~7
each). The tail is heavy and skewed toward "darker in C3". There are 26 patches ≥ 9 km², 17 of them on trustworthy ground.

**Detection performance** (planted flows, 10–40 km², median ~23 km²): +4 dB 98%, +3 dB 94%, −3 dB 90%, +2 dB 46%,
−2 dB 31%. At ±2 dB, detection is ~70% only for flows ≳ 35 km². 91% of held-out detected flows survive the filter.

**Candidate classification (17 on trustworthy ground):**

| Verdict | n | Notes |
|---|---|---|
| Small topography (filter) | 11 | Pits/cones 3–5 km, scarps, graben and fracture walls. Same outlines in both cycles. Edge and shape scores do most of the work; the dipole rarely fires, because pits and graben mostly leave a one-sided dark band in C3. |
| Can't judge | 1 | #6, scoring window truncated by a C3 gap |
| Survive filter, topographic by inspection | 2 | #5 (lineament field, near the shape threshold), #8 (graben wall) |
| Survive, unexplained | 3 | #9, #14, #15: +2.1–2.3 dB, 11–18 km², diffuse, no new outline. At the detection limit; #14 sits in a speckle-dominated C1 patch. |

### 4.1 Third epoch: Cycle 2 (Step 4g)

**Alignment.** C2 strips were fetched by HTTP range request and binned to the analysis grid.
- Fine-scale and edge-based matching against C1 fail, because slope shading is inverted between opposite looks (median
  z ≈ 3). Band-pass (~0.5–4 km) brightness correlation in 38 km windows works (peak r ≈ 0.67, similar to the C1–C3 control).
- A whole-box NCC gives a bulk offset of **2.1 km north**. After removing it, the local-relief parallax fit is weak: free
  slope +1.0 m/m vs +2.13 in theory, residual ~830 m.
- Held-out windows: median +69 m, middle half −580 to +968 m, 35% within 600 m (C1–C3 control: 91%). The residuals are
  bimodal (~−500 / +1,100 m), suggesting per-orbit offsets.
- Chips around the candidates are visibly co-registered, but C2 alignment is accurate only to ~±0.8 km.

**Three-date test.** For each candidate we measure disk-vs-ring contrast (ring 2–8 km beyond the disk) in all three cycles.
Noise is the spread of between-cycle differences at 80 random same-size disks in the ring. Shared terrain cancels, while
speckle, misalignment and look-direction effects remain. A real C1→C3 change requires C2 ≈ C1 or C2 ≈ C3 (2σ).

| Candidate | C3 − C1 (dB) | C2 − C1 (dB) | C2 − C3 (dB) | Reading |
|---|---|---|---|---|
| #9 | +2.10 | −0.28 ± 0.53 | −2.38 ± 0.93 | C2 like C1 |
| #14 | +1.74 | +0.25 ± 0.81 | −1.49 ± 0.64 | C2 like C1 |
| #15 | +2.81 | −0.21 ± 0.92 | −3.02 ± 1.11 | C2 like C1 |
| #5, #6, #8 | | | | inconclusive / neither. In the chips, C2 shading inverts (pit rim/shadow, graben walls): **topography confirmed** |
| 11 topographic controls | | | | like C1 3, like C3 1, neither 2, inconclusive 5 |

"C2 like C1" is common among the known artefacts too. C3 is the odd angle out (16° vs 25°/31°), so angle-driven artefacts
appear in C3 only. The test therefore can't confirm a change; it can only date one if it were real (after Aug 1991).

**Smooth-surface check.** Classifying 3 km blocks by C2 relative brightness, which is independent of C1 and C3 speckle so
there's no regression to the mean, shows that radar-dark ground brightens in C3 even after the terrain correction:
−0.22 dB/dB (r = −0.38), with a median of +0.42 dB for the darkest class and −0.25 dB for the brightest. This is the expected
steep-incidence enhancement of smooth surfaces, which the neighbour-based classes under-correct. #15 (dark in C1 and C2,
−2.1 dB) fits this best; #9 is mildly dark; #14 isn't dark in C2. All three exceed their class's 95th percentile (+0.7 to
+1.3 dB), as expected for the most extreme ~0.06% of ~4,800 blocks in a heavy-tailed distribution. C3 data quality is
clean at #9 and #14; #15 adjoins a flagged block.

**Reading.** No survivor becomes a change candidate. #9, #14 and #15 were unchanged as of Aug 1991. They're diffuse, C3-only
and without new outlines, most plausibly steep-incidence effects on unusually smooth ground. A change between Aug 1991 and
Mar 1992 with no morphological signature can't be strictly excluded, so they're kept as a watch list.

## 5. Interpretation and limitations

- On trustworthy ground, any change ≥ 3 dB over ≳ 15 km² would very likely have been detected, and none is present.
  The three unexplained survivors were unchanged in Cycle 2 (Aug 1991), sit in the heavy positive tail, and match the
  steep-incidence brightening of smooth ground seen zone-wide. Without morphological change they aren't credible
  eruption signals.
- Unresolved topography dominates the false-alarm population. The Herrick DEM resolves slopes only over ~1.8 km, but pits,
  graben and scarps at the 1–5 km scale produce several-dB C1–C3 differences at these incidence angles. Brightness
  thresholding alone will keep producing apparent "changes" at such features. This is consistent with the 2026 critique.
- **Not tested:**
  - steep ground (the summit plateau rim)
  - C3 gaps (~14% of the zone) and noisy segments
  - changes < ~2 dB or < ~15 km²
  - changes larger than the 19 km strip-level window
  - anything outside the 16-month C1–C3 interval
- **Model caveats:**
  - The planted flows are additive. They don't bury pre-existing texture, so their shape scores are, if anything,
    too high, which makes the filter test conservative.
  - The parallax reference-surface interpretation and the constant C3 offset are empirical and fitted for this site.
  - The Muhleman-based bias model over-predicts the observed slope response by ~2–3×.
- **Errors found and fixed during the work** (all reflected above):
  - The mosaic column width is 75·cos(lat) m, not 75 m. This had inflated earlier shift estimates by 21%.
  - Gap filling in strip leveling had left narrow-strip offsets in place.
  - C1-sorted terrain analysis had been inflated by regression to the mean.
  - An earlier note that the slope bias always brightens C3 was wrong: the sign depends on aspect.

## 6. Reproducibility

Run in order from `/Users/kt/venus-volcanism/` with Python 3.11, rasterio, scipy and matplotlib:

```
screener1_c3_coverage.py → screener2a_download_dem.py → screener2b_slope_map.py → screener3_score_targets.py
```

Step 4 runs per target. The settings (centre, zone, DEM swath, GEOM.TAB incidence tables, Cycle 2 orbits) are in
`targets/kunapipi.toml`, and every Step 4 script takes `--target kunapipi`:

```
screener4a_fullres.py → screener4b_c3_noise_mask.py → screener4c_slope_bias_model.py
screener4d_alignment_check.py → screener4c_slope_bias_model.py (re-run on aligned images)
screener4e_surface_types.py → screener4f_topo_filter.py → screener4g_cycle2_check.py
```

Key figures are in `output/kunapipi/`: `screener4a_fullres.png`, `screener4b_noise_mask.png`, `screener4c_slope_bias.png`,
`screener4d_alignment.png`, `screener4e_surface_types.png`, `screener4f_topo_filter.png`, `screener4f_survivors.png`,
`screener4g_cycle2.png`, `screener4g_cycle2_chips.png`.
Candidate tables: `screener4e_candidates.csv`, `screener4f_candidates.csv`, `screener4g_cycle2.csv`. Random seeds
20261010 (4f) and 20261011 (4g). (Until 2026-10-17 the scripts were Kunapipi-only and wrote to `output/`; the
per-target version reproduces those results exactly, except the Cycle 2 table, which differs by ≤ 0.0002 dB.)

## 7. Next steps

1. Generalise the pipeline (target constants, DEM swath selection, per-target alignment fit) and apply it to Toci
   Tholus and Anala Mons. *Done for Toci Tholus and Sif Mons (Nov 2026). The C3 offset is site- and strip-specific, and
   the reference scale ranges 50–150 km. Anala Mons is still to do.*
2. Improve the topography filter with finer topography (e.g. Herrick tie-point heights) or radarclinometry.
3. Look for the cause of the noisy C3 segments in the per-orbit F-BIDR metadata.
4. Refine the C2 alignment per orbit (the residuals are bimodal), extend the slope model to right-looking geometry, and
   add a steep-incidence smooth-surface term (e.g. a Hagfors-type quasi-specular component) to the terrain model.
5. Re-image the watch-list patches (#9, #14, #15; October numbering) with VERITAS/EnVision.

## References

- Gao et al. (2026), *JGR Planets*, e2026JE009994.
- Hahn, R. M. & Byrne, P. K. (2023), *JGR Planets* 128, e2023JE007753; catalogue doi:10.7936/8xy0-x885.
- Herrick, R. R. & Hensley, S. (2023), *Science*, doi:10.1126/science.abm7735.
- Herrick, R. R., Stahlke, D. L. & Sharpton, V. L. (2012), *Eos*, stereo-derived topography for Venus (data: sites.google.com/alaska.edu/robertherrick).
- Sulcanese, D. et al. (2024), *Nature Astronomy*, doi:10.1038/s41550-024-02272-1.
- "Challenges to detecting present-day volcanism on Venus" (2026), *Nature Astronomy*, doi:10.1038/s41550-026-02832-7;
  reply doi:10.1038/s41550-026-02833-6.
- Stofan, E. R. et al. (2001), *Icarus*, Development of large volcanoes on Venus: Sif, Gula and Kunapipi Montes.
- Wall, S. D. et al. (1995), *User Guide to the Magellan Synthetic Aperture Radar Images*, NASA RP-1356.
