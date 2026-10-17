# Session summary — 2026-07-27 (Claude Code)

**Status: strategy reframe. Do not build the coverage-overlap tool as designed in
`volcano update.md`.** That note is superseded in several places; corrections are
listed below. Nothing was built this session — this was verification and research.

---

## Headline

Three findings, each of which would have wasted significant work:

1. **Cycle 3 is the stereo cycle.** The 10–20° incidence-angle difference from
   Cycle 1 is the stereo baseline — it exists *by design*. There is no clean
   C1/C3 pair anywhere on Venus. The coverage tool would have worked and returned
   a list of targets that all carry the exact confound sinking the published claims.
2. **The coverage map is already published.** USGS distributes the C3 footprint as
   a georeferenced 75 m mosaic. Scraping ~5,800 orbit labels re-derives it.
3. **`stage4_geo.py` has a fatal projection error** (~43× too wide in longitude),
   independent of everything above. Its existing Maat Mons results are invalid.

---

## Corrections to previous notes

| Previous claim | Correct position |
|---|---|
| Raw `.xml`/`.txt` fetches return empty; suspect Cowork's fetch tool | **Wrong.** The URL shape was wrong. Labels live in a per-orbit subdirectory: `.../orbits_5600_to_5699/fbidr_5687_v1/fbidr_5687_v1_eq.xml`. Plain `curl` returns 200 `application/xml`. The confusion: this server serves a page titled "WEBPAGE UNAVAILABLE: PDS Geosciences Node" as its **404 body**, so a missing file looks like a site outage. Always check the HTTP status code. |
| Try label versions v1–v4 to find the right one | Unnecessary. The version is part of the **directory** name, so listing the orbit-range folder gives it exactly (e.g. `fbidr_5688_v2` sits among a run of `_v1`s). |
| Gula Mons: "C1 side confirmed good" (orbit 480, 0.81° off) | **Wrong — C1 also fails.** A swath is only ~0.37° wide, i.e. ±0.187° about the centreline. 0.81° off is >4× outside it. Gula failed on *both* sides. |
| Incidence angle lives in `linemeta.csv` | **Not there.** Its six columns are `burst_counter`, `line_idx`, `p1`, `p2`, `firstpix_offset_lines`, `firstpix_offset_pixels`. Incidence angle comes from the **desired look-angle profile (DLAP)** — a per-cycle function of latitude, documented in the MGN SAR User Guide. |
| Sulcanese, Mitri & **Milillo** (2024) | Third author is **Mastrogiuseppe**. (Correct in `reading_list.md` when convenient.) |

---

## Verified geometry (this is solid — checked numerically)

F-BIDR products are in a **sinusoidal projection**, not equirectangular; the `_eq`
suffix is misleading. From the label: `mgn:projection_name = sinusoidal`,
`mgn:pixel_size = 75 m`, `missing_constant = 255`, image is N lines × 512 samples.

Exact georeferencing, using `firstpix_offset_lines` (fy) and
`firstpix_offset_pixels` (fx) from `linemeta.csv`, with R = 6 051 800 m:

```
lat = degrees(fy * 75 / R)
lon = lon0 + degrees((fx + col) * 75 / (R * cos(lat)))
```

Verified against orbit 5687's label corners: agrees to **0.002° longitude,
0.006° latitude**. The label's `start/stop_longitude` correspond to `col = 256`
(line centre), consistent with `geom:lat_long_method = Center`.

This replaces the interpolate-between-start-and-stop workaround. The
"longitude varies with latitude" effect noted previously is just the `cos(lat)`
term — now handled exactly rather than approximated.

### The `stage4_geo.py` bug

Line 147 maps the 512 columns linearly across `start_lon..stop_lon` (15.8° for the
Maat C1 orbit). Those label longitudes are the **along-track drift of the ground
track** over ~6 000 km of orbital motion, not the across-track swath. Real swath:
512 × 75 m = 38.4 km ≈ **0.37°**. The longitude axis is therefore ~**43× too wide**,
so every "same point on Venus" comparison was between points hundreds of km apart.

Secondary bug: line 86 masks `DN == 0`, but the label declares **255** as the fill
value. So the script discards genuinely radar-dark terrain (smooth lava plains —
exactly what matters) and treats no-data as maximum brightness. Line 175
(`out[out < 0.5] = np.nan`) compounds it.

The latitude/row mapping is fine (checked to ~1%).

---

## The scientific problem

Cycle 3 was flown to collect **stereo pairs** with Cycle 1: same left look,
deliberately different off-nadir angle. C1 ran ~16.5° (pole) to 45.7° (periapsis);
C3 ran ~13.4° to a maximum of 25.6° near 15°N. The angle difference *is* the
stereo baseline.

