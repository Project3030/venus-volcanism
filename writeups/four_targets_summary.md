# Four Venus sites, two radar snapshots: what changed between 1990 and 1992?

*A citizen-science project summary, November 2026 (updated 9 November with Niobe Planitia and a fixed Cycle 2 check).
Plain-language version, with the key numbers at the end. Scripts, session notes and all figures are in the project
folder (`venus-volcanism/`).*

> **Read this first (December 2026).** A later false-alarm test changes how to read this summary. The same screener, run
> unchanged on four control plains where nobody has reported a change, finds suspects that pass every filter there
> too: on the controls matched to Sif Mons and Niobe Planitia, at about the same rate as on the rest of those two sites. So the "blind successes" below show that the screener can
> find the published change areas, but passing the screener is not, by itself, evidence of a change. None of five
> follow-up tests could tell the published patches apart from the control false alarms. The current best summary of
> what this project shows is the methods note, `false_alarm_note.md` (or `.pdf`), in this folder.

## The short version

We compared NASA Magellan radar pictures of four places on Venus, taken about 16 months apart, looking for new lava flows.

- **Sif Mons:** our search found one strong change on the volcano's western flank. A 2024 scientific paper reported a new lava flow at Sif, and **it's the same place.** Our search found it without being told where to look.
- **Niobe Planitia:** the paper's second site, a lava plain. We ran the same blind test, and **the only two "brighter" suspects that passed every filter are the paper's two largest change areas**, 0.2–0.4 km away. Two blind successes show the method sees what the paper saw. Later control tests (see the updates below) show the same kind of suspect also turns up on quiet ground.
- **Kunapipi Mons:** no convincing change.
- **Toci Tholus:** no change, and this is our most sensitive search. A new flow the size of a small town, noticeably brighter or darker, would have been found about 96–100% of the time.

One question stays open: are the changes at Sif and Niobe **new lava**, or **old features that only show up at the 1992 viewing angle**? A middle pass from August 1991 points toward new lava at Niobe, but doesn't settle it (see below).

![Top: the change maps after all corrections (red = brighter in 1992, blue = darker; dashed circle = study zone; black circles = suspects that passed every filter). Bottom left: how often planted fake flows were found. Bottom right: how much random "static" is left after the corrections; lower is better.](four_targets_summary.png)

## The idea

Venus is hidden under thick clouds, so we can't photograph its surface. But between 1990 and 1992, NASA's **Magellan** spacecraft mapped it with **radar**, which sees through clouds. Rough ground, like a fresh, jagged lava flow, sends back a strong echo and looks **bright**. Smooth ground looks **dark**.

Magellan mapped most places more than once. If a volcano erupted in between, a new bright or dark patch should appear in the later picture. We compared **Cycle 1** (late 1990) with **Cycle 3** (1992) at three volcanoes our earlier screening ranked as good places to look, plus Niobe Planitia as a second test against the published result.

## Why this is harder than it sounds

The two cycles didn't look at the ground the same way. In Cycle 3, Magellan deliberately looked from a **steeper angle**, to measure heights the way two eyes give depth. That changes how slopes, rough ground and smooth ground look, so a lot of "changes" are just the camera angle. Before trusting any change, we did six things at every site:

1. **Kept only flat ground**, using a 3-D height map made from these same radar images. Slopes play tricks; flat ground doesn't.
2. **Threw out grainy, noisy stretches** of the 1992 data.
3. **Lined the two pictures up.** Raised ground appears shifted in the steeper view, by 2–4 km. We measured and removed the shift, and found it isn't one number: each group of 1992 orbits has its own small offset. After fixing that, the pictures match to within about 300 m almost everywhere.
4. **Subtracted the expected effect of slopes and of rough versus smooth ground.**
5. **Measured the leftover random "static"** (radar speckle) and searched for patches that stand out from it.
6. **Filtered out small hills, pits and cracks** that are too small for the height map to show. Their walls flip between bright and dark when the viewing angle changes.

