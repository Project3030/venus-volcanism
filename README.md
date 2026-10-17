# Venus Volcanism — slope-screened change-detection screener

Citizen-science project looking for surface changes (possible volcanic activity) on Venus
by comparing NASA Magellan radar images from Cycle 1 (1990–91) and Cycle 3 (1992).

- `screener1_*` – `screener3_*`: global coverage, slope map and target ranking.
- `screener4a_*` – `screener4g_*`: per-volcano checks. Pick the volcano with `--target`, e.g.
  `python3 screener4a_fullres.py --target kunapipi`. Settings live in `targets/<name>.toml` (read by `target.py`).
- `stage*`: early exploratory scripts (July 2026), kept for history.
- `notes/`: session logs and paper reviews.
- `writeups/`: Kunapipi Mons results (plain-language and technical).
- `output/`: Steps 1–3 figures; `output/<target>/`: Step 4 figures and candidate tables.

`data/` is not in git (≈2.7 GB). The scripts download it from NASA PDS and USGS.

**Status (Oct 2026):** Kunapipi Mons complete — no convincing change between Nov 1990 and Mar 1992,
with measured detection limits. Step 4 is now reusable per target; next: Sif Mons and Toci Tholus.
