# Rules for comparing Shukrayaan-1 (VSAR) radar images with Magellan — fixed before any data

**Written 21 November 2026, before launch (planned 29 March 2028).** The git commit that adds this file is the
time stamp. Nothing below may be changed after VSAR data for the place in question have been looked at. Changes
made before that go in the amendment log at the end, with the date and the reason.

## Why fix the rules now
Every Magellan test in this project taught the same lesson: a cycle-to-cycle comparison finds "changes" on quiet
ground, and explanations made up after looking at the images usually fail when measured (see
`writeups/false_alarm_note.md`). VSAR (S-band like Magellan, ~30 m, proposed incidence ~35°) is the best chance in
the next decade to test the published Sif Mons and Niobe Planitia changes. Fixing the targets, controls,
measures and pass/fail rules three years before the data exist removes any chance of choosing them to fit.

## 1. What is fixed by script (`tools/vsar_prereg_targets.py`, outputs in `output/vsar_prereg/`)
- **Tier 1 sites** (`tier1_sites.csv`): Sif Mons and Niobe Planitia (published changes), Kunapipi Mons and Toci
  Tholus (no convincing change in our screen), the four Magellan-era control plains, and the patches under test:
  Sif P1 (14.4 km²), P2 (27.0 km²), the Sif mask centroid; Niobe P3 (23 km²), P4 (38 km²), the Niobe mask centroid.
- **Ranked controls** (`controls_ranked.csv`): for each tier-1 site and each Magellan cycle/look side that imaged it,
  20 control centres in a fixed order. Rule: same latitude as the site (then ±1°, ±2°, ±3° only if needed),
  Magellan incidence within ±1.5° of the site's, nearest in longitude first, at least 100 km from any catalogued
  volcano ≥ 20 km or any named mons, corona, patera, tholus or fluctus, and not overlapping any other site or control.
- **Screening zones** (`screening_zones.csv`): 23 zones of 100 km radius, every 30° of longitude, in the two belts
  where Magellan looked left at 35 ± 2° (about 45°N and 27°S).
- **VSAR's own named targets** (`vsar_named_targets.csv`): exploratory only (section 5, T4).

## 2. Geometry classes (decided per comparison when the data arrive)
A comparison pairs one VSAR image with one Magellan cycle at the same place.
- **Matched:** incidence differs by ≤ 2° and both look from the same side.
- **Near:** 2–5° apart, same side.
- **Mixed:** more than 5° apart, or opposite sides.

Only **matched** comparisons can support a claim of change. **Near** and **mixed** are reported as context.
The Magellan cycle used at a site is the one with the smallest incidence difference from VSAR on the same side.
If VSAR looks right-handed (east-facing), every comparison with Magellan Cycles 1 and 3 is **mixed**, and that is
stated at the top of every result.

