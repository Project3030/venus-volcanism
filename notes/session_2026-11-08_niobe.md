# Session 2026-11-08 — Niobe Planitia (W), second blind validation, Steps 4a–4g

## Why Niobe
Sulcanese et al. (2024, *Nature Astronomy*) reported two new flows: Sif Mons (~30 km²) and western Niobe Planitia
(~45 km², "new bright sinuous lineations" running NE, near small shield volcanoes). Sif was re-found blind on 2026-11-07.
Niobe is the second test: a flat plain, not a volcano, with the biggest C1–C3 angle difference of any target.

## Locating the site without peeking
- Paper and abstracts give no coordinates. News reports only say "western Niobe Planitia, ~21°N".
- The authors' source data are open (Zenodo record 10875314, CC BY 4.0): images, difference maps and change masks for
  both sites. **Only the footprint of `C1_dB_Niobe.tif` was read** (20.91–21.59°N, 91.15–91.83°E, ~67 × 71 km) to set the
  zone. The masks were downloaded but **not opened until Steps 4a–4g had finished**.
- Zone centred on the footprint (21.25°N, 91.49°E), radius 100 km (31,400 km², ~7× the scene area), box 170 km.
  Caveat: the zone is centred on the scene, so "where in Niobe" was not blind. The search inside the zone was.
- Masks kept out of the repo (in the session scratchpad). `tools/paper_mask_compare.py --masks <folder>` re-creates the
  comparison after downloading them.

## Target file `targets/niobe.toml`
- No catalogue volcano here (nearest Hahn & Byrne volcanic field 08-515 is 250 km away). `target.py` now accepts an empty
  `catalogue_id`; Step 4a then prints "nan" in the Step 3 column.
- DEM swath `swath3` (84–96°E), same as Kunapipi.
- **Incidence (GEOM.TAB):**
  - C1: MG_0015 F20N097, MG_0120 F25N089, orbits ~978–990 (Dec 1990). 44.9° at 20°N, 44.5° at 22°N.
  - C3: MG_0098 F20N097, MG_0125 F25N089/F20N080, orbits ~4566–4580 (May 1992). 25.4° at 20°N, 25.2° at 22°N.
    Same within 0.02° from 77 to 97°E, so nothing is extrapolated.
  - C2: MG_0087 F20N080, 24.9°.
  - Paper: C1 44.8°, C3 25.3°, C2 24.9°. ✓
- **Cycle 2 exists:** F-BIDR scan, orbits 2778–2798 (7–10 Aug 1991), all right-looking. So Step 4g ran.

## Step 4a
- Only **51.7% of the zone is imaged by C3**. The USGS Stereo-Look mosaic stops at ~92°E. It also misses a N-S strip at
  ~90.9°E and an E-W band at ~20.6–20.75°N.
- 49.7% has stereo topography. C3 + topography + slope < 1°: **36.8%**. Median slope 0.43°: the flattest target.
- One low dome (~1 km high) at 21.0°N, 90.75°E. Otherwise flat plains.
- DEM artefact bands masked at 91.6 and 91.7°E (2.7%).

## Step 4b
Noise threshold 1.32. 3.4% of the zone is noisy C3, mostly along strip edges. Flat + clean C3 + topography: **35.0%**.

## Step 4d
- Largest angle difference so far (~19.4°). Theory: 1.11 m of parallax per m of height (518 m at the median height).
- Relief scale 40 km. C3 offset −3.69 km E / +0.20 km N. Strips E −3.83…−3.57 km, N −0.20…+0.29 km.
- Held-out: constant offset 86% ≤ 300 m, 99% ≤ 600 m. **Strip-local 100% / 100%**, 26 m spread.

## Step 4c
- C1 44.6°, C3 25.3°, look azimuth 85.2°. 1° toward the radar = **+0.24 dB** (Kunapipi 0.37, Sif 0.14, Toci 0.09).
- The model barely predicts the real difference: response −0.14 to −0.18. On such flat ground the slope term hardly matters.

## Step 4e
- 39,160 usable 600 m pixels. Slope response b = −0.05 (≈ none). Terrain classes: dark −0.6 to −0.9 dB, bright +0.2 to +0.6 dB.
- Noise floor at 3 km **0.39 dB** (9 km: 0.21). Between Sif (0.33) and Kunapipi (0.45).
- 18 brighter vs 43 darker blocks beyond ±3σ. 11 patches ≥ 9 km², 8 on trustworthy ground:

