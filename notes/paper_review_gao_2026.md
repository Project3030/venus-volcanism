# Paper review — Gao et al. (2026), JGR Planets 131(9), e2026JE009994

"Surface Change Detection on Venus: An Inter-Mission Comparison Framework Between
Magellan and Future Radar Images". Authors: Yao Gao, Gerard Gallardo i Peres,
Shubham Awasthi, Nikol Davidova, Richard Ghail, Philippa J. Mason. Open access,
published 2026-09-20. https://doi.org/10.1029/2026JE009994
Same Imperial group as the Bhiravarasu et al. (2026) critique. MATLAB code on Zenodo (Gao, 2026).

## What it is
- A **statistical thresholding method (GB2KI)** for SAR ratio images whose two inputs have
  different equivalent numbers of looks (ENL), e.g. Magellan vs future VERITAS/EnVision
  data after resampling. It uses a generalized beta prime model, Kittler–Illingworth
  minimum-error thresholding, entropy-weighted maximum likelihood and multiscale cleanup.
- **It is not a search for real changes.** On Venus it only injects synthetic lava flows into
  a Magellan C1/C3 pair to test the detector. The real-data tests are on Earth (Holuhraun,
  Iceland).

## Magellan details relevant to us
- C1 comes from the USGS **Left-Look** 75 m mosaic and C3 from the USGS **Stereo-Look** 75 m
  mosaic (the same C3 product our screener uses). DN is converted to σ⁰ by undoing the
  Muhleman compression (Campbell 1995).
- Test site: flat lava plain **NE of Idem-Kuva Corona (25°N, 358°E), Western Eistla Regio**,
  chosen for low relief and similar C1/C3 geometry. It uses **only the 4.641 km GTDR**
  topography; the Herrick stereo DEM is **not** used, although the site lies inside it.
- Our screener on an approximate box NE of the corona (26.5–29.5°N, 359.5–2.5°E):
  C3 54%, topo 48%, **median slope 0.45°, 84% < 1°, 99% < 3°**. This agrees with their
  "gentle slopes" description (an independent sanity check of slope_0p1deg.tif).

## Points that bear on the project
1. **Supports the framing.** §5.1–5.2 say slope and local incidence angle are major
   false-detection sources. Their recommended workflow's step 2 is: "pixels affected by
   severe topographic distortion or large local slope should be masked or corrected using
   terrain-dependent scattering models". **That is exactly our screener plus the planned
   Step 4.** They also say change maps are only *candidates* needing morphology and other
   evidence, matching our "morphology first" rule.
2. **Gap we fill.** They explicitly lack topography finer than the GTDR ("coarse resolution
   (4.641 km/pixel) of the available Venus topographic data"), even at a site that Herrick's
   DEM covers. Our slope masks from the stereo DEM are a direct, citable improvement for any
   C1/C3 work in the stereo footprint.
3. **Concrete precedent for a threshold.** In the Earth tests they mask pixels where
   |local − nominal incidence| > 10°. For Step 4, define our mask in *local-incidence*
   terms (slope + aspect relative to the look direction), not slope magnitude alone.
   10° is far looser than our 1° slope; ours reflects the dB-bias table. Report both.
4. **Method for later.** If we ever run real C1/C3 detection, use ratio / log-ratio images
   with a statistical threshold (GB2KI or at least KI/GGKI) instead of simple differencing,
   plus multiscale cleanup. C1 and C3 from Magellan have similar ENL, so the equal-ENL case
   applies there. GB2KI matters most for Magellan-vs-VERITAS/EnVision.
5. **Check their C1 source.** Our 2026-07-27 note says the USGS Left-Look mosaic merges C1
   *and* C3 (so it isn't a clean C1 product). They treat it as C1. In the stereo footprint,
   C1-vs-C3 from those two mosaics could partly compare C3 with itself. Verify from the
   Left-Look mosaic's metadata before relying on either reading. If we ever build C1 images,
   use per-orbit F-BIDRs or a verified C1-only product.
6. **Detectability numbers.** Their detector works well for changes of about +4 dB (intensity
   ×2.5) covering 1–2% of the scene (~100–200 km²). For comparison, the slope-induced false
   brightening from the July table is +0.15 dB at 1° and +2 dB at 10°. So on our flat (<1°)
   ground, slope bias is roughly 25× below that detectable change level.

## Net effect
No change of direction. It **strengthens** the screener's rationale and gives a published
recipe that includes our step. Actions: (a) add local-incidence masking (with aspect) to
Step 4; (b) verify whether the Left-Look mosaic is C1-only; (c) cite it alongside
Bhiravarasu 2026.
