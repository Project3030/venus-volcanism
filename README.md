# Is Venus erupting? Testing radar "changes" the honest way

A citizen-science project that compares NASA Magellan radar images of Venus taken about 16 months apart (1990 and 1992)
to look for new lava flows, and then tests how far such "changes" can be trusted.

![Sif Mons and Niobe Planitia: aligned 1990 and 1992 radar images and my corrected change map, with the change areas
published by Sulcanese et al. (2024) in cyan and my blind screener's candidates in orange](output/paper_mask_compare.png)
*Blind screener candidates (orange) against the published change areas (cyan) at Sif Mons (top) and Niobe Planitia (bottom).*

## What I found
- **The screener works on known cases.** Run blind, it re-found both surface changes published by Sulcanese et al.
  (2024), at Sif Mons and western Niobe Planitia, without being told where to look.
- **It also "finds" changes where there are none.** On control plains with no reported change, viewed at the same
  angles as Sif and Niobe, it flags suspects at about the same rate as the rest of those two sites. Five follow-up tests, each with pass/fail rules written down before measuring, could not tell the
  published patches apart from those false alarms.
- **Conclusion:** passing a cycle-to-cycle comparison is not, by itself, evidence of a change. Control ground and
  planted fake flows belong in any such claim. The methods note
  [`writeups/false_alarm_note.md`](writeups/false_alarm_note.md) is the best place to start.

## What this project shows
- **Raw planetary data:** Magellan orbit strips and mosaics from NASA's Planetary Data System, Arecibo radar maps and
  USGS topography (about 2.7 GB): georeferencing, alignment, speckle noise and viewing-angle effects.
- **Experimental design:** blind tests, matched control sites, planted fake flows to measure detection limits, and
  rules fixed before each measurement, including the ones that failed.
- **Honest reporting:** negative and invalid results are kept and explained, not dropped.
- **Tools:** Python (NumPy, SciPy, matplotlib). Built with an AI coding assistant (Claude). I chose the questions,
  designed the tests and controls, and judged the results.

## Project details
- `screener1_*` – `screener3_*`: global coverage, slope map and target ranking.
- `screener4a_*` – `screener4g_*`: per-volcano checks. Pick the volcano with `--target`, e.g.
  `python3 screener4a_fullres.py --target kunapipi`. Settings live in `targets/<name>.toml` (read by `target.py`).
- `stage*`: early exploratory scripts (July 2026), kept for history.
- `notes/`: dated lab-notebook entries (the rules written before each test, then the results) and paper reviews.
- `writeups/`: false-alarm methods note (`false_alarm_note.md/.pdf`, the current best summary of what the project
  shows), four-site summary (`four_targets_summary.md/.pdf`) and the October Kunapipi reports.
- `output/`: Steps 1–3 figures; `output/<target>/`: Step 4 figures and candidate tables.

`data/` is not in git (≈2.7 GB). The scripts download it from NASA PDS and USGS.

**Status (Nov 2026):** four targets done (see `writeups/four_targets_summary.pdf`, `notes/session_2026-11-08_niobe.md` and `notes/session_2026-11-09_cycle2_fix.md`).
Kunapipi Mons and Toci Tholus: no convincing change, with measured detection limits. Sif Mons and western Niobe
Planitia: the strongest bright survivors are the change areas published by Sulcanese et al. (2024), found without
being told where to look and checked against the authors' open change masks (`tools/paper_mask_compare.py`,
`output/paper_mask_compare.png`). Whether those changes are new lava or a viewing-angle effect is still open; at Niobe
the Cycle 2 check (Aug 1991, same angle as 1992, opposite side) shows the bright lines absent. A control test
(10 Nov 2026) found the same on ground with no reported change, so this is not evidence for a change
(`notes/session_2026-11-10_cycle2_control.md`).
The 1990 image was checked against the original orbit strips by its speckle pattern: at all four sites it is
Cycle 1 data (`tools/c1_source_check.py`, `notes/session_2026-11-09_c1_source_check.md`).

**False-alarm test (9 Nov 2026, corrected 1 Dec 2026):** the same pipeline on control plains with no reported
change also gives survivors. On the two controls viewed at the same angles as Sif and Niobe: 1.2 survivors per
10,000 km², against 1.3 at Sif and Niobe once the published patches are left out (2.1 with them). The four published
patches are stronger than every bright survivor in their matched control, but with one control per site and a
comparison made after the fact, that is not evidence either way. The counts also shift with the relief filter's
cutoffs, which are set separately at each place, so no single false-alarm rate is quoted. A survivor is a patch to
look at, not evidence of change. See `writeups/false_alarm_note.md` (Result 2 and Corrections) and
`notes/session_2026-11-09_controls.md`. (An earlier pooled figure, 2.2 vs 0.9, mixed viewing angles and is withdrawn.)
A line-strength measure was tested as an extra filter and failed its pre-set test, so it was not added
(`notes/session_2026-11-09_lineation.md`).
Two more ideas were tested on 14 Nov 2026 and also failed: orbit-strip brightness and a neighbourhood measure
(`notes/session_2026-11-14_false_alarm_cluster.md`). No tested filter separates false alarms from the published patches.

**Arecibo check (14 Nov 2026):** Earth-based radar maps from 1988 (before) and 2015/2017 (after) were tested at the
two published Sif patches with pre-set rules. The test was **invalid**: the maps could not be aligned well enough
(to each other or to Magellan) for patches 2-3 km in radius. A second version with one 6 km disk was valid but not sensitive enough
(75% of full-size fakes found; the rule needed 80%), so Arecibo cannot say either way. See `notes/session_2026-11-10_arecibo_scout.md`,
`notes/session_2026-11-14_arecibo_sif_test.md` and `notes/session_2026-11-14_arecibo_sif_wide.md`.

`tools/build_share.py` rebuilds the sharing zip in `share/` from the files tracked in git.