Then we **tested ourselves**: we planted 240 fake lava flows (10–40 km² blobs) into the 1992 picture at each site and ran the whole search blind. That tells us how often a real flow of that size would have been caught.

Where Magellan's **middle cycle** (Cycle 2, August 1991) also imaged the site, we used it as a third date (Kunapipi and Niobe).

## What we found

### Sif Mons: we found the published flow

Sulcanese and colleagues (2024, *Nature Astronomy*) reported a new lava flow of about 30 km² on Sif's western flank, using the same two Magellan cycles. Their paper gives no coordinates, so we didn't know where it was. Our search turned up six suspects. The **two strongest, side by side (41 km² together, up to 2.8 decibels brighter in 1992)**, have sharp edges that follow the shape of the ground. A dark tongue of land and a dark triangle were much **less dark in 1992**, which is what new rough lava over smooth ground would look like.

We checked these two against every explanation we could think of:
- The pictures are lined up correctly there.
- It isn't a stripe of bad data.
- It isn't the "smooth ground looks different from a steeper angle" effect: other dark ground nearby barely changed (+0.1–0.2 dB).

The authors later turned out to have published their change outlines ("masks") as open data. **Our two suspects cover 68% of their Sif outline.** The other four suspects are 56–82 km away and look like ordinary random static.

![Sif Mons, western flank: Cycle 1 (Sept 1990), Cycle 3 (Jan 1992) and the brightness difference. The red tongue and triangle on the right are our two strongest suspects, inside the area of the 2024 flow.](../output/sif/candidates_1_2_zoom.png)

### Niobe Planitia: the second published change, found blind

The 2024 paper's second site is a flat lava plain, where they saw "new bright sinuous lines" running northeast (about 45 km²). Again the paper gives no coordinates.

**How we kept it blind:** we used only the outline of their published picture to place a 100 km study zone, about 7 times larger than their picture. We didn't open their change outlines until every step had finished. (Caveat: centring the zone on their picture means the general area wasn't blind; the search inside the zone was.)

**What the search found:**
- Less usable ground than elsewhere: the 1992 mapping covers only half the zone, so 35% of it is flat, clean and has heights.
- The biggest angle difference of any site (44.6° in 1990 vs 25.3° in 1992), and the biggest shift between the pictures (3.7 km). Lining up still worked: 100% of test spots within 300 m.
- **Five survivors.** Two are **brighter in 1992**, near the zone centre: in 1992 they show bright, wiggly lines running northeast that aren't visible in 1990. The other three are darker, and sit on stripes between 1992 orbit strips, so they're probably processing leftovers.

**Then we opened the paper's outlines:** their largest change area is 0.4 km from our suspect #3 and their second largest is 0.2 km from our #4. None of our darker suspects are near their outlines.

![Our blind result against the published change outlines (cyan) at Sif and Niobe. Orange circles = our suspects.](../output/paper_mask_compare.png)

**New lava, or an angle effect?** In 1990 Magellan looked at Niobe at a shallow 45°. These smooth plains send back very little echo at that angle, so thin lines could be hidden in the static and only show up at 1992's steeper 25°. A 2026 critique of the paper makes exactly this point.

Cycle 2 helps here. In August 1991 Magellan imaged Niobe at **24.9°, almost the same angle as 1992**, but looking from the opposite side (from the east).
- If the lines only appeared because of the steeper angle, they should be visible in 1991 too. **They aren't:** suspect #4 looks like 1990 in Cycle 2 (2.7σ different from 1992), and #3 leans the same way.
- The same 1991 pictures do show older lines that are also in 1990 and 1992, so Cycle 2 can see features like these.
- This agrees with the paper's own numbers for Cycle 2.

**Update, 10 November 2026: this test does not hold up.** We ran the same Cycle 2 check on a control plain 5° to the west, where no change has been reported. Its two bright suspects also lose their brightening in 1991, and so does most ordinary ground that is brighter in 1992. So "absent in 1991" is what ordinary ground does, and is not evidence for a change.

