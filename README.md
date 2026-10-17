# Venus Volcanism — slope-screened change-detection screener

Citizen-science project looking for surface changes (possible volcanic activity) on Venus
by comparing NASA Magellan radar images from Cycle 1 (1990–91) and Cycle 3 (1992).

- `screener1_*` – `screener4g_*`: the current pipeline, run in order (see `writeups/kunapipi_technical.md`).
- `stage*`: early exploratory scripts (July 2026), kept for history.
- `notes/`: session logs and paper reviews.
- `writeups/`: Kunapipi Mons results (plain-language and technical).
- `output/`: figures and candidate tables.

`data/` is not in git (≈2.7 GB). The scripts download it from NASA PDS and USGS.

**Status (Oct 2026):** Kunapipi Mons complete — no convincing change between Nov 1990 and Mar 1992,
with measured detection limits. Next: reusable target config, then Sif Mons and Toci Tholus.
