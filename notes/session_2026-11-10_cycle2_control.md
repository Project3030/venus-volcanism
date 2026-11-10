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
