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
