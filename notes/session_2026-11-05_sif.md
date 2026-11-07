# Session 2026-11-05/07 — Sif Mons (Steps 4a–4f, paper comparison)

## Target file: `targets/sif.toml`
- Centre = Hahn & Byrne 05-94 (21.78°N, 351.85°E). It sits ON the summit caldera in the radar (better than
  Kunapipi, where the catalogue point was 52 km off). The USGS name centre (22.0°N, 352.4°E) is the one that's off.
- DEM swath: `maxwella` (18.3–77°N, ~344–358°E at 22°N). Box 19.7–23.9°N, 349.6–354.1°E fits.
- GEOM.TAB (PDS3 full-res MIDR, `.../mgn-v-rdrs-5-midr-full-res-v1/<vol>/<tile>/geom.tab`):
  - C1: MG_0004 F20N351 + F25N351, orbits 461–492 (~late Sep 1990, from orbit count). **Incidence 44.5° at 22°N.**
  - C3: MG_0125 F20N351 + MG_0107 F25N351, orbits 4050–4079, start 1992-01-30 (F-BIDR 4068 label), left-look.
    **Incidence 31.1° at 22°N.** Stereo difference 13.4° (Kunapipi: 14.3°).
  - Tile index of all 127 MIDR volumes is quick to rebuild: list each `mg_0NNN/` and grep `f..[ns]...`.
    Volumes ~0086–0127 are C3 (not C2); MG_0086/0087 hold orbits 4031–4108.

## No Cycle 2 at Sif
F-BIDR labels + linemeta, orbits 2180–2300: C2 left-looking orbits end at **2218 (~341°E, 23 May 1991)**. From
2219 on, C2 is right-looking and covers only **44–89°S** (alternating −72..−44 and −89..−68 orbits) over Sif's
longitude, i.e. the south-pole campaign. So Sif has C1 + C3 only, and 4g can't run. `target.py` now treats
`[cycle2]` as optional (`c2_orbits`/`inc_c2` = None) and 4g exits with a message.
Scan script (scratch, not in repo): lat/lon span per orbit from `_eq_linemeta.csv` col 4 (lines) / col 5 (pixels).

## Sulcanese et al. (2024)
Nature Astronomy, doi:10.1038/s41550-024-02272-1. Compared **C1 vs C3, both left-looking**, the same pair we
use. Sif flow: western flank, ~30 km². Exact coordinates not in any public summary (paywalled); EPSC2024-891
abstract has none either. **Still needed:** the coordinates from the paper's figures (KT to get the PDF).

## Bug fixed: mosaic longitudes
The USGS mosaics run −180..+180°E; targets use 0–360°E. Sif (351.8°E) read an empty strip (0% C3). Added
`MOSAIC_LON_SHIFT`, `mosaic_cols()`, `mosaic_lons()` in 4a (used by 4a and 4b) and a guard for boxes that cross
0° or 180°E. Kunapipi (86°E) is unaffected (shift 0).

## Step 4a result (`output/sif/screener4a_fullres.png`, `screener4a_patches.csv`)
| | Step 3 | Step 4a |
|---|---|---|
| imaged by C3 | 90.1% | 90.0% |
| stereo topo | 80.4% | 80.3% |
| C3 + topo + slope < 1° | 41.1% | 40.4% |
| median slope | 1.06° | 0.98° |

- Passes, but less flat than Kunapipi (40% vs 61%). Inside ~65 km of the summit the median slope is 1.5–3.2°;
  beyond ~100 km it's ~0.7° and 60–70% is under 1°. The 4 big flat patches (3.8–5.7k km²) are 110–130 km out.
- ⚠️ **Probable DEM seam artefacts:** straight N–S "steep" stripes along ~351.8°E (through the summit) and
  ~353.3°E, and N–S streaks in the E-W tilt map. They follow the stereo strip geometry, not the radial
  volcano. They overstate the summit-area slope. Check them before 4c (compare DEM profiles across the seam, or
  mask a few km either side of strip edges).
