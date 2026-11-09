# Did Kunapipi Mons erupt in 1991? Checking a Venus volcano with 30-year-old radar

*A citizen-science project, explained for a high-school reader. October 2026, updated November 2026.*

> **Update, November 2026.** We later found that the 1992 pictures need a slightly different shift for each group of orbits, not one shift for the whole area. In a few strips the October comparison was up to ~700 m out of line. We fixed this and re-ran everything. **The answer didn't change: no convincing sign of new lava.** Some numbers did change, and they're updated below: the leftover static is 0.45 dB, there are 18 standouts, and only 1 survives the filters (it looks the same in August 1991 as in 1990). We've since run the same search on Sif Mons and Toci Tholus, and it found the lava flow other scientists published at Sif without being told where to look. See `four_targets_summary.pdf` (it also covers Niobe Planitia, the second published site).

## The question

Venus is about the same size as Earth and covered in volcanoes. But are any of them **still active**? On Earth we can watch eruptions happen. Venus is hidden under thick clouds, so we can't just take a photo.

Our best tool is old. Between 1990 and 1992, NASA's **Magellan** spacecraft mapped Venus with **radar**. Radar sees through clouds: the spacecraft sends out radio waves, they bounce off the ground, and the strength of the echo tells you how rough or smooth the surface is. Rough ground, like a fresh, jagged lava flow, sends back a strong echo and looks **bright**. Smooth ground looks **dark**.

Magellan photographed many places **more than once**, months apart. So here's the idea: compare the two radar pictures of the same spot. If a new lava flow appeared in between, it should show up as a new bright (or dark) patch.

Some scientists have done exactly this and reported possible new lava on Venus. Others have pushed back, saying the "changes" might be tricks of the camera angle rather than real eruptions. **This project set out to test that carefully on one volcano: Kunapipi Mons.**

## Why Kunapipi?

Kunapipi Mons is a big volcano, about 320 km across, in Venus's southern hemisphere (34° south). We picked it with a screening tool we built earlier, which scored about 760 Venus volcanoes on one question: *where could a before-and-after comparison actually be trusted?* Kunapipi came out on top, because it has lots of flat ground that was photographed twice. (It even scored better than Sif Mons, where one of the published "new lava" claims was made.)

The two pictures we compared were taken about **16 months apart**: late November 1990 ("Cycle 1") and 30 March 1992 ("Cycle 3").

## The catch: the camera angle changed on purpose

In 1992 Magellan deliberately looked at the ground from a **steeper angle** than in 1990: 16° from straight down, instead of 31°. Scientists did this on purpose, because two views from different angles let you measure **heights**, the same way your two eyes give you depth.

But that helpful trick causes three problems when you're hunting for changes.

1. **Slopes look different from different angles.** A hillside tilted toward the radar looks brighter when viewed steeply. So a slope can look as if it "changed" when nothing happened.
2. **The pictures don't line up.** Because the angle changed, raised ground appears shifted sideways in the 1992 picture, and the shift depends on height. At Kunapipi the 1992 picture was off by about **2 kilometres**.
3. **Rough and smooth ground react differently to the angle.** Rough, broken ground looked a bit *darker* in 1992 and smooth plains a bit *brighter*, purely because of the angle.

Any one of these could fool you into "finding" an eruption. So we had to deal with all of them.

### What about the 1991 pictures?

Magellan also had a middle mapping round ("Cycle 2"), which passed over Kunapipi in **early August 1991**, about halfway between our two dates. We didn't use it for the main search, because in Cycle 2 the radar looked at the ground **from the opposite side**: from the east instead of the west. That's like comparing a photo lit from the left with one lit from the right. Every hill that was bright on one side is now bright on the other, so slopes create even bigger fake "changes". Comparing 1990 with 1992, both taken from the same side, gave the fairest search. We used Cycle 2 afterwards as a **third check** on the final suspects (see below).

## What we did, step by step

Think of it like comparing two photos of a room taken a year apart, from two different spots, with two different cameras, and trying to spot what moved.