| # | sign | km² | peak | lat | lon°E | note |
|---|---|---|---|---|---|---|
| 1 | darker | 11 | −4.2 dB | 21.08 | 90.84 | dark wedge at a C3 strip edge |
| 2 | darker | 12 | −3.6 | 21.22 | 91.84 | bright dome, at the C3 data edge |
| 3 | **brighter** | 23 | +3.2 | 21.28 | 91.50 | NE-trending bright lines in C3, absent in C1 |
| 4 | **brighter** | 38 | +3.0 | 21.21 | 91.58 | same |
| 5 | darker | 80 | −2.5 | 20.86 | 91.24 | on a dark N-S C3 strip stripe |
| 6 | darker | 9 | −2.2 | 20.37 | 91.49 | at the C3 gap edge |
| 7 | darker | 10 | −2.0 | 21.04 | 91.84 | at the C3 data edge |
| 8 | darker | 9 | −1.8 | 20.93 | 91.45 | on a dark C3 strip stripe |

- The difference map shows faint N-S stripes (C3 orbit-strip brightness levels). The dark suspects sit on them.

## Step 4f
- Fakes found: +4 dB 95%, +3 82%, +2 57%, −2 58%, −3 80%. Similar to Kunapipi. The C1 image is grainy here: smooth plains
  return little echo at 45°.
- Thresholds: E-W dipole > 0.78, shape or edge percentile > 99. 94% of held-out fakes survive.
- 0 of 8 flagged as small topography. 3 can't be judged (data edge). **5 survive: #3, #4 (brighter), #5, #6, #8 (darker).**
  #3's edge percentile is exactly 99, at the threshold.

## Step 4g (Cycle 2, Aug 1991, right-looking, 24.9°)
- 100% of the box has C2. Held-out alignment 74% within 600 m (Kunapipi 35%). Theory and fit disagree on the C2 parallax
  slope (+2.15 vs +1.38 m/m).
- Every candidate is **inconclusive**: C2 errors ±1.1–2.7 dB. #4 leans "C2 like C1" (C2−C3 −2.26 ± 1.64 dB). #2 is "like C1".
- The C2 chips show large brightness jumps between C2 orbit strips; #4 sits right on one.
- **Bug fixed:** the 4g chip titles had Kunapipi's dates and angles hard-coded ("Nov 1990, 31°", "Mar 1992, 16°"). They now
  read the target's incidence tables. The Kunapipi chips made before the fix have wrong labels, but their numbers are fine.

## Comparison with the paper's masks (opened after 4a–4g)
`tools/paper_mask_compare.py` → `output/paper_mask_compare.png`

**Niobe:** mask 45.7 km² in 88 pieces, centroid 21.301°N, 91.512°E.
- Largest piece 10.4 km² at 21.300°N, 91.514°E. **Our #3 is 0.4 km away** (centre 21.283, 91.502).
- 2nd piece 6.1 km² at 21.206°N, 91.573°E. **Our #4 is 0.2 km away** (centre 21.209, 91.581).
- Our only two bright survivors are their two largest pieces. Our patches cover 31% of the mask (radius + 1 km).
- Most of the rest are thin NE lines further NW (21.35–21.5°N). They show in our map as red streaks just below the outlier
  threshold. One E-W line (21.12°N, 91.7–91.8°E) is in our masked-out ground.
- Our dark suspects are 10–73 km from any mask pixel. The paper's method found only brightening here.

**Sif (now checked with numbers):** mask 29.0 km², centroid 21.721°N, 351.264°E. Our #1 and #2 touch it (0.0 km) and hold
26% + 42% = **68% of the mask**. The other four survivors are 56–82 km away. This confirms the 2026-11-07 landmark match.

## Verdict
- **The method re-found the second published change blind.** At both published sites, the strongest bright survivors in a
  ~30,000 km² zone are the paper's largest change areas.
- That shows our screener and theirs see the **same signal**. It does not settle **what** the signal is. At Niobe the
  angle drops from 44.6° to 25.3°.
  - Smooth plains are dark at 45° (C1 is close to the noise floor), and thin features can become visible only at 25°.
    That is the 2026 critique's argument.
  - Our terrain-class and slope corrections remove average effects. They can't tell "new bright lines" from "old lines only
    visible at 25°".
- The test that could decide is C2 (Aug 1991): almost the same angle as C3 (24.9° vs 25.3°), but the opposite look direction.
  - The paper's own SI histograms (Supp. Fig. 2): inside the mask, C2 mean −5.69 dB ≈ C1 −5.65, while C3 is −0.25.
    So in their data C2 looks like C1.
  - Our 4g is too noisy to confirm: strip seams and 74% alignment.
  - If C2 really looks like C1, then either the change happened between Aug 1991 and May 1992, or the lines are visible
    only from the west. Opposite look directions also flip which way slopes face the radar.

## Next
1. ~~Improve C2 handling~~ Done 2026-11-09 (`session_2026-11-09_cycle2_fix.md`): #4 now reads "C2 like C1", #3 leans that way.
2. ~~Update the summary to four targets~~ Done 2026-11-09 (`writeups/four_targets_summary.pdf`, share package rebuilt).
3. Optional: run the paper's own difference image through our 4e statistics, for a like-for-like comparison of noise floors.
