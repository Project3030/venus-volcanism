# Session 2026-11-14 — The false-alarm cluster at the Kunapipi control

## Why
11 of the 21 control survivors sit in one ~60 km area of `ctrl_kunapipi` (77.2–77.8°E, 33.7–34.3°S). My untested
hunch (2026-11-09) was that uneven brightness between Cycle 3 orbit strips causes them.

## First look (exploratory, before any rule)
I drew a plain C3−C1 map of `ctrl_kunapipi` with the candidates on it (not kept; scratch figure).
- There **is** a broad north–south stripe, ~40 km wide and ~0.7 dB darker in C3, near 78°E. That is a strip
  brightness offset.
- **The cluster is not on it.** The survivors sit on dark bands that run east-north-east, at ~33.5°S and
  33.8–34.2°S. Those look like terrain units (e.g. lava flow fields) whose brightness changes with viewing angle
  differently from their surroundings.
- New idea from this look: a false alarm of this kind is a peak inside a larger region of the same sign. A new lava
  flow on ordinary ground would not be. A "neighbourhood" measure might separate them.

Because the new idea came from looking at `ctrl_kunapipi`, that site cannot test it fairly. The rules below
therefore require it to work on the other control sites too.

## Rules (written and committed before computing either score)

**Map:** the Step 4e class-corrected difference map (`residual`, usable pixels only) on its ~600 m grid, per site.
σ = the site's 3 km noise floor. s = +1 for a "brighter" candidate, −1 for "darker".

**Test A — strip hunch.** Strip score = s × median of the map in a 3 km-wide north–south column through the
candidate, using only pixels 10–60 km north or south of it. (Orbit tracks tilt a few degrees from north; over 60 km
that is a few km against ~20 km strips, so it is ignored.)
- Null: the same score at random usable pixels, with both signs.
- **Hunch supported if ≥ 6 of the 11 cluster survivors exceed the null's 95th percentile. Otherwise rejected.**

**Test B — neighbourhood.** N = s × mean of the map in a ring 6–15 km from the candidate's peak, divided by σ.
Needs ≥ 30% usable pixels in the ring, otherwise "can't judge" (never flagged).
- Null: the same at usable pixels on a 3 km grid, all eight sites pooled, both signs. This is what a fake patch
  dropped at a random place would score. Threshold T = 95th percentile, so ~5% of fakes would be flagged.
- **B passes as a filter only if all three hold:**
  1. AUC ≥ 0.75 for control survivors against the null (same bar as the line-strength test of 2026-11-09);
  2. it flags ≥ 11 of the 21 control survivors;
  3. it flags ≥ 2 of the 6 control survivors that are **not** in `ctrl_kunapipi`.
- The four published patches (Sif #1, #2; Niobe #3, #4) are reported but are not part of pass/fail, because we do
  not know whether they are real.
- If B passes it is proposed as an extra Step 4f flag. Nothing is added to the pipeline in this session.
