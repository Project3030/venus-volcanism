# Session summary — 2026-09-26

## Decisions (closes the open items from 2026-07-27)
- ✅ Reframe confirmed: build a slope-screened **target screener**, not a coverage scraper.
- ✅ Critique (Bhiravarasu et al. 2026) read by KT.
- ✅ Use the **USGS Stereo-Look mosaic** for the C3 footprint (not label scraping).
- Everything in `output/` produced by `stage4_geo.py` remains invalid.

## Built
### Screener Step 1 — `screener1_c3_coverage.py` ✅
- Streams the USGS mosaic from S3 without downloading it:
  `https://asc-pds-services.s3.us-west-2.amazonaws.com/mosaic/Venus_Magellan_StereoLook_mosaic_global_75m.tif`
- File facts: 506928 × 173307 px, uint8, nodata = 0, equirectangular ("SimpleCylindrical"),
  sphere R = 6051 km, 75 m px, lat 77.1°N to 45.9°S. **No overviews, one row per strip**,
  so reading every 141st row ≈ 0.1° sampling (~600 MB streamed, ~50 s with 8 threads).
- Output: `data/c3_coverage_0p1deg.tif` (coverage fraction per 0.1° cell),
  `output/screener1_c3_coverage.png`.
- Result: C3 covers 14.8% of Venus by this measure (USGS quotes ~17%; gap is likely
  single-row sampling missing narrow orbit edges). Coverage spans ~15°W to 180°E.

### Step 2 prep — Herrick stereo DEM (tested on swath0 only)
- Google Drive folder `stereoswaths`: `https://drive.google.com/open?id=1qfIHX6bdaNtkcS2neXmYoyY2PWp-cw7H`
- 17 swaths (maxwella/b, swath0–14), each ~12° of longitude. README saved at
  `data/herrick_dem/README` (swath lat/lon extents + central meridians are in it).
- Use `dem-combined.tif` per swath (~110 MB each, ~1.9 GB total). 600 m px, float32,
  sinusoidal (central meridian per swath), **0 = no data**. Elevations are metres above
  6040 km (mean surface ≈ 11 900 m).
