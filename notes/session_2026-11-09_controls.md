# Session 2026-11-09 — False-alarm test on control sites

## Why
Steps 4a–4f end with "survivors": patches that pass every filter. At Sif and Niobe the bright survivors are the
published change areas. But how many survivors does the method produce on ground where nobody has reported a change?
Without that number a survivor can't be weighed. This was blind spot #2 of the 2026-11-09 review.

## Rules fixed before running anything (written before the first control result existed)
**Sites** — `tools/control_sites.py`, which reads only the 0.1° coverage and slope maps (Steps 1, 2b) and the
volcano catalogue, never an image:
- one control per study site, at the same latitude (so the viewing angles are nearly the same);
- zone radius 100 km, box 170 km; box inside one stereo-topography swath, not overlapping a study box or another control;
- zone: Cycle 3 ≥ 80%, stereo topography ≥ 80%, flat trustworthy ground ≥ 40%;
- no catalogued volcano ≥ 20 km across centred in the zone;
- of the qualifying longitudes (0.25° steps), the one nearest the study site.

| Control | lat | lon °E | swath | degrees from its site |
|---|---|---|---|---|
| ctrl_kunapipi | −34.18 | 78.25 | swath2 | 8.1 |
| ctrl_niobe | 21.25 | 86.25 | swath3 | 5.2 |
| ctrl_sif | 21.78 | 347.75 | maxwella | 4.1 |
| ctrl_toci | 29.50 | 351.00 | maxwella | 4.3 |

**Settings** — exactly the code and thresholds used at the four sites (commit 26a8168). Incidence tables are copied
from the paired site and were checked against GEOM.TAB near each control (same within ~0.05°).

**What gets counted** (decided now):
1. Step 4e candidates ≥ 9 km² on trustworthy ground, and Step 4f verdicts, per site, bright and dark separately.
2. Survivors per 10,000 km² of usable ground (the Step 4e "usable 600 m pixels" × 0.36 km²).
3. The strongest bright survivor at each control (peak dB, peak σ, area), to set beside Sif #1/#2 and Niobe #3/#4.

**How it will be read:** "no reported change" is not proof of no change, but real change is rare enough that control
survivors are treated as false alarms. If controls give bright survivors as strong as the Sif/Niobe ones, then being
a "survivor" carries little weight on its own.

## Results
All four controls ran Steps 4a–4f without errors. Alignment on held-out points was as good as at the sites (99–100%).

| Place | usable km² | 4e candidates | bright survivors | dark survivors | survivors per 10,000 km² | strongest bright survivor |
|---|---|---|---|---|---|---|
| Kunapipi | 49,689 | 18 | 1 | 0 | 0.2 | +2.1 dB, 4.7σ, 19 km² |
| **ctrl_kunapipi** | 23,871 | 18 | 5 | 10 | 6.3 | +2.9 dB, 7.7σ, 43 km² |
| Sif | 39,227 | 6 | 3 | 3 | 1.5 | +2.8 dB, 8.6σ, 14 km² (published) |
| **ctrl_sif** | 28,353 | 7 | 1 | 2 | 1.1 | +1.3 dB, 4.3σ, 9 km² |
| Toci | 33,099 | 2 | 0 | 0 | 0 | – |
| **ctrl_toci** | 19,850 | 2 | 0 | 0 | 0 | – |
| Niobe | 14,098 | 8 | 2 | 3 | 3.5 | +3.2 dB, 8.3σ, 23 km² (published) |
| **ctrl_niobe** | 22,008 | 5 | 2 | 1 | 1.4 | +2.2 dB, 6.6σ, 13 km² |

Totals:
- Four study sites: 12 survivors (6 bright, 6 dark) on 136,100 km² → **0.9 per 10,000 km²** (bright only: 0.44).
- Four controls: 21 survivors (8 bright, 13 dark) on 94,100 km² → **2.2 per 10,000 km²** (bright only: 0.85).
- Controls without ctrl_kunapipi: 6 survivors on 70,200 km² → 0.85 per 10,000 km² (bright only: 0.43).

Bright survivors ranked by peak σ, all eight places together:

| σ | where | published? |
|---|---|---|
| 8.6 | Sif #1 | yes |
| 8.3 | Niobe #3 | yes |
| 7.7 | Niobe #4 | yes |
| 7.7 | **ctrl_kunapipi #2** (43 km²) | control |
| 7.2 | Sif #2 | yes |
| 6.6 | **ctrl_niobe #1** | control |
| 6.3 | **ctrl_kunapipi #3** | control |
| 5.4, 5.2, 4.8, 4.3, 3.8 | five more control survivors | control |
| 4.7, 4.5 | Kunapipi #11, Sif #5 | no |

## What the control survivors look like
- **ctrl_kunapipi** is crossed by bright linear belts (ridge or fracture belts). Its survivors cluster on them
  (77.3–77.8°E, and 33.45°S 78.5°E). The raw C3 − C1 map has red and blue streaks along the belts. In the chips the
  ground is bright and lineated in both cycles. This looks like relief too small for the 4f filter, seen from two
  angles, not a new feature. It is an impression from the chips, not a measurement.
- **ctrl_niobe** #1 and #3 sit among thin bright N–S lines (wrinkle ridges) that are sharper in C3 than in C1.
  That is the same look as the published Niobe change ("bright lines in C3, faint in C1"), at lower strength.
- **ctrl_sif** has three weak survivors (≤ 4.5σ). **ctrl_toci** has none, like Toci itself.

## Verdict
1. **The method gives false alarms on quiet plains at about the same rate as it gives survivors at the study sites**
   (0.85 vs 0.9 per 10,000 km², or 2.2 if the ridge-belt control is counted). So a "survivor" is not evidence of
   change. It is a patch worth looking at, nothing more.
2. **The published Sif and Niobe patches are at the top of the ranking, but not clear of it.** The best control
   survivor (7.7σ, 43 km²) ties Niobe #4 and beats Sif #2. Only Sif #1 and Niobe #3 are stronger than every control
   patch, by 0.6–0.9σ. With eight control survivors to compare against, that margin is not convincing.
3. *(Corrected the same day: measured line strength does not predict the false alarms, see
   `session_2026-11-09_lineation.md`. The clustering in one control stands; the cause is open.)*
   **Terrain decides the false-alarm rate.** One control with ridge belts produced 15 of the 21 control survivors.
   Fine-scale lineated ground changes its look between 45°/31° and 25°/16° in ways the slope model, the terrain
   classes and the 4f filter do not remove.
4. This agrees with the caution in the Niobe note: our screener and the paper's see the same signal, and that
   signal also turns up where no change has been reported. The screener alone can't tell new lava from old texture
   that shows better at the steeper Cycle 3 angle.

## Limits
- Four controls, 94,000 km². The rates are rough (21 events, 15 from one place).
- "Control" means nobody has reported change there, not that none happened.
- Controls were restricted to ≥ 80% C3 cover; Niobe itself has 52%. Usable areas differ, hence rates per area.
- Thresholds in 4f are set per place from that place's own fake-patch test, so they differ a little between places.

## Next
1. Add a "lineated ground" measure (e.g. local line density) and test whether it predicts control survivors. If it
   does, it becomes a seventh filter, and Sif/Niobe can be re-scored with it.
2. More controls (10–20) for a real rate, including some chosen to be belt-free.
3. Cycle 2 at ctrl_kunapipi and ctrl_niobe: do the control survivors also read "C2 like C1", as Niobe #4 does?
   If yes, that reading is not evidence for change either.