**What is already corrected:** F-BIDR DNs are normalised by the Muhleman law
(confirmed in the MGN SAR User Guide's DN→σ⁰ conversion code). The bulk offset
between 45.7° and 25.6° — about 6.3 dB — is already removed from the data.

**What survives:** the *slope-driven* residual. The normalisation assumes the
nominal incidence angle onto a sphere, not the local angle on tilted ground.
Because C3 sits at low incidence where the Muhleman curve is steepest, slope
biases C3 more than C1, and **always in the direction of "C3 got brighter"** —
indistinguishable from fresh lava.

| Local slope | Spurious "C3 brighter" signal |
|---|---|
| 1° | +0.15 dB |
| 3° | +0.48 dB |
| 5° | +0.85 dB |
| 10° | +2.03 dB |

**Why it can't simply be corrected:** Magellan global topography (GTDR) is
4641 m/pixel from an altimeter with a ~10 km footprint, against 75 m/pixel
imagery — a ~60× mismatch. This is precisely why the critique demands "an improved
topography dataset."

---

## Resources found

- **USGS Stereo-Look Global Mosaic 75 m** — the C3 footprint (17% of Venus),
  already map-projected GeoTIFF. 82 GB full, but Map-A-Planet 2 crops server-side.
  `https://astrogeology.usgs.gov/search/map/Venus/Magellan/Venus_Magellan_StereoLook_mosaic_global_75m`
  Note: the companion **Left-Look** mosaic merges C1 *and* C3, so it is **not** a
  clean C1 mask.
- **Coverage arithmetic:** C3 ≈ 21% of Venus, C1∩C3 stereo ≈ 17%. Most C3 coverage
  already has C1 beneath it, so the binding constraint is simply "where is C3".
- **Herrick stereo-derived DEM** — ~20% of Venus, 1–2 km horizontal, ~100 m
  vertical, free. Derived from the same C1/C3 stereo pairs, so its coverage largely
  coincides with where change detection is possible.
  `https://sites.google.com/alaska.edu/robertherrick/resources/stereo-derived-topography-for-venus`
  (cite Herrick, Stahlke & Sharpton 2012)
- **MGN SAR User Guide** (DN→σ⁰ code, DLAP discussion):
  `https://pds-imaging.jpl.nasa.gov/software/MGN_SAR_UserGuide.pdf`
- **PDS bundle documents** (`fbidr_sis.pdf`, `fbidr_userguide.pdf`) at
  `https://pds-geosciences.wustl.edu/mgn/urn-nasa-pds-magellan_fbidr/document/`

### Exact citations (verified via Crossref + Semantic Scholar)

- Bhiravarasu, S. S.; Brossier, J.; D'Incecco, P.; Filiberto, J.; Ford, P. G.;
  Gallardo i Peres, G.; Ganesh, I.; Garvin, J. B.; Ivanov, M.; López, I.;
  Mason, P. J. (2026). "Challenges to detecting present-day volcanism on Venus."
  *Nature Astronomy* **10**(4), 485–488. `10.1038/s41550-026-02832-7`
- Sulcanese, D.; Mitri, G.; Mastrogiuseppe, M. (2026). "Reply to: Challenges to
  detecting present-day volcanism on Venus." *Nature Astronomy* **10**(4), 489–492.
  `10.1038/s41550-026-02833-6`
- Sulcanese, D.; Mitri, G.; Mastrogiuseppe, M. (2024). "Evidence of ongoing
  volcanic activity on Venus revealed by Magellan radar." *Nature Astronomy*
  **8**(8), 973–982. `10.1038/s41550-024-02272-1`

Both 2026 pieces are **Matters Arising** — four pages each, same issue, meant to be
read together. None is open access (checked Unpaywall); not on NTRS yet.
Corresponding author of the critique: **Gerard Gallardo i Peres**, research
postgraduate, Earth Science & Engineering, Imperial College London (with
Dr Philippa Mason). A draft request email was prepared this session but **not sent** —
pending review.

Notable: P. G. Ford on the critique wrote the Magellan GxDR interface spec and
co-authored *Guide to Magellan Image Interpretation*; J. Brossier is the Brossier of
Brossier & Gilmore (2021). This is not an outside team — it includes people who
built and documented the Magellan products.

---

## Revised plan

**Build a target *screener*, not a coverage scraper.** Take the critique's three
requirements as the design spec, since meeting them is what would make any result
credible:

1. Start from the C3 footprint (stereo mosaic, not a label scrape).
2. Screen for **low local slope** using Herrick's DEM — the step that kills the
   confound where it is worst. No systematic slope-screened survey of the full 17%
   has been published.
3. Cross-reference known volcanic centres.
4. Output a ranked shortlist, each with its **predicted** slope-induced brightness
   change, so any detection is reported as a residual above that prediction rather
   than as raw brightness change.

Then rewrite stage 4 (not patch it) to require **morphological** change — a new
flow outline — with brightness as supporting evidence only.

### Recommended framing

Keep the project, change the claim. "We found a brightness change at a new
volcano" walks into an active controversy with data that structurally cannot
settle it. "Here is a systematic, slope-screened survey of every place on Venus
where C1/C3 change detection is defensible, with the geometric confound explicitly
modelled" is unclaimed, honest, and survives a null result — a rigorous map of
where the method can and cannot work is useful to the VERITAS and EnVision teams.

---

## Open decisions for next session

- [ ] Confirm the reframe above, or choose a different direction.
- [ ] Read the critique + reply before committing (email drafted, not sent).
- [ ] Decide: screen from the USGS stereo mosaic, or from labels using the verified
      sinusoidal model? (Mosaic is far less work; labels give per-orbit dates.)
- [ ] Derive the DLAP incidence-angle-vs-latitude profile per cycle from the
      user guide — needed for any quantitative backscatter modelling.
- [ ] Treat everything in `output/` from the current `stage4_geo.py` as invalid.

**Caveat on the research above:** the two Nature Astronomy papers are paywalled and
were not read directly. The critique's specifics come from the Imperial press
summary, the open-access 2025 NTRS review, and search summaries. The reply is the
strongest available argument that the method is not dead — worth reading closely
before committing to the reframe.