- **Kept only flat ground.** We used a 3-D height map of Venus (made by Robert Herrick from these same radar images) to find where the ground is nearly flat. Flat ground can't play slope tricks. About **two-thirds** of the area around Kunapipi passed.
- **Threw out bad data.** Some stretches of the 1992 pictures are grainy and noisy, about 13% of them. We measured the graininess and removed those parts.
- **Lined the pictures up.** We worked out exactly how far each spot was shifted, then moved the 1992 picture back into place. Afterwards the two pictures matched to within about **300 metres** almost everywhere, close to the limit of what we can measure.
- **Corrected for slopes and rough ground.** We calculated how much brightness change each slope and each kind of terrain should cause, and subtracted it.
- **Measured the noise.** Even after all that, radar pictures have a random grainy "static" called **speckle**. Averaging over bigger areas reduces it. Over 3 km squares, the leftover random wobble is about **0.45 decibels**. (A decibel is a way of measuring how strong the echo is; fresh lava flows are usually several decibels brighter than their surroundings.)
- **Looked for anything that stands out.** We searched for patches that changed much more than the random wobble, and found 18 on trustworthy ground.
- **Checked each one.** When we looked at the pictures, almost every one was a **small hill, pit or crack**: features too small for the height map to show, so their slopes hadn't been corrected. The outline of each feature was the same in both years. Nothing new had appeared.

### How do we know we'd have noticed a real eruption?

We tested ourselves. We **planted 240 fake lava flows** into the 1992 picture: blobs 10–40 km² in size (roughly the size of a small town), some brighter and some darker. Then we ran the whole search without peeking.

- Fakes that were strongly brighter or darker (3–4 decibels) were found **8 to 10 times out of 10**.
- Fainter fakes (2 decibels) were found only **3–5 times out of 10**.

So our search really works for medium-to-large, clearly visible flows, and is weaker for faint ones.

## What we found

**We found no convincing sign of a new lava flow at Kunapipi Mons between November 1990 and March 1992.**

- After our tests, 15 of the 18 standouts were clearly small hills, pits or cracks, and 2 couldn't be judged because they sit at the edge of missing data.
- The 1 left is a faint, blurry patch right at the edge of what we can detect, with no new shape. (In the October run 5 were left: 2 crack-like and 3 faint patches. The improved alignment and filter settled most of them.)

### The third check: August 1991

Here's the logic. If a patch really changed between 1990 and 1992, then in the August 1991 picture it must look like *either* 1990 (if it changed later) *or* 1992 (if it changed earlier).

- For the crack-like suspects, the 1991 picture, lit from the other side, shows their shading **flipping**: a small pit's bright rim and shadow, and a trough's two walls. That confirms they're just bumps and dips in the ground.
- The faint patch that survives (and the 3 faint ones from October) look **the same in 1991 as in 1990**. Only the 1992 picture is different. That's what you'd expect if the 1992 radar's steep angle made a few unusually smooth patches look brighter. Smooth ground reflects strongly when you look at it nearly straight down, and the 1992 view was the steepest of the three. We checked this across the whole area: ground that looks smooth (dark) tends to brighten in the 1992 picture. These 3 are the most extreme examples.
- We can't completely rule out a change between August 1991 and March 1992. But a real lava flow would leave a new outline, and none of them does.

Lining up the 1991 picture was hard, because opposite-side lighting makes hills look inside-out. It's only accurate to about ±0.8 km, compared with ±0.2 km for the other two.

## What this means

- **"No change found" is still a real result**, because we know how sensitive our search was. If Kunapipi had produced a clearly bright or dark new flow of about 20 km² or more on the ground we checked, we would very likely have seen it.
- **It doesn't prove Kunapipi is dead.** We couldn't check steep ground, areas with missing data, or very faint or very small changes. And 16 months is a short time.
- **The biggest lesson is about method.** Bright or dark "changes" between these two Magellan cycles pop up all over the place, but nearly all of them are caused by small hills, pits and cracks seen from a different angle. A brightness change alone isn't enough to claim an eruption. You need to see a **new shape**, like a flow outline that wasn't there before. That's exactly the warning the scientists who questioned the earlier claims were making.

## What's next

- Run the same search on more volcanoes. *Done for Toci Tholus (no change) and Sif Mons in November 2026; Anala Mons is still to do.*
- Share the method, so other people can check it and improve it.
- Keep the faint patches on a "watch list" to look at again with future radar.
- In the 2030s, new missions (NASA's **VERITAS** and Europe's **EnVision**) will map Venus with much sharper radar. Comparing their pictures with Magellan's, more than 40 years apart, will be a much stronger test.

*Everything here used free, public NASA data and AI-assisted coding on a home computer. The technical version of this report has all the details and numbers.*
