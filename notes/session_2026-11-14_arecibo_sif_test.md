# Session 2026-11-14 — Arecibo before/after test at Sif Mons

## Why
The Magellan screener cannot separate the published Sif change (Sulcanese et al. 2024; between Cycle 1, 1990, and
Cycle 3, 1992) from false alarms. Arecibo imaged Sif from Earth in **1988 (before)** and in 2012, 2015, 2017, 2020
(after). A review (Nolan et al. 2026) says a 1988-vs-2017 comparison showed no change ≥ 10 km², with no stated
detection limit. This test measures that limit at Sif and then looks at the published patches.

## What has already been seen (honesty note)
Before writing these rules I looked at 220 km Arecibo chips of Sif by eye (`output/arecibo_scout.png`). I saw that
the years differ in sharpness and contrast. I did not measure anything at the published patches.

## Rules (written and committed before any measurement)

**Data.** Arecibo OCP maps (PDS, 1 km pixels), years 1988, 2012, 2015, 2017, 2020. Window ~19–25°N around Sif.
Reference grid: 2017.

**Patches under test** (from `output/sif/screener4f_candidates.csv`, matched to the paper's mask on 2026-11-08):
- P1: 21.759°N, 351.269°E, 14.4 km², Magellan peak +2.8 dB → disk radius 2.14 km.
- P2: 21.679°N, 351.257°E, 27.0 km², Magellan peak +2.35 dB → disk radius 2.93 km.

**Alignment.**
1. Each year is aligned to 2017 with local shifts from tile cross-correlation (tiles ~40 km) within 200 km of Sif.
2. 2017 is tied to the Magellan Cycle 1 image (`data/sif/ortho_c1_c3.npz`, resampled to the Arecibo grid) the same way,
   so the patch positions can be placed on the Arecibo maps.
3. Hold-out check: shifts fitted on half the tiles, tested on the other half.
   **The test is valid only if ≥ 90% of held-out tiles are within 2 km**, for 1988, 2015 and 2017-to-Magellan.

**Statistic.** All years are blurred with a Gaussian (σ = 1 km) in linear power. For a disk:
S(year) = 10·log10(mean power in disk) − 10·log10(mean power in a ring from r+2 to r+8 km).
ΔS = S(after) − S(1988). Using disk-minus-ring removes calibration offsets and the incidence-angle trend.
**Primary: ΔS averaged over 2015 and 2017** (the two best years). Secondary: each after-year alone.

**Controls.** Disks of the same radius on a 6 km grid within 150 km of the patches, excluding anything within 15 km
of P1 or P2. "Matched" controls: ring brightness in 2017 (relative to the local 100 km median) within ±2 dB of the
patch's. The null distribution is the matched set if it has ≥ 200 disks, otherwise all controls.
**Detection threshold: the 99th percentile of control ΔS** (one-sided: brighter after).

**Fakes.** At each control disk, the after-year power inside the disk is multiplied by 10^(A/10) before the blur.
Amplitudes A = 1, 1.5, 2, 3, 4 dB, plus the patch's own Magellan peak (2.8 / 2.35 dB) and half of it.
Detection rate = share of fakes above the threshold.

**Verdict.**
- **Sensitive** = ≥ 80% of fakes at the Magellan peak amplitude are detected (per patch).
- Sensitive and patch below threshold → Arecibo shows no lasting brightening of the Magellan size at that patch.
- Sensitive and patch above threshold → consistent with a real, lasting brightening (then check for artefacts).
- Not sensitive → **Arecibo cannot say**, whatever the patch value is.

## Limits known in advance
- A new flow could be bright at Magellan's Cycle 3 angle and polarisation and not at Arecibo's (25–32°, circular
  polarisation). So "no brightening in Arecibo" would weaken, not refute, the published change. The fake amplitude
  borrowed from Magellan is an assumption; that is why half-amplitude is also reported.
- The Magellan value used is the peak, not the patch mean, so the full-amplitude fakes are optimistic.
- Fakes are injected into already-blurred real data, so a real patch would be slightly more smeared.
- Two patches, one site. No correction for testing two patches.

## Run 1 (alignment by one second-order polynomial per year) — INVALID by the rule
Held-out tiles within 2 km: 1988 96%, **2015 56%**, 2020 78%, 2012 0%, 2017-to-Magellan 90%. The 2015 alignment
fails the 90% rule, so this run does not count. For the record, it would have read: both patches below threshold
(P1 +0.22 dB vs +0.81; P2 −0.04 dB vs +0.70), fakes at the Magellan peak found 100% of the time.

## Amendment (written after Run 1, before Run 2)
I have now seen Run 1's patch values, so this amendment changes **only the alignment method**. The validity rule, the
statistic, the controls, the fakes and the verdict rule stay as written above.
- Reason: one smooth polynomial over a 460 km box cannot follow shifts caused by the volcano's height (each year
  views Sif from a slightly different direction, which moves high ground by a few km). The original rule text said
  "local shifts"; Run 1 did not really do that.