The result still fits "the lines appeared between August 1991 and May 1992". It doesn't prove it: Cycle 2 looked from the opposite side, and a low ridge or small cliff can be bright from one side and invisible from the other. A flat lava flow would look about the same from both sides.

### Kunapipi Mons: no convincing change

Most of Kunapipi's standouts turned out to be small cracks and pits. In November we found the alignment problem described in step 3 and re-ran everything. The answer didn't change:
- 15 of the 18 suspects are small hills, pits or cracks.
- 2 can't be judged because they sit at the edge of missing data.
- 1 survives every filter.

Cycle 2 shows that last one looking the same as in 1990 (re-checked on 9 November with the improved Cycle 2 method). At Kunapipi that test is weak, though: Cycle 2's angle (25°) is closer to 1990's (31°) than to 1992's (16°), and 7 of the 15 known cracks and pits also "look like 1990" in Cycle 2. So this one is most likely ground that looks slightly different at the 1992 angle, not new lava. Faint flows are hard to catch at Kunapipi: a ±2 dB flow was found only 35–54% of the time.

### Toci Tholus: no change, with the best sensitivity

Toci was the easiest volcano to check:
- **More usable ground:** 55% of the area is flat and cleanly imaged.
- **A small angle difference:** about 42° versus 33°, so slopes barely matter.
- **Little static:** the least random static of the four, about half of Kunapipi's.

Only two suspects showed up, both on bright cracks near the summit that are visible in both pictures. Our filter correctly flagged them as cracks. **Nothing survived.** Planted fake flows of ±2 dB or more were found 96–100% of the time.

## Fixing the Cycle 2 check (9 November)

The first Cycle 2 check was too noisy to decide anything at Niobe. Two problems:
- **Brightness ramps.** Each 1991 orbit strip gets 3–6 dB brighter from its west edge to its east edge. Where strips overlap, one strip's bright edge sat on the next one's dark edge, making stripes. We now remove each strip's own ramp and match strips to each other where they overlap. This uses only the 1991 data, so it can't hide a real change.
- **Alignment.** One shift for the whole area wasn't enough, because each orbit has its own small position error. We now let the shift vary from place to place, the same fix that worked for 1992.

Test spots matching within 600 m went from 75% to 99% at Niobe and from 35% to 96% at Kunapipi, and the measurement uncertainty dropped to about a third.

## What this means

- **Update, 9–10 November 2026: suspects also turn up on quiet ground.** On control plains with no reported change, the same search also gave suspects. On the two controls viewed at the same angles as Sif and Niobe there were 1.2 per 10,000 km², against 1.3 at Sif and Niobe leaving out the published patches. The published patches are stronger than every bright suspect in their matched control, but with one control per site that is not evidence either way. *(Corrected 1 December 2026: an earlier figure, 2.2 against 0.9, and the claim that a control suspect was as strong as the second Niobe patch both compared ground seen at different viewing angles, and are withdrawn. See `false_alarm_note.md`, Corrections.)* A suspect that passes every filter is a patch to look at, not evidence of change.
- **The method finds what the paper found.** At both sites where a change has been published, our search found it as its strongest bright result, without help. At Sif and Niobe, our suspects overlap the authors' own published outlines.
- **Finding the same signal isn't the same as proving lava.** Our search and the paper's detect the same brightness changes. Whether they're new lava or the 1992 viewing angle is still open, and nothing in this project settles it.
- **"No change" at Kunapipi and Toci is a real result**, because we measured how sensitive each search was. At Toci especially, a clearly brighter or darker new flow of about 20 km² on the ground we checked would very likely have been found.
- **It doesn't prove these volcanoes are dead.** We couldn't check steep ground, areas with missing data, or very small or faint changes. And 16 months is a short time.
- **Most "changes" are caused by the viewing angle.** Small cracks and pits fool simple comparisons all the time. A real change needs a new *shape*, like a flow outline that wasn't there before, and it has to survive these checks.

## Limits

