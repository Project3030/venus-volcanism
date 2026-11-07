# Three Venus volcanoes, two radar snapshots: what changed between 1990 and 1992?

*A citizen-science project summary, November 2026. Plain-language version, with the key numbers at the end.
Scripts, session notes and all figures are in the project folder (`venus-volcanism/`).*

## The short version

We compared NASA Magellan radar pictures of three big Venus volcanoes, taken about 16 months apart, looking for new lava flows.

- **Sif Mons:** our search found one strong change on the volcano's western flank. Then we checked a 2024 scientific paper that reported a new lava flow at Sif. **It's the same place.** Our search found it without being told where to look, which is good evidence that the method works.
- **Kunapipi Mons:** no convincing change.
- **Toci Tholus:** no change, and this is our most sensitive search. A new flow the size of a small town, noticeably brighter or darker, would have been found about 96–100% of the time.

![Top: the change maps after all corrections (red = brighter in 1992, blue = darker; dashed circle = study zone; black circles = suspects that passed every filter). Bottom left: how often planted fake flows were found. Bottom right: how much random "static" is left after the corrections; lower is better.](three_targets_summary.png)

## The idea

Venus is hidden under thick clouds, so we can't photograph its surface. But between 1990 and 1992, NASA's **Magellan** spacecraft mapped it with **radar**, which sees through clouds. Rough ground, like a fresh, jagged lava flow, sends back a strong echo and looks **bright**. Smooth ground looks **dark**.

Magellan mapped most places more than once. If a volcano erupted in between, a new bright or dark patch should appear in the later picture. We compared **Cycle 1** (autumn 1990) with **Cycle 3** (early 1992) at three volcanoes our earlier screening ranked as good places to look.

## Why this is harder than it sounds

The two cycles didn't look at the ground the same way. In Cycle 3, Magellan deliberately looked from a **steeper angle**, to measure heights the way two eyes give depth. That changes how slopes, rough ground and smooth ground look, so a lot of "changes" are just the camera angle. Before trusting any change, we did six things at every volcano:

1. **Kept only flat ground**, using a 3-D height map made from these same radar images. Slopes play tricks; flat ground doesn't.
2. **Threw out grainy, noisy stretches** of the 1992 data.
3. **Lined the two pictures up.** Raised ground appears shifted in the steeper view, by 2–3 km. We measured and removed the shift, and found it isn't one number: each group of 1992 orbits has its own small offset. After fixing that, the pictures match to within about 300 m almost everywhere.
4. **Subtracted the expected effect of slopes and of rough versus smooth ground.**
5. **Measured the leftover random "static"** (radar speckle) and searched for patches that stand out from it.
6. **Filtered out small hills, pits and cracks** that are too small for the height map to show. Their walls flip between bright and dark when the viewing angle changes.

Then we **tested ourselves**: we planted 240 fake lava flows (10–40 km² blobs) into the 1992 picture at each volcano and ran the whole search blind. That tells us how often a real flow of that size would have been caught.

## What we found

### Sif Mons: we found the published flow

Sulcanese and colleagues (2024, *Nature Astronomy*) reported a new lava flow of about 30 km² on Sif's western flank, using the same two Magellan cycles. Their paper gives no coordinates, so we didn't know where it was. Our search turned up six suspects. The **two strongest, side by side (41 km² together, up to 2.8 decibels brighter in 1992)**, have sharp edges that follow the shape of the ground. A dark tongue of land and a dark triangle were much **less dark in 1992**, which is what new rough lava over smooth ground would look like.

We checked these two against every explanation we could think of:
- The pictures are lined up correctly there.
- It isn't a stripe of bad data.
- It isn't the "smooth ground looks different from a steeper angle" effect: other dark ground nearby barely changed (+0.1–0.2 dB).

Then we compared with the paper's supplementary figures. The landmarks match (a dark triangle, a dark tongue, and a small bright ring). Their outline of the flow covers our two suspects, and their brightness numbers change the same way ours do (dark in 1990, near normal in 1992). **Our screener independently rediscovered the published flow, and it was the strongest signal in the whole area.** The other four suspects are weaker and look like ordinary random static.

![Sif Mons, western flank: Cycle 1 (Sept 1990), Cycle 3 (Jan 1992) and the brightness difference. The red tongue and triangle on the right are our two strongest suspects, inside the area of the 2024 flow.](../output/sif/candidates_1_2_zoom.png)

### Kunapipi Mons: no convincing change

Most of Kunapipi's standouts turned out to be small cracks and pits. In November we found the alignment problem described in step 3 and re-ran everything. The answer didn't change:
- 15 of the 18 suspects are small hills, pits or cracks.
- 2 can't be judged because they sit at the edge of missing data.
- 1 survives every filter.