- `dem-combined` is **only filled where stereo exists** — gaps are not GTDR-filled
  (that's `gtdr-merge.tif`). So "has a value" = "real stereo topography". Good.
- swath0 (50–60°E): 32% valid, 14% interior holes. Slope over ~1.8 km baseline:
  median 1.0°, p75 2.3°, p90 4.6°, p99 11.3°.
- Download trick: `https://drive.usercontent.google.com/download?id=<ID>&export=download&confirm=t`
  and list a folder with `https://drive.google.com/embeddedfolderview?id=<FOLDER_ID>`.

## Caveats to carry forward
- Slope is computed in sinusoidal x/y. Away from each swath's central meridian the
  projection shears slightly (≲7% gradient error at ±6° lon, 40° lat). Fine for screening;
  revisit if slope thresholds become tight.
- Note the gap in DEM swaths: none between 108° and 123.7°E, and C3 there is sparse too.

## Environment
- `python3` now resolves to **Python 3.11** at `~/.local/bin/python3` (added Aug 2026).
  Installed there: rasterio, matplotlib, scipy. The old `/usr/bin/python3` (3.9) still has
  the earlier packages; earlier stage scripts should run under either.

### Step 2a — DEM download ✅ (`screener2a_download_dem.py`)
- All 17 swaths downloaded to `data/herrick_dem/<swath>/dem-combined.tif` (+ .aux), 1.7 GB,
  ~2 min. Script is re-runnable (skips finished files).
- Verified: central meridians match the README for all 17; all 600 m px.
- ⚠️ **maxwella has junk pixels**: 1.26% of its valid pixels fall outside 7–23.5 km
  (values as wild as −2.2e7 and +3.1e7 m). Every other swath has zero such pixels.
  **Rule for Step 2b: treat elevations outside 7 000–23 500 m as no-data** *before*
  smoothing, or each spike will create a false cliff around it.
- Valid-data fraction varies a lot by swath (12% for swath9/swath14, 69% for swath11).

### Step 2b — slope map ✅ (`screener2b_slope_map.py`, ~50 s)
- Output: `data/slope_0p1deg.tif` (bands: median_slope_deg, frac_lt1, frac_lt3,
  dem_fraction) and `output/screener2b_slope_map.png`.
- Method: mask outside 7–23.5 km → 3×3 normalised smoothing → central-difference gradient
  (~1.8–2.4 km baseline) → **exact sinusoidal shear correction**
  (dz/dN = dz/dy − Δlon·sin(lat)·dz/dx) → per-0.1° median / frac<1° / frac<3°.
  Overlapping swaths: the swath with more pixels in a cell wins.
- Results: 78% of C3-imaged area has stereo topography. Of that, 59% of cells have a
  median slope under 1°, 79% under 2°, 88% under 3°, and 97% under 5°.
- Sanity: swath0 median 1.02° (test gave 1.01°). Steep areas line up with Ovda Regio
  (60–100°E, equator) and Ishtar Terra (NW). No DEM between 108 and 124°E, which shows grey.
- ⚠️ **Key caveat for Step 3:** a 10 km cell's *median* hides local steepness. Volcano
  summits and flanks are exactly the steep bits. Realistic targets are therefore flat
  **lava-flow aprons and plains around** volcanic centres, not summits. When a target is
  chosen, re-check slope at full 600 m resolution.

### Step 3 prep — volcano catalogue ✅ downloaded
- **Hahn & Byrne (2023), Global Catalog of Volcanoes and Volcanic Fields on Venus, v2.**
  CC BY 4.0. DOI 10.7936/8xy0-x885. Paper: JGR Planets 128, e2023JE007753.
  Record page: https://data.library.wustl.edu/record/102
- The site's bot check (HTTP 202, empty body) blocks curl and the browser pane's downloads,
  so **KT downloaded it manually**. The zip MD5 matches the published checksum
  (f24eba737a30f883fdbb1fd6a5e09b2f). The readme's MD5 differs from the listed one; the listing
  is for readme "version 3" and the content reads as the full codebook.
- Location: `data/hahn_byrne_2023/HahnByrne_VolcanoCatalogUpdated/{CSV_updated,Shapefiles_updated}/`
- Coordinates are lon −180..180 and R = 6051 km, the same as our grids. No conversion needed.
- Files most relevant to us: `06_greaterthan50km_Herrick.csv` (21 volcanoes >50 km already
  inside Herrick DEM, with heights and volumes), `08_volcanic_fields.csv` (566 fields, with
  Ivanov & Head units in `Volc_comp`/`Tec_comp`: ps = smooth plains, psh = shield plains,
  t = tessera, etc.), `05_large_greaterthan100.csv` (118), `03_intermediate_5to100km.csv` (731),
  and the small-volcano points in 01/02 (84k).
- Note: the CSVs start with a UTF-8 BOM, so read them with `encoding="utf-8-sig"`.

### Step 3 — first-pass scoring ✅ (`screener3_score_targets.py`, ~3 s)
- Outputs: `output/screener3_targets.csv` (all 759 volcanoes ≥5 km + 514 fields scored),
  `output/screener3_targets.png`.
- Zones: volcanoes = circle out to 1 diameter (min 15 km radius); fields = mapped outline.
  Score = flat_km2 (C3-imaged, has topo, slope < 1°).
- 111 volcanoes and 67 fields are >50% imaged by C3.
- **Validation:** the catalogued volcano at Sif Mons (05-94, 21.8°N 351.8°E) ranks 8/759,
  with 91% C3 coverage and 0.86° median slope. So the published claim site is recovered by
  the screener, which is a good sign.
- ⚠️ **Ranking flaw:** raw flat_km2 rewards sheer size. Huge zones (600 km volcanoes → 1.2M km²
  circles; 1,600 km fields) rank high even when mostly un-imaged (e.g. field 08-551 is 12% C3
  and ranks 12th). Needs fixing before the list is trusted.
- Targets have catalogue IDs only, no names yet. Don't guess names from coordinates.
- Earlier note said Gula Mons "failed on both sides" (a single-orbit centring check). The
  mosaic shows 05-106 (22.7°N 358.7°E, plausibly Gula) as 98% C3-covered. Needs a look.

### Step 3 — ranking fixed + names ✅
- Names: USGS Gazetteer, `data/usgs_nomenclature/VENUS_nomenclature_center_pts.*`
  (1,985 features; direct curl works from planetarynames.wr.usgs.gov/shapefiles/).
  Each Mons/Tholus/Patera/Farrum name goes to ONE catalogued volcano (nearby, closest in
  size). Smaller cones on a named edifice get `on = <name>`. Region = smallest containing
  Regio/Planitia/Terra/Planum bounding box (often blank; boxes are coarse).
- Ranking: zone radius capped at 150 km. Volcanoes are ranked **within size classes**
  (5–20 / 20–100 / >100 km) plus fields. Eligible = C3 ≥ 50% of zone AND stereo topo ≥ 50%.
  Rank key = flat_frac, with flat_km2 as tie-break.
- Eligible: 75 small, 5 medium, 7 large volcanoes; 53 fields.
- **Large-volcano ranking (flat share):** 1 Kunapipi Mons 63%, 2 Toci Tholus 62%,
  3 Anala Mons 49%, 4 Gula Mons 48%, 5 Api Mons 44%, 6 Sif Mons 41%, 7 Irnini Mons 38%.
  → Kunapipi, Toci and Anala offer MORE trustworthy ground than the published Sif site.
- Maat, Sapas, Ozza Mons: 0% C3 (confirms the earlier Maat finding).
- **Gula Mons is 100% C3 + 100% topo.** The old "Gula failed" note was only about the single
  orbits checked then, not the region.
- Relevant reading for the top pick: Stofan et al. (2001), "Development of Large
  Volcanoes on Venus: Constraints from Sif, Gula, and Kunapipi Montes", Icarus.
  https://www.sciencedirect.com/science/article/abs/pii/S0019103501966333

### ⚠️ Finding: the USGS Stereo-Look mosaic is NOT the complete C3 footprint
- PDS label for orbit 5687 says **Mapping Cycle 3, left look, 318.7–327.9°E, 1992-09-05**.
  But the mosaic (and so `c3_coverage_0p1deg.tif`) has **no data there**: at 25–30°S its
  coverage spans only 57–179°E.
- Using the July drift model (orbit ≈ 4844 + (lon − 150.8)/0.201), the mosaic seems to hold
  C3 only from ~345°E eastward to ~180°E. Archived C3 orbits over **~215–243°E (≈5163–5300)**
  and **~303–343°E (5600–5799)** look absent. Not yet verified orbit by orbit.
- Herrick's DEM swaths cover the same 344→180°E span, so there's **no stereo topography**
  in those extra regions either. The slope screen can't be applied there, so Step 3's
  eligible list is unaffected. But "the whole C3 footprint" in our framing needs to become
  "the C3 stereo footprint".
- Consequence: Dione Regio (Ushas/Innini/Hathor, ~312–330°E), the July target candidate,
  **does** have C3 (orbit 5687) but has no stereo DEM, so it can't be slope-screened.
- Open question: why those C3 orbits are excluded from the stereo products (different
  look-angle profile? processing priority?). Check the USGS mosaic metadata/.lbl and the
  Herrick 2012 EOS paper.

## Next steps
0. Read `paper_review_gao_2026.md` (Gao et al. 2026): supports the screener; adds a
   local-incidence mask for Step 4 and a question about the Left-Look mosaic being C1-only.
1. Pick 1–3 targets from the shortlist (a large volcano like Kunapipi/Toci/Anala, and/or a
   top flat volcanic field) and re-check slope at full 600 m resolution around each.
2. Screener Step 4: ranked shortlist with predicted slope-induced ΔdB per target
   (needs the per-cycle incidence-angle profile, DLAP, from the MGN SAR User Guide).