- Only Kunapipi and Niobe have a third picture (Cycle 2). Sif and Toci were never imaged by Cycle 2, because Magellan was mapping the south pole when it passed over them.
- Cycle 2 looked from the opposite side, so it can't separate a real change from a feature that's only visible from one side.
- The height map has stripy processing errors in places. We detect and remove those stripes, which costs up to 18% of the ground (Sif and Toci).
- At Toci, the 1992 viewing angle above 28°N is extended from a straight-line trend, because NASA's archive has no geometry table there. Toci's slope effect is so small that this can't change the result.
- These are screening results from a citizen-science pipeline, not peer-reviewed findings.

## What's next

- **Look-direction test at Niobe:** find other features in the zone that are bright in 1992, faint in 1990 *and* missing in 1991. If many old, unchanged-looking features behave that way, viewing side (not new lava) is the likely explanation.
- **Like-for-like comparison:** run the paper's own difference image through our statistics, to compare noise levels.
- In the 2030s, NASA's **VERITAS** and Europe's **EnVision** will map Venus with much sharper radar. Comparing them with Magellan, 40+ years apart, will be a far stronger test.

## Key numbers

| | Kunapipi Mons | Sif Mons | Toci Tholus | Niobe Planitia (W) |
|---|---|---|---|---|
| Location | 34.2°S, 86.4°E | 21.8°N, 351.8°E | 29.5°N, 355.3°E | 21.3°N, 91.5°E |
| Dates compared | Nov 1990 / Mar 1992 | Sep 1990 / Jan 1992 | early Oct 1990 / early Feb 1992 | Dec 1990 / May 1992 |
| Viewing angle, Cycle 1 / Cycle 3 | 30.7° / 16.4° | 44.6° / 31.0° | 42.4° / 33.0° | 44.6° / 25.3° |
| Fake change from a 1° slope facing the radar | 0.37 dB | 0.14 dB | 0.09 dB | 0.24 dB |
| Zone ground that is flat, cleanly imaged and has heights | ~59% | 35% | 55% | 35% |
| Alignment: test spots within 600 m (after fix) | 100% | 100% | 100% | 100% |
| Random static left at 3 km / 9 km | 0.45 / 0.24 dB | 0.33 / 0.16 dB | 0.23 / 0.09 dB | 0.39 / 0.21 dB |
| Fake flows found, ±3–4 dB | 83–96% | 96–98% | 96–100% | 80–95% |
| Fake flows found, ±2 dB | 35–54% | 73–88% | 96–98% | 57–58% |
| Suspects on trustworthy ground | 18 | 6 | 2 | 8 |
| Flagged as small hills, pits or cracks | 15 | 0 | 2 | 0 (3 can't be judged) |
| Survivors | 1 | 6 (#1–2 = published flow) | 0 | 5 (#3–4 = published change) |
| Cycle 2 (Aug 1991), within 600 m | 96% | none | none | 99% |
| Cycle 2 reading of the bright survivors | like 1990 (weak test here) | — | — | #4 like 1990, #3 leans 1990 |
| Verdict | no convincing change | published flow re-found | no change | published change re-found blind |

*Notes: the Kunapipi numbers are from the November 2026 re-run with the improved alignment. They replace the October write-ups, which reported 5 survivors. The conclusion is unchanged. The alignment scores come from a checkerboard test, which runs slightly optimistic. A stricter test at Sif gave 87% within 300 m and 100% within 600 m. The published change outlines (Zenodo record 10875314, CC BY 4.0) are not included in this project; `tools/paper_mask_compare.py` re-creates the comparison after downloading them.*

*References: Sulcanese, D., Mitri, G. & Mastrogiuseppe, M. (2024). Evidence of ongoing volcanic activity on Venus revealed by Magellan radar. Nature Astronomy 8, 973–982. doi:10.1038/s41550-024-02272-1. Source data: zenodo.org/records/10875314. "Challenges to detecting present-day volcanism on Venus" (2026), Nature Astronomy. Data: NASA Planetary Data System (Magellan) and USGS Astrogeology; stereo heights from R. Herrick.*
