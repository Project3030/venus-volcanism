# Session 2026-11-05 — Sif Mons set-up and Step 4a

## Target file: `targets/sif.toml`
- Centre = Hahn & Byrne 05-94 (21.78°N, 351.85°E). It sits ON the summit caldera in the radar (better than
  Kunapipi, where the catalogue point was 52 km off). The USGS name centre (22.0°N, 352.4°E) is the one that's off.
- DEM swath: `maxwella` (18.3–77°N, ~344–358°E at 22°N). Box 19.7–23.9°N, 349.6–354.1°E fits.
- GEOM.TAB (PDS3 full-res MIDR, `.../mgn-v-rdrs-5-midr-full-res-v1/<vol>/<tile>/geom.tab`):
  - C1: MG_0004 F20N351 + F25N351, orbits 461–492 (~late Sep 1990, from orbit count). **Incidence 44.5° at 22°N.**
  - C3: MG_0125 F20N351 + MG_0107 F25N351, orbits 4050–4079, start 1992-01-30 (F-BIDR 4068 label), left-look.
    **Incidence 31.1° at 22°N.** Stereo difference 13.4° (Kunapipi: 14.3°).
  - Tile index of all 127 MIDR volumes is quick to rebuild: list each `mg_0NNN/` and grep `f..[ns]...`.
    Volumes ~0086–0127 are C3 (not C2); MG_0086/0087 hold orbits 4031–4108.

## No Cycle 2 at Sif
F-BIDR labels + linemeta, orbits 2180–2300: C2 left-looking orbits end at **2218 (~341°E, 23 May 1991)**. From
2219 on, C2 is right-looking and covers only **44–89°S** (alternating −72..−44 and −89..−68 orbits) over Sif's
longitude, i.e. the south-pole campaign. So Sif has C1 + C3 only, and 4g can't run. `target.py` now treats
`[cycle2]` as optional (`c2_orbits`/`inc_c2` = None) and 4g exits with a message.
Scan script (scratch, not in repo): lat/lon span per orbit from `_eq_linemeta.csv` col 4 (lines) / col 5 (pixels).

## Sulcanese et al. (2024)
Nature Astronomy, doi:10.1038/s41550-024-02272-1. Compared **C1 vs C3, both left-looking**, the same pair we
use. Sif flow: western flank, ~30 km². Exact coordinates not in any public summary (paywalled); EPSC2024-891
abstract has none either. **Still needed:** the coordinates from the paper's figures (KT to get the PDF).

## Bug fixed: mosaic longitudes
The USGS mosaics run −180..+180°E; targets use 0–360°E. Sif (351.8°E) read an empty strip (0% C3). Added
`MOSAIC_LON_SHIFT`, `mosaic_cols()`, `mosaic_lons()` in 4a (used by 4a and 4b) and a guard for boxes that cross
0° or 180°E. Kunapipi (86°E) is unaffected (shift 0).

## Step 4a result (`output/sif/screener4a_fullres.png`, `screener4a_patches.csv`)
| | Step 3 | Step 4a |
|---|---|---|
| imaged by C3 | 90.1% | 90.0% |
| stereo topo | 80.4% | 80.3% |
| C3 + topo + slope < 1° | 41.1% | 40.4% |
| median slope | 1.06° | 0.98° |

- Passes, but less flat than Kunapipi (40% vs 61%). Inside ~65 km of the summit the median slope is 1.5–3.2°;
  beyond ~100 km it's ~0.7° and 60–70% is under 1°. The 4 big flat patches (3.8–5.7k km²) are 110–130 km out.
- ⚠️ **Probable DEM seam artefacts:** straight N–S "steep" stripes along ~351.8°E (through the summit) and
  ~353.3°E, and N–S streaks in the E-W tilt map. They follow the stereo strip geometry, not the radial
  volcano. They overstate the summit-area slope. Check them before 4c (compare DEM profiles across the seam, or
  mask a few km either side of strip edges).
- C3 gaps: ~350.4–350.6°E and ~351.9–352.1°E (just E of the summit). DEM has an extra gap ~352.1–352.6°E.
- The dark western-flank flows (~351.0–351.5°E, 21–21.6°N) are inside the zone, have C3 and topography.

## DEM artefact bands — confirmed and masked
Tests (scratch scripts, figures in the session scratchpad):
- Not single-pixel seams: bands ~0.15–0.3° wide where heights jitter (step sign flips back and forth; a 500 m
  notch in flat plains at 353.4°E).
- **Plains test:** >1.3° of latitude from the summit, |2nd difference| of height is ~1 m normally but **8–9 m in
  three bands** (350.65, 351.7, 353.15°E), in BOTH directions, along the full 450 km box. Real plains can't do that.
- Not C3 radar noise: 4b's one noisy C3 strip (352.2–352.35°E) is where the DEM has a gap, not on the bands.
- Bands drift ~0.1° W going north, roughly with the orbit tracks → stereo processing artefacts per strip.
- Kunapipi's DEM (swath3) is ~4x smoother (baseline 0.25 m) and has no band inside its zone (one at 84.6°E, outside).

Fix: `dem_seam_mask()` in 4a, applied inside `load_dem()` (sets z = 0 → every step treats it as no topography).
Per 0.5° latitude slab, median roughness per 0.02° longitude bin; flag bins > max(4x slab median, 5 m), padded
0.04°, and kept only if a neighbouring slab is flagged within 3 bins (drops a caldera-rim false alarm at Kunapipi).
- Kunapipi: 0.3% of box masked (84.6°E only); **zone numbers identical** (77.4% topo, 61.3% flat), so the finished
  Kunapipi results stand (downstream steps not re-run).
- Sif: 18.4% of box masked. Zone: stereo topo 80.3% → **59.2%**; C3+topo+<1° 40.4% → **35.4%**; with clean C3
  **34.5%**. The 4 big flat patches (3.7–5.4k km², 113–128 km out) are essentially unchanged.
- The summit itself (351.6–351.9°E band) is now "no topography".
- Caveat: a weaker lumpy band at ~351.2°E (below the 5 m floor) remains, crossing the western flank. Watch it in 4c–4f.

## Step 4b (Sif)
Noise threshold 1.29 (Kunapipi 1.22); 7% of the zone is noisy C3, almost all in one strip at 352.2–352.35°E.

## Next
1. 4c → 4d → 4e → 4f for Sif. 4c needs the 44.5°/31° geometry; slope response differs from
   Kunapipi (30.7°/16.4°), so re-check the predicted bias.
2. Get the Sulcanese flow coordinates and test that spot specifically.
3. Then Toci Tholus (also maxwella; check its C2 the same way).
