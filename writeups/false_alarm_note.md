# How often does a Magellan cycle comparison "find" a change on quiet ground?

*A methods note from a citizen-science project, 14 November 2026, corrected 1 December 2026 (see Corrections).
Written with AI assistance (Claude); every number
comes from scripts and session notes in the project repository. Not peer reviewed.*

## Summary

- We built a screener that compares Magellan radar images from Cycle 1 (1990–91) and Cycle 3 (1992) and looks for
  patches that got brighter or darker. Run blind, it re-found both surface changes published by Sulcanese et al.
  (2024) at Sif Mons and western Niobe Planitia.
- We then ran the same screener, unchanged, on four control plains where nobody has reported a change. **It found
  patches that pass every filter there too.** Sif and Niobe together give 2.1 survivors per 10,000 km²; their two
  angle-matched controls give 1.2. Without the four published patches, Sif and Niobe give 1.3.
- **All four published patches are stronger than every bright survivor in their own matched control** (Sif 8.6σ and
  7.2σ against 4.3σ; Niobe 8.3σ and 7.7σ against 6.6σ). With one control per site, and a comparison made after the
  results were known, this is not evidence that the changes are real.
- The counts depend strongly on the last filter's cutoffs, which are recalculated at each place (see Result 2).
- We tested five ways to tell the published patches from the control false alarms, each with pass/fail rules written
  down before the measurement. **None works**: three image filters failed, a Cycle 2 check behaves the same on
  control ground, and Earth-based Arecibo radar is not sensitive enough.
- This does not show the published changes are wrong. It shows that passing a cycle-to-cycle comparison is not, by
  itself, evidence of change, and that control ground and planted fake patches should be part of any such claim.

## Why this matters

Magellan imaged most of Venus more than once, but rarely from the same angle. Cycle 3 was flown at a steeper
viewing angle on purpose, to build stereo topography. At our sites the angle between the radar beam and the vertical
(the incidence angle) drops between the two cycles by about 19° (Niobe), 14° (Kunapipi), 13° (Sif) and
9° (Toci). Radar brightness depends strongly on that angle, and
differently for different kinds of ground. So a brightness difference between cycles has two possible causes: the
ground changed, or the same ground looks different from a different angle.

Sulcanese et al. (2024, *Nature Astronomy*) reported new lava flows at two sites from such a comparison. A 2026
critique (Bhiravarasu et al.) argued the differences are viewing effects. Our question is narrower and can be
measured: **if you run one fixed search over ground with no reported change, how often does it return something
that looks like the published detections?**

## The screener in brief

Each site is a circle of 100–150 km radius. The steps are the same everywhere:

1. Use only flat ground (slope under 1–2°) with stereo topography and clean Cycle 3 data.
2. Align the two images. Height shifts features sideways by an amount that depends on viewing angle, so each image is
   corrected with the stereo topography. Checked on held-out points: 99–100% within 600 m.
3. Remove the average effect of slope facing the radar, and the average brightness difference for each of 15 terrain
   classes (grouped by brightness and roughness).
4. Flag connected patches of at least 9 km² that differ by more than 3σ at 3 km scale, where σ is the site's own
   noise (0.2–0.45 dB).
5. Reject patches that look like small-scale relief (an east–west bright/dark pair, the same shape in both
   cycles, or a sharp edge). Shape and edge are scored as percentiles of the place's own ground. Each cutoff is the
   98th percentile of that score among planted fake patches, so most fakes are kept (94% at Niobe).

A patch that passes all of this is a **survivor**. Planted fake patches of ±3 dB are recovered 80–100% of the time, depending on the site.

## Result 1: it re-finds the published changes

At Sif Mons and Niobe Planitia the screener was run without the published locations. The authors' open change masks
were opened only afterwards.

- **Sif:** our two strongest bright survivors touch the published mask and cover 68% of it.
- **Niobe:** our only two bright survivors match the two largest pieces of the mask. Their centres are 0.2 and 0.4 km
  from the nearest mask pixel, less than the patches' own radius (about 3 km). They cover 31% of the mask.

So the screener sees the same signal the paper saw. It says nothing yet about what the signal is.

## Result 2: quiet ground gives survivors too

Four control zones were chosen by a script that never looks at an image: one per study site, at the same latitude
(so the viewing angles match), 4–8° of longitude away, with no catalogued volcano over 20 km across, and with good
data coverage. The rules for choosing them, and for what would be counted, were committed before the first control
was run. The screener code and thresholds were frozen.