- C3 gaps: ~350.4–350.6°E and ~351.9–352.1°E (just E of the summit). DEM has an extra gap ~352.1–352.6°E.
- The dark western-flank flows (~351.0–351.5°E, 21–21.6°N) are inside the zone, have C3 and topography.

## DEM artefact bands — confirmed and masked
Tests (scratch scripts, figures in the session scratchpad):
- Not single-pixel seams: bands ~0.15–0.3° wide where heights jitter (step sign flips back and forth; a 500 m
  notch in flat plains at 353.4°E).
- **Plains test:** >1.3° of latitude from the summit, |2nd difference| of height is ~1 m normally but **8–9 m in
  three bands** (350.65, 351.7, 353.15°E), in BOTH directions, along the full 450 km box. Real plains can't do that.
- Not C3 radar noise: 4b's one noisy C3 strip (352.2–352.35°E) is where the DEM has a gap, not on the bands.
- Bands drift ~0.1° W going north, roughly with the orbit tracks → stereo processing artefacts per strip.
- Kunapipi's DEM (swath3) is ~4x smoother (baseline 0.25 m) and has no band inside its zone (one at 84.6°E, outside).

Fix: `dem_seam_mask()` in 4a, applied inside `load_dem()` (sets z = 0 → every step treats it as no topography).
Per 0.5° latitude slab, median roughness per 0.02° longitude bin; flag bins > max(4x slab median, 5 m), padded
0.04°, and kept only if a neighbouring slab is flagged within 3 bins (drops a caldera-rim false alarm at Kunapipi).
- Kunapipi: 0.3% of box masked (84.6°E only); **zone numbers identical** (77.4% topo, 61.3% flat), so the finished
  Kunapipi results stand (downstream steps not re-run).
- Sif: 18.4% of box masked. Zone: stereo topo 80.3% → **59.2%**; C3+topo+<1° 40.4% → **35.4%**; with clean C3
  **34.5%**. The 4 big flat patches (3.7–5.4k km², 113–128 km out) are essentially unchanged.
- The summit itself (351.6–351.9°E band) is now "no topography".
- Caveat: a weaker lumpy band at ~351.2°E (below the 5 m floor) remains, crossing the western flank. Watch it in 4c–4f.

## Step 4b (Sif)
Noise threshold 1.29 (Kunapipi 1.22); 7% of the zone is noisy C3, almost all in one strip at 352.2–352.35°E.

## Next
1. 4c → 4d → 4e → 4f for Sif. 4c needs the 44.5°/31° geometry; slope response differs from
   Kunapipi (30.7°/16.4°), so re-check the predicted bias.
2. Get the Sulcanese flow coordinates and test that spot specifically.
3. Then Toci Tholus (also maxwella; check its C2 the same way).

---
# Step 4d — C3 offset is strip-by-strip, not constant (affects Kunapipi too)
- First Sif run: one constant offset left the WEST half (350.6–351.9°E) 600–800 m off (58% within 600 m).
- Cause: the raw N-S shift in the west was pinned at −900 m = the edge of the ±3 px (±900 m) search. With ±10 px:
  1,546 of 1,552 windows match. The N-S offset is a **staircase of N-S strips** (C3 orbit groups):
  −1,190 m (349.75–350.3°E), −955 (350.6–351.55), ~−300 (351.6–353.1), ~+250 (353.15–353.3, narrow).
- Fix in 4d: SY = 10; offset at each point = median of the 7 nearest TRAINING windows, east-west distance ×4
  (`local_offsets`, `offset_grids`, saved as `off_tab` in ortho_c1_c3.npz; `offsets(d, …)` rebuilds it, with a
  fallback for old constant-offset caches). 4c uses `s4d.offsets`. Relief scale chosen with leave-one-out offsets.
