# Session 2026-11-09 — Does "lined" ground explain the false alarms?

## Why
The control test (`session_2026-11-09_controls.md`) found survivors on quiet plains, most of them on ground crossed
by bright lines (ridge belts, wrinkle ridges). That was judged by eye. This session turns "lined ground" into a
number and tests it.

## Rules fixed before computing anything
**The measure** (`tools/lineation_check.py`), from the aligned C1 and C3 images at ~300 m:
- Remove everything broader than ~1 km from each image (high-pass), leaving fine detail.
- **Texture amplitude A (dB):** multiply the C1 detail by the C3 detail and average over a ~2.4 km window; take the
  square root. Speckle (radar grain) is different in the two cycles, so it averages to zero. What is left is fine
  detail that is on the ground in both years.
- **Line coherence C (0–1):** from the brightness gradients of both cycles (again multiplied across cycles so
  speckle cancels): 0 = detail points every way (blotchy), 1 = detail all runs one way (lines).
- **Line strength L = A × C.** This is the primary measure. A and C are reported too.
- Value at each candidate's centre. Needs ≥ 80% valid data in the window.
- The existing Step 4f shape and edge scores are percentiles against each place's own ground. On a place that is
  lined everywhere they flag nothing. L is in absolute units, the same everywhere.

**Test 1, controls only — does L predict false alarms?**
- Background: 3,000 random points per control inside the zone with valid L.
- AUC = the chance that a control survivor has higher L than a random background point from the same control
  (0.5 = no better than a coin, 1 = perfect). Pooled over the four controls. Permutation p-value from each
  survivor's percentile in its own control.
- "Predicts" means AUC ≥ 0.75. Same test repeated for A and C alone, and for candidates 4f already rejected.

**Test 2 — threshold and re-score.**
- Threshold T = the 90th percentile of control background L (controls weighted equally). Set on controls only.
- Count control survivors above T (false alarms the filter would remove, at a cost of ~10% of the ground).
- Then, and only then, compute L at the study sites and report each survivor's L, its percentile in its own site,
  and whether it is above T.
- Reading: published patches below T while control survivors are above → the published patches sit on a different
  kind of ground from the false alarms. Published patches above T → same kind of ground; no help.

**Known before the test:** the Step 4f CSVs already list a related number (shape_r) for every candidate, and I have
seen those. L itself has not been computed anywhere.