## 3. Data and processing
- **Polarisation:** VSAR HH (Magellan's). If HH is not delivered, VV is used and every result is marked
  exploratory. Hybrid/compact-pol products are not converted to HH.
- **Units:** both images in σ⁰ (dB). Magellan DN → dB as in the screener: dB = (DN − 1)/5 − 20.
- **Resolution:** VSAR is averaged in power to Magellan's pixel grid (75 m) and then smoothed to Magellan's range
  resolution at that place (from GEOM.TAB), so both images have the same detail and comparable grain.
- **Alignment:** tie points by cross-correlation, fitted on half the tiles and tested on the other half.
  **Valid only if ≥ 90% of held-out tiles fall within 250 m.** If not, the comparison is invalid. One change of
  alignment method is allowed, written down before re-running (as in the Arecibo test); after that it stays invalid.
- **Pipeline:** the existing screener Steps 4b–4f, with thresholds set from each place's own fake patches as now.
  Code changes needed to read VSAR files are allowed; changes to thresholds or filters are not.

## 4. Fake patches (detection limit)
At every tested place, fake patches are planted in the VSAR image on control ground: disks of the patch's area,
at the patch's measured Magellan amplitude (Sif P1 2.8 dB, P2 2.35 dB; Niobe P3 3.2 dB, P4 3.0 dB) and at half of it,
with placement error drawn from the measured alignment residuals.
**A test is "sensitive" only if ≥ 80% of full-amplitude fakes are found.** Otherwise the result is "cannot say".

## 5. Tests

### T1 — the published Sif and Niobe patches (primary)
The two hypotheses make different predictions only in a post-1992 image taken **at the Cycle 1 angle**:

| Comparison | "New lava, 1990–92" predicts | "Same ground, angle effect" predicts |
|---|---|---|
| post-1992 image at the **C1 angle** vs C1 (1990) | patch brighter than controls | no difference |
| post-1992 image at the **C3 angle** vs C3 (1992) | no difference | no difference |

So:
- **T1-decisive:** needs a VSAR image at Sif within ±3° of 44.5° (Niobe 44.4°), looking left *[±2°: see amendment A1]*. If one exists, it is
  compared with C1. **Statistic:** disk-minus-ring contrast change (disk = the mask-centroid disk of the published
  area; ring 2–8 km outside it), against the same statistic on all disks within the first 4 imaged ranked controls
  for C1. **Threshold:** 99.5th percentile of control disks (two primary tests, Sif and Niobe, so 1% split in two).
  - Sensitive and above threshold → **supports a real, lasting change** *[since 1990; date limits in A2]*. Then check P1/P2 (P3/P4) separately and
    look for an artefact (strip edges, data gaps) before saying more.
  - Sensitive and below → **no lasting change of the published size and brightness.**
  - Not sensitive → cannot say.
- **T1-consistency:** VSAR vs C3 at the nearest angle (Sif 31.1°, Niobe 25.2°). Both hypotheses predict no
  difference, so this checks the method and catches any change after 1992. It cannot decide between them, and the
  write-up must say so.
- A VSAR image at ~35° compared with C1 (Sif 44.5°) is **mixed**: reported, never used for a verdict.

### T2 — no-change sites (method check)
Kunapipi and Toci, with their ranked controls, run through the screener against their best-matched cycle.
Survivors per 10,000 km² at each site vs its controls. Expectation: the same rate. If a no-change site gives a
survivor stronger than every control survivor, that is reported as a false alarm of the method unless T3's rule
for a candidate change is also met.

### T3 — screening zones (where a new change could be credibly found)
In each matched screening zone the screener runs VSAR vs Magellan. A survivor is a **candidate change** only if all
of these hold:
1. the comparison is matched;
2. its peak σ exceeds the 99th percentile of the peak σ of all survivors in all other zones and controls;
3. a second VSAR image from a different orbit shows the same patch (if no second image exists, it stays "candidate").
Every zone's survivor count is reported, including zeros. The pooled survivor rate across zones is the VSAR-era
false-alarm rate.

### T4 — VSAR's named targets (exploratory)
Run and reported with their geometry class. No claim of change from T4 alone; anything interesting becomes a
new pre-registered test before it is examined further.

## 6. What would void or weaken the plan
- VSAR looks east (right): all C1/C3 comparisons become mixed; T1-decisive impossible.
- VSAR's incidence is far from 35°: re-run `tools/magellan_35deg_map.py --angle <value>` and `tools/vsar_prereg_targets.py`
  **before** looking at images; the new zones replace the old ones (log it below).
- No HH: everything exploratory.
- VSAR does not image a site: that site is dropped, not replaced.
- Fewer than 4 ranked controls imaged for a site: use as many as exist and say so; with none, the test is not run.

## 7. Limits known now
- Magellan geometry is the mission's prediction at swath centre, not measured per pixel.
- 35° is VSAR's proposed angle; look direction and steering range are not published.
- Even a matched comparison spans ~38 years: surface weathering could change brightness slowly everywhere.
  Controls absorb a uniform change but not one that depends on rock type.
- The published patch amplitudes are Magellan peak values, so full-amplitude fakes are optimistic.

## 8. The observation that would decide Sif and Niobe
A left-looking VSAR image of Sif Mons (21.7°N, 351.3°E) at about 44.5° incidence, and of western Niobe Planitia
(21.3°N, 91.5°E) at about 44.4°. If VSAR can be pointed that way, those two images are worth more to this
question than any amount of 35° data. Worth raising with the VSAR team or through VEXAG, by KT, if KT wishes.

## Amendment log
The original wording above is kept; where an amendment differs, the amendment applies.

**A1 — 1 December 2026: the decisive test needs ±2°, not ±3°.** Before launch; no VSAR data exist.
- *Reason:* section 2 says only matched comparisons (≤ 2°, same side) can support a claim of change, but T1-decisive
  allowed ±3°. The two rules contradict each other.
- *Rule:* T1-decisive needs a left-looking VSAR image within ±2° of the Cycle 1 angle (Sif 44.5°, so 42.5–46.5°;
  Niobe 44.4°, so 42.4–46.4°). An image more than 2° and up to 5° away is **near**: reported, no verdict. The stricter
  number was chosen because it can only make a claim harder to reach.

**A2 — 1 December 2026: a difference from 1990 does not date the change.** Before launch; no VSAR data exist.
- *Reason:* T1 treated "different from Cycle 1" as if it meant "new lava in 1990–92". A change at any time between
  1990 and the VSAR image would look the same. The published claim is specifically 1990–92.
- *Rule:* a sensitive, above-threshold T1-decisive result is reported as "a real, lasting change since 1990". It is
  also called **consistent with the published 1990–92 change** only if T1-consistency at that site (VSAR vs C3) is
  matched (≤ 2°), valid and sensitive, and shows no change: the same disk statistic, two-sided, inside the 0.5th–99.5th
  percentile of the first 4 imaged ranked controls for C3.
  - VSAR vs C3 outside that range → part or all of the change may be after 1992; the date is not determined.
  - VSAR vs C3 missing, not matched, invalid or not sensitive → the date is not determined.
- *Also:* a below-threshold result says no such change **is visible now**. It does not prove that none happened in
  1990–92, because weathering or later burial over ~38 years could have erased the contrast. Write-ups must say so.
- *Consequence for section 8:* a Cycle 1-angle image decides between "lasting change since 1990" and "angle effect". Dating
  the change also needs an image near the Cycle 3 angle (Sif 31.1°, Niobe 25.2°). At VSAR's proposed 35° Sif is
  3.9° off and Niobe 9.8° off, so neither would be matched.
