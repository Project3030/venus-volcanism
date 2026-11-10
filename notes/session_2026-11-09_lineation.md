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

## Results
### Test 1 (controls only): L does not predict the false alarms
| Measure | 21 control survivors: AUC | p | 8 bright survivors: AUC | 11 candidates 4f had rejected: AUC |
|---|---|---|---|---|
| **L (line strength, primary)** | **0.59** | 0.08 | 0.63 | 0.70 |
| A (texture amplitude) | 0.63 | 0.02 | 0.64 | 0.72 |
| C (line coherence) | 0.53 | 0.31 | 0.59 | 0.57 |

The bar was 0.75. L at 0.59 is close to a coin toss. **Test failed.**

### Test 2: the threshold removes almost nothing
T = 0.564 (90th percentile of control background L).
- Control survivors above T: **1 of 21** (ctrl_niobe #3). The strongest false alarm, ctrl_kunapipi #2, has L = 0.49
  (79th percentile of its own ground), under the threshold.
- Study sites: the four published patches are all below T (Sif #1 0.28, Sif #2 0.22, Niobe #3 0.11, Niobe #4 0.21;
  21st–68th percentile of their own ground). Two dark Niobe survivors (#5, #6) are above T.
- The published patches are on ground that is not strongly lined. But so are 20 of the 21 control false alarms,
  so this does not set the published patches apart.

### Is the measure itself working?
`output/lineation_maps.png`. At ctrl_kunapipi, L lights up the thin bright fracture lines in the south-east, so it
does find lines. The survivors are somewhere else: 11 of the 15 sit in one cluster in the west (77.2–77.8°E,
33.7–34.3°S), on a broad bright feathery belt where L is middling.

## Verdict
1. **No new filter.** By the rule set in advance, line strength does not predict false alarms, and a threshold on
   it would remove 1 of 21. Nothing was added to the pipeline.
2. **My earlier reading was wrong, or at least unproven.** The controls note said lined ground drives the false
   alarms. That was an impression from image chips. Measured, it does not hold.
3. **What does hold:** the false alarms are clustered. One ~60 km area of one control holds 11 of the 21. Something
   local causes them. Candidates not yet tested:
   - a broad bright belt whose brightness depends strongly on viewing angle (the terrain classes are fitted over the
     whole zone, so a local patch that behaves differently is left over);
   - a Cycle 3 orbit strip with a slightly different brightness level (the cluster lies just east of a C3 data gap);
   - detail that shows in only one cycle. L can't see that by design (it needs detail in both), and neither can
     any measure that must leave a real new flow alone.
4. The comparison between published patches and false alarms is unchanged from the controls note: same rate, and
   similar strength.

## Limits
- One measure, with scales (1 km detail, 2.4 km window) chosen in advance and not tuned. A different line measure
  might do better; trying several until one works would be fooling ourselves, so I stopped at one.
- 21 false alarms, 15 from one control.
- A at southern Niobe (20–20.4°N) is very high over a whole block; not investigated.

## Next
1. Test the strip idea: mark each survivor's Cycle 3 orbit strip and its distance to a strip edge, on controls and
   sites. Cheap, and it would explain a cluster.
2. More controls (10–20), so the rate does not hang on one place.
3. Cycle 2 at the control survivors.