- New method: non-overlapping 30 km tiles; the shift field is a smoothed thin-plate spline through the tile shifts.
  Hold-out as before (fit on a random half of the tiles, test on the other half), same 90%-within-2-km rule.
- Secondary years (2012, 2020) are reported only if their own alignment passes the same rule.
- If Run 2 also fails the rule, the test stays invalid and no further alignment attempts are made today.

## Run 2 (local spline alignment, 30 km tiles) — also INVALID
Held-out tiles within 2 km: 1988 48%, 2015 39%, 2020 48%, 2012 2%, 2017-to-Magellan 78%. Worse than Run 1: smaller
tiles give noisier shift measurements, and the hold-out number mixes true misalignment with that measurement noise.
As committed above, no further alignment attempts were made.

## Result
**The test is invalid by its own rule. It gives no verdict on the Sif change.**

What the two runs showed anyway (context, not evidence):
- Patch values were unremarkable in both runs: P1 +0.20 / +0.22 dB, P2 −0.07 / −0.04 dB, against thresholds of
  +0.7 to +0.8 dB. Percentile among controls: 73 and 43–47.
- Year-to-year scatter of the disk contrast on control ground is small: robust σ 0.32–0.38 dB.
- Fakes placed exactly on a control disk were found 90–99% of the time at 2 dB, and 100% at the Magellan peak.

Why "would read: no brightening" cannot be trusted:
- **Patch placement.** The Arecibo maps sit ~10 km off the Magellan grid here (median 9.6 km before alignment), and
  after alignment only 78–90% of held-out tiles agree within 2 km. The patches have radii of 2.1 and 2.9 km. A real
  patch could sit mostly outside its disk. The fakes do not have this problem (they are injected exactly on the
  disk), so the fake detection rates are optimistic.
- **Year-to-year alignment.** A patch that moves 2 km between years is diluted in the same way.
- 2012 is unusable at this scale (match r ~0.4, shifts at the edge of the search range).

## What was learned
- The radiometry is good enough: 0.3–0.4 dB scatter means a 2 dB change in a 14–27 km² patch is, in principle, visible.
- **Geometry is the limit, not noise.** The archive maps are not registered well enough (to each other or to
  Magellan) for patches of 2–3 km radius.
- The professionals' "no change ≥ 10 km²" by eye therefore probably rests on the same weak point, but that is my
  inference, not something they state.

## Options for a valid version (not started)
1. Design for the alignment that exists: one disk of ~6 km radius covering both patches (tolerates ~2 km error), and
   fakes injected with random 2–3 km offsets so placement error is inside the detection rate. Cost: the published
   29 km² is diluted in a ~110 km² disk (a 2.5 dB patch becomes roughly +0.8 dB), which is near the threshold.
2. Go to the raw single looks (PDS3 delay-Doppler archive) and map Sif ourselves with proper tie points. Much more
   work, and the right way.
3. Estimate the tile-measurement noise separately (shift a tile against itself with known offsets) so the hold-out
   rule measures alignment, not measurement noise. This is a fairer rule, but it must be fixed before looking again.

Files: `tools/arecibo_sif_test.py` (Run 2 version; Run 1 is in commit history), `output/sif/arecibo_test.png`,
`output/sif/arecibo_test_chips.png`, `output/sif/arecibo_test.csv`.