| | Usable ground | Survivors | Bright survivors | Survivors per 10,000 km² |
|---|---|---|---|---|
| Four study sites | 136,100 km² | 12 | 6 | 0.9 |
| Four control zones | 94,100 km² | 21 | 8 | 2.2 |
| Controls without the busiest one | 70,200 km² | 6 | 3 | 0.85 |

Most of the gap in that table comes from one zone, the Kunapipi control, which gave 15 of the 21 survivors. It was
viewed at Kunapipi's angles (31° then 16°), so it is not a matched control for Sif or Niobe. The matched comparison is:

| | Angles, Cycle 1 / Cycle 3 | Usable ground | Survivors | Bright survivors, peak σ |
|---|---|---|---|---|
| Sif | 44.5° / 31° | 39,200 km² | 6 | 8.6 and 7.2 (published), 4.5 |
| Sif control | same | 28,400 km² | 3 | 4.3 |
| Niobe | 44.6° / 25° | 14,100 km² | 5 | 8.3 and 7.7 (published) |
| Niobe control | same | 22,000 km² | 3 | 6.6, 5.2 |

Per 10,000 km²: Sif and Niobe 2.1 (11 survivors), their two controls 1.2 (6), Sif and Niobe without the published
patches 1.3 (7). Area does not add a clear separation: the published patches are 14, 27, 23 and 38 km²; the
matched control ones are 9, 13 and 14 km².

![Bright survivors by place. At Sif and Niobe the published patches are stronger than every bright survivor in the matched control. The strongest control patch overall is in the Kunapipi control, at different viewing angles.](false_alarm_note.png)

An earlier version of this note said that a control patch "ties" a published one. That patch (7.7σ, 43 km²) is in the
Kunapipi control, so the comparison mixed viewing angles.

**The counts also depend on the filter cutoffs.** The relief filter sets its cutoffs separately at each place. Kunapipi
and its control both started with 18 candidates; their own cutoffs left 1 and 15. Applying one place's cutoffs
(rounded as in the session notes) to all eight places gives, per 10,000 km²:

| Cutoffs from | Study sites | Controls | Controls without the Kunapipi one | Published patches kept |
|---|---|---|---|---|
| Kunapipi | 0.2 | 1.6 | 0.6 | 0 of 4 |
| Toci | 0.7 | 2.0 | 0.7 | 1 of 4 |
| Sif | 1.6 | 2.6 | 0.9 | 4 of 4 |
| Niobe | 1.8 | 2.8 | 1.1 | 4 of 4 |

With the Kunapipi control included, the controls are higher under every set. Without it, they are higher under one
set, about equal under one and lower under two. So we quote no single false-alarm rate. Neither the matched comparison
nor this check was planned in advance; both are descriptive (`tools/matched_controls_check.py`).

False alarms are also not spread evenly: 9 of the 15 survivors in the Kunapipi control sit in an area about 60 km
across. Why is an open question.

## Result 3: five attempts to separate them, none successful

Each test had its measure, threshold and pass rule committed to the repository before it was run.

| Test | Idea | Outcome |
|---|---|---|
| Line strength | False alarms sit on ground with fine bright lines (ridges, fractures) | **Failed.** Separation score (AUC) 0.59 against a bar of 0.75. A threshold would remove 1 of 21 false alarms. |
| Orbit-strip brightness | False alarms come from uneven brightness between orbit strips | **Rejected.** Strip effect under the clustered false alarms is about 0.1 dB; the patches are 1.7–3 dB. |
| Neighbourhood | A false alarm is a peak inside a larger region that changed the same way | **Failed.** AUC 0.31; flagged 0 of 21. |
| Cycle 2 (1991) | Cycle 2 has nearly the Cycle 3 angle. A feature absent in Cycle 2 but present in Cycle 3 appeared between them | **Not evidence.** Published Niobe patches read "like Cycle 1", but so do both bright control survivors. Of all ordinary 3 km blocks brighter in Cycle 3, 90% (control) and 65% (Niobe, away from the patches) read the same way. |
| Arecibo radar, 1988 vs 2015/2017 | Earth-based radar saw Sif before and long after the claimed eruption | **Cannot say.** With small disks the maps could not be aligned well enough (test invalid). With one 6 km disk the test was valid but found only 75% of full-size planted changes (bar 80%). Measured change at the site: +0.24 dB, against a threshold of +0.54 dB. |

Two things about the Cycle 2 test are worth spelling out, because it is an attractive argument:

- **Selection.** Patches are chosen because Cycle 3 minus Cycle 1 is unusually large. Part of that is noise, so any
  third image of the same patch will look more ordinary.
- **Look direction.** Cycle 2 looks from the east; Cycles 1 and 3 look from the west. Thin ridges can show from one
  side only.