Magellan's middle cycle (August 1991) shows that last one looking the same as in 1990. Ground that's slightly unusual can look different at the 1992 angle, so this is most likely that, not new lava. Faint flows are hard to catch at Kunapipi: a ±2 dB flow was found only 35–54% of the time.

### Toci Tholus: no change, with the best sensitivity

Toci was the easiest volcano to check:
- **More usable ground:** 55% of the area is flat and cleanly imaged.
- **A small angle difference:** about 42° versus 33°, so slopes barely matter.
- **Little static:** the least random static of the three, about half of Kunapipi's.

Only two suspects showed up, both on bright cracks near the summit that are visible in both pictures. Our filter correctly flagged them as cracks. **Nothing survived.** Planted fake flows of ±2 dB or more were found 96–100% of the time.

## What this means

- **The method works.** The test that mattered most was Sif: a real, published change was there, and our search found it as its top result without help.
- **"No change" at Kunapipi and Toci is a real result**, because we measured how sensitive each search was. At Toci especially, a clearly brighter or darker new flow of about 20 km² on the ground we checked would very likely have been found.
- **It doesn't prove these volcanoes are dead.** We couldn't check steep ground, areas with missing data, or very small or faint changes. And 16 months is a short time.
- **Most "changes" are caused by the viewing angle.** Small cracks and pits fool simple comparisons all the time. A real change needs a new *shape*, like a flow outline that wasn't there before, and it has to survive these checks.

## Limits

- Only Kunapipi has a third picture (Cycle 2, August 1991). Sif and Toci were never imaged by Cycle 2, because Magellan was mapping the south pole when it passed over them. Lining up the Cycle 2 picture is also our weakest step (only about a third of test spots match within 600 m).
- The height map has stripy processing errors in places. We detect and remove those stripes, which costs 15–18% of the ground at Sif and Toci.
- At Toci, the 1992 viewing angle above 28°N is extended from a straight-line trend, because NASA's archive has no geometry table there. Toci's slope effect is so small that this can't change the result.
- These are screening results from a citizen-science pipeline, not peer-reviewed findings.

## What's next

- Test the method on the second site from the 2024 paper (Niobe Planitia) as another blind check.
- Improve the Cycle 2 alignment.
- In the 2030s, NASA's **VERITAS** and Europe's **EnVision** will map Venus with much sharper radar. Comparing them with Magellan, 40+ years apart, will be a far stronger test.

## Key numbers

| | Kunapipi Mons | Sif Mons | Toci Tholus |
|---|---|---|---|
| Location | 34.2°S, 86.4°E | 21.8°N, 351.8°E | 29.5°N, 355.3°E |
| Dates compared | Nov 1990 / Mar 1992 | Sep 1990 / Jan 1992 | early Oct 1990 / early Feb 1992 |
| Viewing angle, Cycle 1 / Cycle 3 | 30.7° / 16.4° | 44.6° / 31.0° | 42.4° / 33.0° |
| Fake change from a 1° slope facing the radar | 0.37 dB | 0.14 dB | 0.09 dB |
| Zone ground that is flat, cleanly imaged and has heights | ~59% | 35% | 55% |
| Alignment: test spots within 600 m (after fix) | 100% | 100% | 100% |
| Random static left at 3 km / 9 km | 0.45 / 0.24 dB | 0.33 / 0.16 dB | 0.23 / 0.09 dB |
| Fake flows found, ±3–4 dB | 83–96% | 96–98% | 96–100% |
| Fake flows found, ±2 dB | 35–54% | 73–88% | 96–98% |
| Suspects on trustworthy ground | 18 | 6 | 2 |
| Flagged as small hills, pits or cracks | 15 | 0 | 2 |
| Survivors | 1 (Cycle 2: no lasting change) | 6 (#1–2 = published 2024 flow) | 0 |
| Verdict | no convincing change | published flow re-found | no change |

*Notes: the Kunapipi numbers are from the November 2026 re-run with the improved alignment. They replace the October write-ups, which reported 5 survivors. The conclusion is unchanged. The alignment scores come from a checkerboard test, which runs slightly optimistic. A stricter test at Sif gave 87% within 300 m and 100% within 600 m.*

*Reference: Sulcanese, D., Mitri, G. & Mastrogiuseppe, M. (2024). Evidence of ongoing volcanic activity on Venus revealed by Magellan radar. Nature Astronomy 8, 973–982. doi:10.1038/s41550-024-02272-1. Data: NASA Planetary Data System (Magellan) and USGS Astrogeology; stereo heights from R. Herrick.*
