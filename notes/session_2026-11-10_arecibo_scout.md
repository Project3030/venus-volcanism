# Session 2026-11-10 — Scouting the Arecibo Earth-based radar maps

## Why
Magellan compared images taken at different angles, and nothing in this project can separate the published Sif/Niobe
patches from false alarms. Arecibo (a radio telescope in Puerto Rico) imaged Venus by radar from Earth in 1988, 2012,
2015, 2017 and 2020. Venus shows Earth almost the same face at every close approach, so the viewing angle repeats
far better than between Magellan cycles, and the time span is 32 years instead of 2.

## What exists (all free, NASA PDS Geosciences Node)
- Calibrated multi-look maps (PDS4): https://pds-geosciences.wustl.edu/venus/urn-nasa-pds-venus_radar_level2/
  - 5 years x 3 files (OCP, SCP, incidence angle), **northern hemisphere view only**. Southern release "at a later date"
    (page unchanged since Aug 2021).
  - 32-bit float, 20,000 x 12,000 pixels, 960 MB each, sinusoidal projection centred on 335°E, **1 km per pixel**.
  - Covers 254°E–37°E, 25°S–81°N. Kept only where incidence is 15–76° and > 450 km from the "Doppler equator".
  - Units: echo power relative to noise (not calibrated brightness). User guide gives per-year offsets (dB, relative to
    2017): 1988 +4.2, 2012 +2.6, 2015 +1.6, 2020 +4.7.
- Raw single looks (PDS3, delay-Doppler): https://pds-geosciences.wustl.edu/missions/venus_radar/venus_radar_delay_doppler.htm
- Paper: Campbell & Campbell 2022, Planetary Science Journal 3, 55, doi:10.3847/PSJ/ac4f43. Not read yet (only the
  abstract and the PDS user guide).
- OCP = echo with the expected (mirror-like) polarisation; SCP = the "wrong" polarisation, strong on rough ground such
  as fresh lava. SCP/OCP ratio (CPR) is a roughness measure Magellan did not have.

## Our sites
Incidence angle at each site (from the sub-radar points in the user guide):

| Site | 1988 | 2012 | 2015 | 2017 | 2020 | In the maps? |
|---|---|---|---|---|---|---|
| Sif Mons | 26.7° | 32.3° | 25.3° | 32.3° | 29.3° | yes, 100% of a 220 km box, every year |
| Sif control | 24.3° | 29.9° | 22.0° | 31.5° | 27.3° | yes |
| Toci Tholus | 34.5° | 40.2° | 32.1° | 40.6° | 37.4° | yes, 100% |
| Toci control | 32.3° | 37.9° | 29.2° | 39.7° | 35.5° | yes |
| Niobe (91.5°E) | 115° | 120° | 116° | 110° | 115° | **no — far side** |
| Kunapipi (86°E, 34°S) | 109° | 110° | 117° | 95° | 106° | **no — far side** |

Small windows were downloaded with HTTP range requests (no need for the 960 MB files): `tools/arecibo_fetch.py`
→ `data/arecibo/scout_chips.npz`; `tools/arecibo_plot.py` → `output/arecibo_scout.png`.

Median signal-to-noise (OCP, 220 km box): Sif 7.5 / 6.2 / 12.5 / 8.2 / 5.8 dB (1988…2020); Toci 2.1 / 3.0 / 6.0 / 2.4 / 2.1 dB.

## First look (by eye, not a test)
- The data are real and usable at Sif: the summit, the dark collar and the radial flows show in every year.
- **The years do not look alike.** 2012 is smeared (the guide says resolution is ~2x worse). 2017 looks sharper and
  has different contrast. Toci Tholus is a clear ring in 2017, a blob in 1988 and 2015, and nearly invisible in 2012
  and 2020. So "same geometry every time" is only roughly true:
  - incidence differs by up to 7° between years (25–32° at Sif), much less than Magellan's 19–24°, but not zero;
  - the look direction changes with the sub-radar point;
  - echoes from the southern hemisphere fold onto the northern map (north–south ambiguity) and differ by year;
  - registration to the Magellan grid can be off by ~10 km and differs between years;
  - 2020 was taken at half power with a damaged dish.
- The published Sif change is ~30 km², i.e. ~30 pixels of 1–2 km resolution. It sits on the dark collar west of the
  summit. A change that size is at the edge of what these maps can show.

## Verdict
- Worth one careful test at **Sif only**. Niobe and Kunapipi can never be seen from Earth at this resolution.
- The honest question Arecibo can answer: "Is the 1992 Magellan bright patch at Sif present in 1988 (before) and in
  2012–2020 (after)?" If it is equally bright in 1988, it was not new in 1992. 1988 is before Magellan Cycle 1, which
  makes this a real before/after test.
- Not yet known: whether 30 km² is detectable against the year-to-year differences. That needs the same control
  discipline as before (rules first, control ground, fake patches).

## Next (if continued)
1. Read Campbell & Campbell 2022 for what they say about change detection limits.
2. Pre-register: co-register the five years to each other (and to Magellan) around Sif; measure patch-vs-ring contrast
   for the published patches and for matched control patches in each year; inject fakes to get a detection limit.
3. Also look at SCP and the SCP/OCP ratio, which are less sensitive to angle.
