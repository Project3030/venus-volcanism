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

## Reading (added later the same day)
How it was read: Campbell & Campbell 2022 (PSJ 3, 55) and Nolan, Carter & Rivera-Valentín 2026 (Rev. Mod. Phys. 98,
011003; arXiv:2604.00332) through an automated page summary, not line by line. The 2012 LPSC abstract (Campbell et al.,
#2027) was read directly. Check the originals before quoting any number below.

**Campbell & Campbell 2022**
- Reports no change search and no change result. Its conclusion only mentions "the possibility of detecting
  large-scale surface changes". No size limit is given.
- Registration: each year's looks are warped with up to 60 hand-picked tie points and a second-order polynomial, and
  the paper says this does not match consistently over large areas. No accuracy in km is given.
- Noise floor about −15 dB (2015, 35–45° incidence) versus −20 to −25 dB for Magellan. Dark plains are near the noise.
- Speckle falls as 1/sqrt(looks): 25–42 looks per year in the north.
- Calibration offsets differ slightly from the PDS guide (1988 +4.4, 2012 +3.4, 2015 +1.7, 2020 +4.8 dB vs 2017).
  2015 OCP against Magellan gives a slope of 1.08 where signal-to-noise > 3.
- Folded echoes from the other hemisphere move from look to look, so they blur but never vanish.
- Sif Mons is not discussed.

**Nolan et al. 2026 (review)**
- States that comparing 2017 with 1988 showed no apparent surface change of 10 km² or larger.
- Its caveats: 1988 has lower signal-to-noise, the viewing geometry differs, and the north–south ambiguity makes small
  brightness changes inconclusive. Smaller changes "like those reported from Magellan" remain possible.
- No detection limit in dB and no control test are described in what was read.

**Campbell et al. 2012 (LPSC abstract)**
- Sif and Gula Montes were named as prime targets, "well imaged" in both 1988 and 2012.
- The scale they expected to see easily was ~100 km² (Pu'u O'o covered 117 km² in 24 years).

## What this changes
- 1988 is before the claimed Sif event (1990–92) and 2017 is after. The published Sif change is ~29 km² in total, in
  pieces; our two matching patches hold ~8 and ~12 km² of it. The professionals' by-eye search reported nothing
  ≥ 10 km². That is mild evidence against a large, radar-bright new flow at Sif, **but not a test**: no stated dB
  limit, no fakes, and a flow could be bright at Magellan's 21° C3 angle and unremarkable at Arecibo's 25–32°.
- So the gap a citizen project could fill is a **measured detection limit at Sif**: inject fake patches of the
  published size and brightness into the Arecibo maps and ask how often a 1988-vs-later comparison finds them. If the
  limit is well below the published change, the Arecibo null becomes meaningful; if not, Arecibo cannot say.
- Registration must be redone locally (tie points around Sif only); the archive's large-area warp is not good enough.
- Dark-collar ground at Sif is close to the noise floor in 1988 and 2020; 2015 and 2017 are the best "after" years.
