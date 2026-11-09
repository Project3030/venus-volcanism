# Session 2026-11-09 — Fixing the Cycle 2 (Step 4g) check

## Why
At Niobe the Cycle 2 test was the one thing that could separate "new bright lines" from "old lines only visible at
25°", because C2 (Aug 1991) imaged at 24.9°, almost the same as C3 (25.3°). But the first run was too noisy to say
anything: C2 errors ±1.1–2.7 dB, held-out alignment 74% within 600 m, and visible stripes through the C2 chips.

## Diagnosis
Per-orbit grids at 1.2 km, compared with each other and with C1 (`scratchpad` diagnostic, not kept):
- Neighbouring strips differ by **+4.6 to +6.2 dB** in their overlaps. That's not an offset between orbits: inside
  every strip, C2 − C1 climbs from about −3.4 dB on the west edge to +2.3 dB on the east edge (~2.2 dB per 100 columns).
  Overlaps put one strip's bright east edge on the next strip's dark west edge, so the mosaic had sharp seams.
- Kunapipi strips have the same ramp, smaller (median 3.0 dB vs 6.2 dB at Niobe).

## Fix 1: brightness levelling (no C1/C3 used)
1. Per strip, the median brightness of each image column over all lines in the box, fitted with a cubic, is removed.
   Hundreds of km of terrain average out, leaving the instrument's cross-track ramp.
2. Whole strips are then levelled against each other from their overlaps (least squares, mean 0). Only neighbouring
   strips overlap enough, so it's a chain and the overlap misfit is 0 by construction.
Niobe: ramp 6.2 dB (1.1–8.0) removed; strip offsets −1.6 to +2.6 dB.

## Fix 2: place-by-place alignment
After parallax + one constant, the held-out residual varied across the box (each orbit has its own position error). As
Step 4d does for C3, the offset is now the local median of the 7 nearest training windows (E-W distance ×4), with 4d's
settings unchanged (not tuned on the test windows).

| | constant offset | place-by-place |
|---|---|---|
| Niobe held-out within 600 m | 75% | **99%** (85% within 300 m) |
| Kunapipi held-out within 600 m | 35% | **96%** (90% within 300 m) |

Caveat: 38 km windows on a 19 km checkerboard overlap their neighbours, so held-out windows share some pixels with
training windows. Step 4d's check has the same limitation.

## Results
**Niobe** (C1 44.6°, C2 24.9° from the east, C3 25.3°):

| # | type | C3−C1 | C2−C1 | C2−C3 | reading |
|---|---|---|---|---|---|
| 3 | brighter, survives | +1.69 | +0.07 ± 0.43 | −1.61 ± 1.17 | inconclusive (leans C1) |
| 4 | brighter, survives | +2.25 | +0.19 ± 0.60 | −2.06 ± 0.77 | **like C1** |
| 5 | darker, survives | −1.37 | −0.85 ± 0.75 | +0.51 ± 0.71 | inconclusive |
| 6 | darker, survives | −2.52 | +0.32 ± 0.95 | +2.84 ± 1.85 | inconclusive |
| 8 | darker, survives | −1.98 | −0.58 ± 0.72 | +1.40 ± 0.77 | inconclusive |

Most of the improvement came from the levelling (errors fell to about a third). The alignment fix barely moved the numbers.
- In the chips, the NE bright lines at #3 and #4 that are obvious in C3 are **not visible in C2**. The same C2 chips do
  show older lines that are also in C1 and C3 (#5, #6), so C2 can show features like these.
- This matches the paper's SI (inside their mask C2 ≈ C1).

**Kunapipi:** the survivor (#11) still reads "like C1", now with tighter errors (C2−C3 −1.23 ± 0.54 dB). Of 15
topography controls, 7 read "like C1". At Kunapipi that's expected: C2 (25°) is closer in angle to C1 (31°) than to
C3 (16°), so known angle artefacts also land "like C1". So "like C1" is weak evidence at Kunapipi.

## What this means for Niobe
- If the brightening were only because 25° shows more than 45°, C2 at 24.9° should look like C3. For #4 it doesn't
  (2.7σ), and #3 leans the same way. That argues against a pure incidence-angle explanation.
- **It does not prove new lava.** C2 looked from the opposite side. Thin lines with one-sided slopes (small scarps,
  ridges) can be bright from the west and invisible from the east. The paper's critics could make that argument. A
  flow with no relief would look the same from both sides, so the C2 result fits a change between Aug 1991 and May 1992
  better, but doesn't exclude asymmetric relief.
- Next test idea: is there any other feature in the box that is bright in C3, faint in C1, and also absent in C2?
  If many old features behave like that, look direction (not change) is the likely cause.

## Also
- `writeups/kunapipi_technical.md` updated (the 35% sentence); its PDF and the summary still need rebuilding.
- New caches: `data/<target>/c2/c2_grid_levelled.npz`, `c2_alignment_v3.npz` (old ones are no longer read).