- Sif result: relief scale 70 km; mean offset −3.15 km E / −0.69 km N; per strip E −3.37…−2.81 km, N −1.18…−0.24 km.
  Checkerboard test: constant 86% / strip-local **100%** within 600 m (29 m spread — FLATTERED: test windows half-
  overlap their neighbouring training windows).
  **Honest test** (train on even 1° latitude bands, test windows ≥19 km inside odd bands, no shared pixels):
  constant 22% ≤300 m / 89% ≤600 m; strip-local **87% ≤300 m / 100% ≤600 m**; E-W spread ~150 m either way
  (the gain is N-S). Quote the band-test numbers, not the checkerboard ones.
- ⚠️ **Kunapipi (control run, then cache restored):** N-S strip offsets +297…+1,233 m. The old ±900 m search
  silently dropped windows beyond +900 m as edge hits, so "99% within 600 m" (2026-10-10) was measured only where
  the constant fit. With the wide search: constant 87%, strip-local 100% within 600 m. In its most-offset strips,
  Kunapipi C1/C3 were compared up to ~700 m out of line. Its null result probably stands (misalignment makes
  false alarms rather than hiding change), but **Kunapipi 4c–4g should be re-run** with the new 4d. Its
  `data/kunapipi/ortho_c1_c3.npz` and 4d figure were restored from backup so its saved results stay consistent.

# Step 4c (Sif)
- Incidence C1 44.6°, C3 31.0°, look azimuth 85.2°. Slope bias is ~1/3 of Kunapipi's: 1° toward the radar
  +0.14 dB (Kunapipi +0.37), 3° +0.43, 5° +0.77.
- Clean, judgeable zone ground: median |bias| 0.07 dB; 99.1% < 0.5 dB. 38% of the ground steeper than 1° still has
  bias < 0.5 dB, so the 1° rule is stricter than needed at Sif.
- Left-Look mosaic is genuine C1 here (1.9% identical samples). Overall C3−C1 calibration offset −1.54 dB.
- Real C3−C1 spread (aligned, strip levels removed): 1.01 dB at 0.6 km, 0.36 dB at 3 km, 0.17 dB at 9 km
  (Kunapipi before 4e: 0.61 / 0.33). Response to predicted slope bias only 0.06–0.11; the slope effect is too small to see.
- ⚠️ The only predicted ≥1 dB streaks are thin N-S lines at ~351.2–351.4°E, on the weak DEM artefact band that
  the seam mask misses. Treat predictions there as suspect.
- The real-minus-predicted map is bluer west of the C3 gap and redder east of it (a level difference between the
  orbit groups); 4e's terrain classes and strip leveling should absorb it, check.
- A strong red/blue spot on the western flank at ~351.25°E, 21.7°N sits on that weak band. Watch it in 4e/4f.

