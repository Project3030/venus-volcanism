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

## Results (one run, rules unchanged)
Counting note: the stated box (77.2–77.8°E, 33.7–34.3°S) holds 9 of the control survivors, not 11. `ctrl_kunapipi`
has 15 survivors in total; the "11" from 2026-11-09 was a looser by-eye count. The rule's "≥ 6" was kept as written.

**Test A — strip hunch: REJECTED.** Null 95th percentile at `ctrl_kunapipi` +0.18 dB. Cluster strip scores:
−0.05, +0.12, +0.22, −0.12, −0.17, −0.01, +0.01, −0.11, +0.01 dB. Only 1 of 9 exceeds the null (rule ≥ 6).
The survivors are 1.7–3 dB patches; a strip effect of ~0.1 dB cannot explain them. Strip brightness offsets exist in
the raw difference map (the ~0.7 dB stripe near 78°E), but they are not what produces these false alarms.

**Test B — neighbourhood filter: FAILS.** Threshold T = 0.33σ (flags 5% of random placements; 25,023 null points).
1. AUC 0.31 (rule ≥ 0.75).
2. Flags 0 of 21 control survivors (rule ≥ 11).
3. Flags 0 of 6 outside `ctrl_kunapipi` (rule ≥ 2).

Control survivors score N between −0.7 and +0.3, mostly slightly negative. So my idea was wrong in direction: a
false alarm is **not** a peak inside a larger same-sign region. If anything its surroundings lean the other way,
which is what a sharp contrast edge (a dark unit next to a bright one) gives. **No filter is added.**

## Unplanned observation (not a result)
The four published patches score the other way: Sif #1 +0.55, Sif #2 +0.30, Niobe #3 +0.48, Niobe #4 +0.68.
Three of the four are above T, and all four are at or above the highest control survivor (+0.3).
So on this one measure the published patches look different from the control false alarms, in the direction of
"the ground around them also got a little brighter".

Why this must not be read as evidence yet:
- It was not predicted. I predicted the opposite, and the test built on that prediction failed.
- n = 4, from two sites.
- **Pairing.** Sif #1 and #2 are ~9 km apart, and Niobe #3 and #4 ~11 km apart, so each sits inside the other's
  6–15 km ring. Part of the positive score is simply the twin patch. Control survivors also have neighbours in their
  rings, but of mixed sign.
- It has two opposite readings. (a) A real event that brightened a wider area than the mapped patches. (b) A
  regional viewing-angle effect on one terrain unit, with the "patches" being its peaks — which is the critique's
  argument. The score cannot tell these apart.
- There are no further published sites to test it on.

## Where this leaves the false-alarm question
Three candidate filters have now been tested with pre-set rules and all failed: line strength (2026-11-09),
strip brightness, and neighbourhood (today). The cluster at `ctrl_kunapipi` follows east-north-east terrain bands;
the best remaining description is "terrain units whose brightness depends on viewing angle differently from their
neighbours", which the terrain-class correction in Step 4e does not fully remove. I have no tested filter for that.

Files: `tools/neighbourhood_check.py`, `output/<site>/neighbourhood.csv` and `neighbourhood_null.npy`,
`output/neighbourhood_check.png`.
