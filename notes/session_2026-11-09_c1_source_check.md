# Session 2026-11-09 — Is our "Cycle 1" image really Cycle 1?

## Why
Every step from 4a on takes the 1990 image from the USGS Left-Look global mosaic. Its labels don't say which Magellan
cycle each pixel came from (open since `session_2026-10-04_kunapipi_fullres.md`). If a patch had been filled with later
left-looking data, "C3 − C1" there would compare 1992 with 1992 and hide any change. This was blind spot #1 of the
2026-11-09 project review.

## Method: the speckle fingerprint (`tools/c1_source_check.py`)
- Radar images are covered in speckle: a random grain that is different in every acquisition but identical in every
  copy of the same acquisition. So the grain works like a fingerprint.
- For every 4.8 km tile of the box, the mosaic's fine grain (9-pixel running mean removed) is correlated with each
  original Cycle 1 orbit strip (F-BIDR, NASA PDS) that crosses it. The orbit label gives the cycle, look side and date.
- **Null test:** the same strip displaced 14 pixels (~1 km). Terrain texture is still there, the speckle is not.
  Match threshold = 2 × the null's 99.9th percentile.
- Registration: one whole-pixel shift per orbit (±10 px), then ±2 px per tile. The null gets the same freedom.
- Uses the cached every-4th-row mosaic pairs from Step 4b, so nothing new is downloaded from USGS.

## Result
| Site | tiles with data | match a C1 strip | inside the study zone | median r (null) | orbits | dates |
|---|---|---|---|---|---|---|
| Kunapipi | 9825 | 9781 (99.6%) | 3696 of 3706 | 0.73 (0.06) | 904–932 | 26–30 Nov 1990 |
| Sif | 8612 | 8612 (100%) | 3303 of 3303 | 0.72 (0.05) | 470–493 | 28 Sep – 1 Oct 1990 |
| Toci | 6640 | 6612 (99.6%) | 2136 of 2144 | 0.69 (0.06) | 489–510 | 1–3 Oct 1990 |
| Niobe | 5320 | 5319 (100%) | 1456 of 1456 | 0.71 (0.05) | 968–985 | 5–7 Dec 1990 |

- Every matching strip is labelled **"Mapping Cycle 1", left-looking**. The two populations (match ~0.7, null ~0.06)
  barely overlap (see the histogram in each `output/<site>/c1_source_check.png`).
- **All 34 Step 4f candidates sit in matched tiles** (r 0.38–0.91). Niobe #3 and #4: r 0.89 and 0.91, orbit 977.
  Sif #1 and #2: orbits 479 and 478.
- The 73 unmatched tiles (0.24% of 30,397) are scattered single tiles, not blocks, with r just under the threshold
  (0.25–0.35) and far above the null. They look like weak matches (registration drift inside the tile, or low
  contrast), not other data. This is a reading of the histogram, not a separate test.
- So the Left-Look mosaic at all four sites is Cycle 1, and the dates in the write-ups are right.

## Things learned on the way
- The USGS mosaic sits a few pixels off the F-BIDR strips: +4 lines at Niobe, −6 to −8 lines and −1 column at Kunapipi
  (~0.5 km). It also drifts by a pixel or two from place to place, which is why the per-tile ±2 px search was needed
  (without it 94.7% of Niobe matched, with striped gaps).
- An F-BIDR strip can lie several degrees of longitude from its label's projection origin (8° at Kunapipi, 34°S).
  The tool's pre-filter now allows for that. The built-in orbit guess is still poor far from the equator
  (Kunapipi needed `--orbits 899 937`), so pass `--orbits` there.
- F-BIDR folder names carry a version (`fbidr_0980_v2`); the tool reads the directory listing to get it.
- The orbits in `targets/kunapipi.toml` (909–926, from GEOM.TAB) cover the volcano; the 220 km box needs 904–932.

## What this does not show
- Only every 4th row pair of the mosaic was tested (the Step 4b cache). The rows between are from the same strips, but
  were not checked directly.
- It says nothing about the Stereo-Look (C3) mosaic. Its source cycle is not in doubt in the same way (only Cycle 3
  looked left at ~25°), but it has not been fingerprinted.

## Next (from the review)
1. Measure the false-alarm rate on control plains with no reported change.
2. Test large and thin fake flows, not only 10–40 km² blobs.
