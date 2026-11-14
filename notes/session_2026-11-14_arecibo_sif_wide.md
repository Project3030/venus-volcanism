# Session 2026-11-14 (later) — Arecibo before/after test at Sif, wide-disk version

## Why
The first Arecibo test (`session_2026-11-14_arecibo_sif_test.md`) was invalid: the maps could not be aligned to
~2 km, and the patches are only 2–3 km in radius. This version is built to live with that alignment. It uses one
disk big enough to hold both published patches even if they are misplaced by a few km, and it puts the measured
alignment error inside the fakes, so the detection rate already includes it.

## What has already been seen (honesty note)
I have seen the first test's numbers: small-disk values at P1/P2 were unremarkable, control scatter was 0.3–0.4 dB,
and I looked at 60 km chips of all years. I have not measured anything with a 6 km disk. My rough guess before
running: a full-size fake gives about +1 dB and the threshold will be near +0.6 dB, so the test may be marginal.

## Rules (written and committed before running)

**Data, blur, statistic:** as in the first test. OCP maps, Gaussian blur σ = 1 km, S = disk-minus-ring contrast in dB,
ring from r+2 to r+8 km. ΔS = mean of S(2015) and S(2017), minus S(1988). Years 2012 and 2020 are not used.

**Alignment:** the Run 1 method (one second-order polynomial per year, 40 km tiles), unchanged. No tuning.
Sanity floor only: the test is invalid if the median held-out residual exceeds 3 km for 1988→2017, 2015→2017 or
2017→Magellan.

**Disk under test:** radius 6 km, centred on the published mask centroid (21.721°N, 351.264°E).

**Controls:** 6 km disks on a 12 km grid within 150 km, excluding centres within 25 km of the test disk.
Matched = ring brightness in 2017 within ±2 dB of the test disk's (used if ≥ 200 disks, otherwise all).
Threshold = 99th percentile of control ΔS (one-sided, brighter after).

**Fakes:** the published change as we measured it with Magellan: two sub-patches, P1 (radius 2.14 km) and P2
(radius 2.93 km), at their real positions relative to the disk centre, brightened by k × (2.8 dB, 2.35 dB).
- Placement error: each fake is shifted by a vector drawn at random from the held-out alignment residuals
  (2017→Magellan). In the 2015 image it is shifted additionally by a vector drawn from the 2015→2017 residuals.
- 5 random draws per control disk. k = 0.5, 0.75, 1, 1.5.
- Detection rate = share of fakes with ΔS above the threshold.

**Verdict:**
- **Sensitive** = ≥ 80% of k = 1 fakes detected.
- Sensitive, disk below threshold → Arecibo shows no lasting brightening of the Magellan size at the Sif site.
- Sensitive, disk above threshold → consistent with a lasting brightening (then check for artefacts).
- Not sensitive → **Arecibo cannot say**.
- The k = 0.5 rate is reported next to the verdict, because the Magellan peak overstates the patch mean.

## Limits known in advance
- The same as before: a flow bright at Magellan's angle and polarisation need not be bright at Arecibo's.
- The residual vectors include tile-measurement noise, so the placement error in the fakes is somewhat overstated.
  That makes the test conservative (harder to call "sensitive").
- Overlapping control rings are not independent; the percentile threshold does not need independence, but the
  effective number of controls is smaller than the count.
- A wide disk cannot say which sub-patch changed.
- This is a second attempt at the same question after an invalid first one. The patch values from the first attempt
  were known when these rules were written.
