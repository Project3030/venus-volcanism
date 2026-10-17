# Reading list — Dione Regio prep (compiled 2026-07-15)

## ⚠️ Read first: the method you're replicating is now disputed
- **"Challenges to detecting present-day volcanism on Venus"** — Nature Astronomy
  (2026), Imperial College team. Argues the Sulcanese et al. (2024) Sif Mons /
  Niobe backscatter changes are explained by different radar **incidence angles**
  between cycles (a slope facing the radar in one cycle faces away in another),
  not new lava. https://www.nature.com/articles/s41550-026-02832-7
- **Reply by Sulcanese et al.** — their defense.
  https://www.nature.com/articles/s41550-026-02833-6
- Press summary (easier entry point):
  https://www.imperial.ac.uk/news/articles/engineering/earth-science/2026/research-casts-doubt-on-claims-of-present-day-volcanism-on-venus/
- Implication for this project: C1 vs C3 shares a look DIRECTION but not
  necessarily the same incidence ANGLE. Must extract incidence angle from both
  orbits' labels/linemeta and address it in stage4_geo.py analysis; strongest
  evidence = morphological change (new flow outlines), not brightness change.

## The change-detection literature (read in order)
1. Herrick & Hensley (2023), Science — Maat Mons vent change, C1 vs C2, manual.
   https://www.science.org/doi/10.1126/science.abm7735
2. Sulcanese, Mitri & Milillo (2024), Nature Astronomy — the C1-vs-C3 method.
   https://www.nature.com/articles/s41550-024-02272-1
3. The 2026 Challenge + Reply above.
4. Review: "Assessing the evidence for active volcanism on Venus" (2025).
   https://www.sciencedirect.com/science/article/pii/S0009281925000716
   (also NTRS: https://ntrs.nasa.gov/citations/20250008032)
5. Optional forward-looking: "Detecting surface change on Venus from Magellan
   and VERITAS radar images" (Icarus, 2023).
   https://www.sciencedirect.com/science/article/abs/pii/S0019103523003500

## Dione Regio specifically
- Smrekar et al. (2010), Science — VIRTIS 1.02-µm emissivity anomalies at Imdr,
  Themis, **Dione** Regiones = geologically recent hotspot volcanism. The paper
  that makes Dione a "recently active" candidate.
  https://www.researchgate.net/publication/43080103_Recent_hotspot_volcanism_on_Venus_from_VIRTIS_emissivity_data
- Campbell et al. (2017), JGR Planets — radar-bright diffuse summit deposits on
  **Innini and Hathor** interpreted as young pyroclastic deposits; notes Ushas
  lacks them. https://agupubs.onlinelibrary.wiley.com/doi/10.1002/2017JE005299
  (open access: https://pmc.ncbi.nlm.nih.gov/articles/PMC6839737/)
- Brossier & Gilmore (2021), "Low radar emissivity signatures on Venus volcanoes
  and coronae" — relative flow ages/composition incl. Dione Regio; notes high-
  emissivity young flows radiating from Hathor and Innini summits.
  https://pmc.ncbi.nlm.nih.gov/articles/PMC7934947/
- Ganesh et al. (2022), JGR Planets — backscatter/emissivity models of proposed
  pyroclastic deposits (how to interpret the radar signatures).
  https://agupubs.onlinelibrary.wiley.com/doi/full/10.1029/2022JE007318
- USGS 1:5M geologic quadrangle maps (free PDFs + pamphlets explaining every
  unit — great novice resource): the **Nepthys Mons quadrangle (V-54)** covers
  25–50°S, 300–330°E = Innini + Hathor; Ushas (24.3°S) is just over the border
  in the quad to the north. Neighboring context: Lavinia Planitia V-55
  (https://pubs.usgs.gov/imap/i2684/), Themis Regio V-53
  (https://pubs.usgs.gov/sim/3165/). Browse all at https://astrogeology.usgs.gov

## Radar/Magellan fundamentals (novice essentials)
- **"Guide to Magellan Image Interpretation"**, Ford et al., JPL Publication
  93-24 (1993). Free NASA book; THE primer on reading Magellan SAR images —
  incidence angle, foreshortening, bright/dark meanings, artifacts. Read the
  radar-basics and volcanism chapters before touching the new data.
- PDS4 magellan_fbidr bundle docs (in the archive root: document/ folder) —
  describes the exact files being downloaded, incl. the linemeta.csv
  (per-line geometry — where incidence angle info lives).