Either effect makes "absent in Cycle 2" the expected reading for an artefact as well as for a new flow.

## What we think causes the false alarms

We do not have a tested answer. The clustered false alarms follow terrain bands several km wide whose brightness
changes with angle differently from the ground around them. Correcting the average behaviour of 15 terrain classes
over a whole zone leaves such local units behind. This is a description from maps, not a measurement, and two
earlier descriptions of ours made the same way (lined ground, strip brightness) did not survive testing.

## What this does and does not show

It does show:
- A blind, filtered Cycle 1 against Cycle 3 search returns convincing-looking patches on ground with no reported
  change.
- Agreement between two independent searches (ours and the published one) shows they see the same signal, not that
  the signal is a surface change.
- The Cycle 2 argument needs a control before it can carry weight.

It does not show:
- That the Sif and Niobe changes are not real. Nothing here rules out new lava at either site.
- A reliable false-alarm rate. There are four controls and 21 events, 15 from one zone, and only 6 in the two
  controls matched to Sif and Niobe. The count also moves with the filter cutoffs.
- That controls are truly unchanged. "No reported change" is the best label available.

## Suggestions for anyone comparing radar cycles

These apply to Magellan re-analysis now and to repeat-pass imaging by VERITAS and EnVision later.

1. **Run the search on control ground** chosen by a rule that does not look at the images, at matched viewing
   geometry, and report survivors per unit area next to the detections.
2. **Plant fake patches** to measure what size and brightness of change the search would find, and report that
   limit with every "no change" statement.
3. **Write the pass/fail rule before the measurement.** Three of our own by-eye explanations failed once measured.
4. **Give every supporting argument its own control.** Our Cycle 2 check looked like support until it was run on
   quiet ground.
5. **Same-angle repeats matter most.** Much of the difficulty here comes from comparing images taken 9–19° apart in angle.

## Limits of this note

- One screener with one set of design choices. A different search may have a different false-alarm rate.
- The published patches were matched using our survivors and the authors' masks; we did not re-run the authors'
  method on the controls.
- The Arecibo papers were read partly through automated summaries.
- Thresholds in the relief filter are set per zone from that zone's own fake-patch test, and they differ a
  lot: the shape cutoff runs from the 77th percentile (Kunapipi) to the 99th (Niobe). Survivor counts at different
  places are therefore not strictly comparable.
- The failed filter tests in Result 3 scored all 21 control survivors together, 15 of them from the Kunapipi control.
  They were not repeated on matched controls alone, where 6 survivors would be too few.
- The author is a novice working with AI tools. Errors are likely; the code and notes are there to be checked.

## Corrections (1 December 2026)

Found while checking an outside review (by another AI model, from a summary only) against the code and tables. No
screener code, filter or result file was changed.

- The headline "2.2 against 0.9 per 10,000 km²" pooled controls seen at different angles. Matched figures now lead.
- "The strongest control patch ties the second-strongest published one" compared patches across viewing angles. Withdrawn.
- "Terrain decides the rate" was not tested. Withdrawn.
- The angle drop was given as 15° or more at our sites. That is true only of Niobe.
- The relief filter's cutoffs were described wrongly, and as differing "slightly". They differ a lot.
- The Niobe overlap (31%) is now stated.

## Where things are

- Session notes with the rules and results: `notes/session_2026-11-09_controls.md`,
  `session_2026-11-09_lineation.md`, `session_2026-11-10_cycle2_control.md`, `session_2026-11-14_arecibo_sif_test.md`,
  `session_2026-11-14_arecibo_sif_wide.md`, `session_2026-11-14_false_alarm_cluster.md`.
- Screener: `screener4a` to `screener4g`; control selection: `tools/control_sites.py`.
- Data: NASA PDS Magellan F-MIDR/F-BIDR and USGS stereo topography (free); Arecibo maps from the PDS Geosciences Node.

## References

- Sulcanese, D., Mitri, G., & Mastrogiuseppe, M. (2024). Evidence of ongoing volcanic activity on Venus revealed by
  Magellan radar. *Nature Astronomy*. Change masks: Zenodo record 10875314.
- Bhiravarasu et al. (2026), critique of the above, and Gao et al. (2026), *JGR Planets* 131(9), e2026JE009994.
- Campbell, B. A., & Campbell, D. B. (2022). Arecibo radar maps of Venus from 1988 to 2020. *Planetary Science
  Journal* 3, 55.
- Nolan, M. C., Carter, L. M., & Rivera-Valentín, E. G. (2026). Planetary radar at the Arecibo Observatory.
  *Reviews of Modern Physics* 98, 011003.