# Step 4e (Sif)
- 108,965 usable 600 m pixels. Slope response b = 0.12 (Muhleman = 1), so the slope effect is ~invisible at Sif.
- Terrain-class offsets are small: +0.21 dB (darkest) … −0.32 dB (brightest rough); Kunapipi's were ~3x larger.
- Noise floor (held-out squares, after correction): 0.97 / 0.44 / **0.33** / 0.24 / 0.16 dB at 0.6 / 1.8 / 3 / 5.4 / 9 km.
  The terrain correction only gains 1–11% here (it's a small effect at these angles).
- Beyond ±3σ at 3 km: 14 brighter, 13 darker (chance ≈ 6 each): balanced, heavy-tailed.
- 6 patches ≥ 9 km², all on trustworthy ground, **all at 351.1–351.4°E** (57–114 km W/SW of the summit):
  | # | sign | km² | peak | lat | lon°E |
  |---|---|---|---|---|---|
  | 1 | brighter in C3 | 14.4 | +2.80 dB (8.6σ) | 21.76 | 351.27 |
  | 2 | brighter in C3 | 27.0 | +2.35 dB (7.2σ) | 21.68 | 351.26 |
  | 3 | darker | 9.0 | −1.66 (5.1σ) | 20.80 | 351.37 |
  | 4 | darker | 10.1 | −1.55 (4.8σ) | 20.83 | 351.30 |
  | 5 | brighter | 10.4 | +1.46 (4.5σ) | 20.93 | 351.37 |
  | 6 | darker | 13.0 | −1.36 (4.2σ) | 21.04 | 351.13 |

## Checks on the 351.1–351.4°E cluster (scratch scripts in the session scratchpad `cand/`)
- **Not misalignment:** a local C1/C3 shift search (±2.5 km N-S, ±2 km E-W) around each candidate finds the best
  match at zero shift; 10–12 training windows within 25 km agree on the strip offset (−940…−1,090 m N-S).
- **Not a noisy stripe:** per-0.1° longitude, the residual spread at 351.1–351.4°E (0.34–0.36 dB at 3 km) equals its
  neighbours; only the rate of >3σ spots is higher (1.2–2.1% vs 0.1–0.8%). So: a few strong spots, not a band.
- **#1 + #2 (41 km² together, western flank, ~58 km W of the summit):** the C3−C1 difference has sharp edges that
  follow geological units (`output/sif/candidates_1_2_zoom.png`): a NW–SE tongue (351.15→351.30°E, 21.83→21.75°N, its SE end pointing toward the summit)
  and a triangle (~351.22–351.30°E, 21.65–21.71°N). Both units are very dark in C1 and much less dark in C3
  (C1 −2.0 dB, C3 −0.3 dB relative to a 19 km background).
- **Not the "smooth lava dims at 44.6°" effect:** every other dark unit in the zone (even −9…−2 dB, darker than these)
  brightens only +0.1…+0.2 dB in C3; only 0.17% of equally dark ground elsewhere reaches 3σ.
- 4f shape-match: #1 at the 17th percentile, #2 at the 12th (C1 and C3 fine structure differ more than at random spots,
  as a new deposit would). #3–#6: 58th–90th percentile (same structure in both, more like the noise tail).
- **Caveats:** (a) it's on the weak DEM band ~351.2°E (doesn't matter much: b = 0.12, parallax errors ≪ a pixel);
  (b) only one later image (no C2 at Sif); (c) a processing glitch in one C1 orbit over that unit can't be excluded
  without checking the C1 F-BIDR orbit strips directly; (d) this is the same flank, same cycle pair and similar size
  (~30 km²) as Sulcanese et al. (2024): it may simply be **re-finding their flow** (coordinates still to be checked).

# Step 4f (Sif)
- Planted fakes (240): detection 98% at ±3–4 dB, 88% at +2 dB, 73% at −2 dB (median 24 km²); ~60% at +2 dB / 47% at
  −2 dB for 15 km² flows. Held-out survival 99%. Thresholds: E-W dipole > 0.50, shape %ile > 98 (edge test inactive: > 100).
- **All 6 survive** (0 flagged as small topography). Expected: at Sif's angles the slope/topography signal is weak, so
  the filter has little to remove. The E-W profile panel is empty because it only plots flagged candidates.
- 4g skipped (no C2).

## Verdict for Sif (screener level)
Candidates #1–#2 are the strongest outliers in either target so far and pass every check we have. They are on the
western flank, where Sulcanese et al. report a new C1→C3 flow. Best reading: **a probable real backscatter change,
very likely the same flow**, not an independent discovery until compared with the paper's figure. #3–#6 are
weaker (4–5σ, structure shared by both cycles) and consistent with the heavy noise tail.

# 2026-11-07 — Compared with Sulcanese et al. (2024) Supplementary Information
Title: "Evidence of ongoing volcanic activity on Venus revealed by Magellan radar", Nature Astronomy 8, 973–982,
doi:10.1038/s41550-024-02272-1. KT has the SI PDF (`~/Downloads/Sulcanese2024_Venus_SupplementaryInfo.pdf`, 17 pp.).
- The SI gives no coordinates, but **Supp. Fig. 3** (flow-direction analysis) maps the Sif flow on a ~65 km-wide C1 image.
  Same scene as our `output/sif/candidates_1_2_zoom.png`: dark triangle top-left, dark NW-SE tongue, pale rounded blocks,
  and a small bright ring with a hook at ~70% across / ~70–75% down (≈ 21.62°N, 351.35°E in our frame).
  Their change mask runs from that ring NW into the dark tongue (≈ 21.62–21.80°N, 351.2–351.35°E): **it covers our
  candidates #1 and #2.** (Match by landmarks, by eye; their figure has no grid.)
