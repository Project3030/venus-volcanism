# Session 2026-11-10 — Does the Cycle 2 test pass on ground where nothing changed?

## Why
At Niobe the strongest argument for a real change is Cycle 2 (Aug 1991, 24.9°, looking from the east): the bright
lines at #4 (and less clearly #3) are absent in C2, although C2 has almost the same angle as C3 (25.3°). The README
and summary say this "leans toward a real change".

That argument has never been tried on control ground. The Niobe control (`ctrl_niobe`, 5° west, same latitude, same
angles) has two bright survivors that look like the Niobe ones: thin lines sharper in C3 than in C1. If they also
come out "like C1" in Cycle 2, then "absent in C2" is what ordinary ground does, and it is not evidence of change.

There is also a statistical reason to expect "like C1" on ground with no change. Candidates are picked because
C3 − C1 is large. Part of that is chance noise in C3, which C2 doesn't share. So, picked this way, C2 will tend to
fall back toward C1 even with no change (the "winner's curse"). 4g's error bars don't allow for this. Controls,
picked exactly the same way, do.

## Rules (written and committed before Step 4g ran on the control)
- Step 4g code unchanged (commit 1d88e2a). Only `targets/ctrl_niobe.toml` gets a C2 incidence table (copied from
  Niobe) and a C2 orbit range (2750–2776, interpolated from GEOM.TAB, see the file). No settings are changed after
  seeing results. If alignment fails (held-out < 90% within 600 m), say so and stop; no re-tuning.
- **Primary:** the 4g reading of the two bright control survivors, ctrl_niobe #1 and #3.
  - If at least one reads "like C1", or leans that way the way Niobe #3 was described (f < 0.3 and C2 − C3 more
    than 1σ below zero): "absent in C2" also happens with no change. The README and summary stop calling the Niobe
    C2 result evidence for change.
  - If both read "like C3": the Niobe C2 result gains weight, and that is written up.
  - If both are inconclusive without leaning: the test can't decide; say so.
- **Also reported:** the same readings for every ctrl_niobe 4f candidate (5), next to all 8 Niobe ones.
- **Secondary (descriptive, no pass/fail):** for all bright 3 km blocks on trustworthy ground (C3 − C1 residual
  > 2σ), the median of f = (C2 − C1)/(C3 − C1), at ctrl_niobe and at Niobe with 15 km around #3 and #4 left out.
  This shows what ordinary bright-in-C3 ground does in C2, with many more cases than two.

## Results
Step 4g ran unchanged on `ctrl_niobe`: 26 Cycle 2 orbits (2751–2776), 100% C2 cover, strip ramp 6.8 dB removed,
held-out alignment **99% within 600 m** (82% within 300 m). So the test is valid by the rule above.

### Primary: the two bright control survivors
| Patch | C3 − C1 | C2 − C1 | C2 − C3 | f | 4g reading |
|---|---|---|---|---|---|
| **ctrl_niobe #1** (bright, survives) | +1.89 | −0.42 ± 1.04 | −2.31 ± 1.43 (1.6σ) | −0.22 | inconclusive, **leans C1** |
| **ctrl_niobe #3** (bright, survives) | +0.93 | −0.40 ± 0.97 | −1.33 ± 1.21 (1.1σ) | −0.43 | inconclusive, **leans C1** |
| Niobe #3 (published) | +1.69 | +0.07 ± 0.43 | −1.61 ± 1.17 (1.4σ) | 0.04 | inconclusive, leans C1 |
| Niobe #4 (published) | +2.25 | +0.19 ± 0.60 | −2.06 ± 0.77 (2.7σ) | 0.08 | like C1 |

Both bright control survivors meet the "leans C1" rule (f < 0.3, C2 − C3 more than 1σ below zero). In C2 they have
lost the brightening they show in C3, just as the published Niobe patches have.

Other control candidates: #2 (bright, topography) like C3; #4 (bright, topography) leans C1 (−2.33 ± 1.33);
#5 (dark, survives) like C3.

### Secondary: all bright-in-C3 blocks (`tools/cycle2_blocks.py`)
| Place | 3 km blocks bright in C3 (> 2σ) | median f | share with f < 0.3 |
|---|---|---|---|
| ctrl_niobe | 559 | **−0.34** | 90% |
| Niobe, without 15 km around #3 and #4 | 199 | **0.14** | 65% |
| Kunapipi (for reference) | 183 | 0.20 | 58% |

(f = 0: C2 looks like C1. f = 1: C2 looks like C3.) Ordinary ground that is brighter in C3 than in C1 is, typically,
**not** brighter in C2. Over all blocks, C2 − C1 follows C3 − C1 with a slope of only 0.10–0.15.

## Verdict
1. **By the rule set in advance: "absent in Cycle 2" is what ordinary ground does.** It happens at both bright
   control survivors and at most bright-in-C3 blocks. The Niobe C2 result is therefore **not evidence for a change**.
   The README and the four-site summary are corrected.
2. Why this happens (two reasons, not separated here):
   - Selection: patches are picked for a large C3 − C1, part of which is chance or C3-only effects that C2 doesn't share.
   - Look direction: C2 looked from the east. Whatever makes ground brighter in C3 seen from the west at 25°
     mostly does not repeat from the east at 25°.
3. What is left on Niobe's side: #4's C2 − C3 gap is 2.7σ; the controls reach 1.6σ and 1.1σ (their errors are
   larger). That is a difference in measurement noise, not in behaviour: the central values are alike
   (−2.06 vs −2.31 and −1.33 dB).
4. The old logic in Step 4g's docstring ("an artefact has no reason to match either cycle") is wrong in practice:
   artefacts and noise match C1.

## Where the Sif/Niobe question now stands
Nothing in this project separates the published patches from false alarms: not survivor status, not strength,
not line strength, not Cycle 2. That does not show the published changes are wrong. It shows this kind of
C1-vs-C3 comparison, ours or the paper's, can't settle it alone.

## Limits
- One control site, two bright survivors. The block test adds numbers but uses 3 km squares, not flow-shaped patches.
- The C2 orbit range for the control was interpolated; the run confirmed 26 Cycle 2 orbits and full cover.
- Block test thresholds (3 km, 2σ) were fixed in the rules; no others were tried.