- **Supp. Fig. 1 histograms agree in sign:** inside their mask C1 −2.86 dB, C3 −0.10; outside C1 +2.01, C3 +0.57.
  Mask relative to surroundings: C1 −4.9 dB, C3 −0.7 dB (ours: −2.0 / −0.3 at 3 km, after class offsets).
  Ours is weaker because of 3 km averaging and the terrain-class correction.
- Their Sif incidence angles (Supp. Tables 1–4): **C1 44.8°, C3 30.6°**; ours from GEOM.TAB: 44.6° / 31.0°. ✓
- Their flow-direction analysis says the flow runs roughly WNW (downslope), consistent with the tongue pointing away
  from the summit.

**Conclusion:** the screener independently recovered the published Sif Mons flow as its strongest signal, without
being told where to look. A good blind validation of Steps 4a–4f. #1–#2 are not a new discovery; #3–#6 (south, 4–5σ)
are not in the paper and look like the noise tail. The C1 F-BIDR glitch check is no longer a priority (the paper's
team saw the same change in their own processing).

# 2026-11-07 — Kunapipi 4c–4g re-run with strip-by-strip alignment
Done with the new 4d (local strip offsets, ±3 km N-S search); 4g C2 caches deleted and rebuilt.
- **4d:** reference scale 50 km; mean C3 offset −2.15 km E / +0.56 km N; strips E −2.46…−1.82, N +0.30…+1.23 km.
  Held-out (checkerboard; flattered, see Sif): constant 54% ≤300 m / 87% ≤600 m; strip-local **99% / 100%**; 35 m E-W spread.
- **4c:** calibration offset +1.49 dB; 96.7% of clean ground has |predicted slope bias| < 0.5 dB; slope response 0.24–0.32;
  real C3−C1 spread 0.56 dB at 3 km (Oct: 0.58).
- **4e:** b = 0.42; noise floor 1.10 / 0.59 / **0.45** / 0.33 / 0.24 dB at 0.6 / 1.8 / 3 / 5.4 / 9 km (Oct: 0.47 at 3 km).
  Beyond ±3σ: 35 brighter / 64 darker (Oct pattern: dark-heavy). 26 patches, 18 on trustworthy ground (Oct: 17), mostly
  the same places (e.g. #1 −34.44/87.16, #2 −34.78/86.03, #3 −34.00/85.42 all as before).
- **4f:** fakes detected 96% (+4 dB), 88% (+3), 54% (+2), 35% (−2), 83% (−3); held-out survival 89%. Thresholds: E-W
  dipole > 0.66, shape %ile > 77, edge %ile > 91. **15 topography, 2 can't judge, 1 survives** (#11, −33.47°/87.77°E,
  +2.1 dB = Oct #14). (Oct: 11 / 1 / 5.)
- **4g:** C2 alignment unchanged (+0.34 km E / +2.1 km N; held-out only 35% ≤600 m, as in Oct). Survivor #11 → **C2 like
  C1** (C2−C1 +0.20 ± 0.79, C2−C3 −1.52 ± 0.68); can't-judge #14, #17 → inconclusive. Controls (15 topography): 7 like C1,
  7 inconclusive, 1 neither.

**Verdict unchanged: no confirmed change at Kunapipi.** The October misalignment (up to ~700 m in some strips) did not
create or hide candidates; the null result stands with the corrected alignment. Outputs in `output/kunapipi/` replaced.

## Next
1. Consider tightening the DEM seam mask for the ~351.2°E band at Sif (e.g. a lower metre floor at Sif only).
2. Toci Tholus (maxwella swath; check its C2 coverage first).
3. Optional: the Niobe Planitia site from Sulcanese et al. as a second blind validation (C1/C3 and C2).
4. Weak spot in the pipeline: the C2 alignment (35% within 600 m). Worth improving before relying on 4g anywhere.
