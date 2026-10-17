# Cycle 3 coverage findings — Task 1 result (2026-07-15)

## Bottom line
**There is no Cycle 3 left-looking FBIDR coverage of Maat Mons (0.9°N, 194.5°E).**
The planned C1-vs-C3 change detection at Maat Mons cannot be done — the data was
never acquired, not just missing from the archive.

## Why
Magellan passed through **superior conjunction** (Venus behind the Sun as seen
from Earth) in mid-June 1992. No radar data could be downlinked for ~3.5 weeks.
Because Venus rotates only once per 243 Earth days, each longitude gets imaged
exactly once per mapping cycle — so longitudes that came under the orbit track
during conjunction were simply never imaged in Cycle 3.

Verified from PDS4 XML labels (pds-geosciences.wustl.edu, magellan_fbidr bundle):

| Orbit | Date | Look | Latitude range | Longitude range |
|-------|------|------|----------------|-----------------|
| 4844 (v2) | 1992-05-14 | Left | 42.7°N – 44.1°S | 146.2 – 155.7°E |
| 4984 (v1) | 1992-06-02 | Left | 43.2°N – 2.0°S | 174.2 – 177.4°E |
| — gap: orbits 4985–5163 do not exist (superior conjunction) — |
| 5164 (v1) | 1992-06-26 | Left | 7.0°S – 51.2°S | 215.7 – 225.1°E |
| 5165 (v1) | 1992-06-27 | Left | 0.9°N – 51.3°S | 214.9 – 225.3°E |

At Maat Mons' latitude (0.9°N), C3 coverage ends at **~177°E** and resumes at
**~215°E**. The hole (~177–215°E) contains **all of Atla Regio**:
- Maat Mons (0.9°N, 194.5°E) — in the hole
- Sapas Mons (8.5°N, 188.3°E) — in the hole
- Ozza Mons (4.5°N, ~201°E) — in the hole
- Idunn Mons (46°S, 214.5°E) — just misses (needs ~orbit 5117; first available
  post-gap strip at 46°S starts near 224°E)

This is consistent with the literature: Herrick & Hensley (2023) had to use
C1 vs C2 (opposite look directions, manual comparison) for their Maat Mons vent
discovery — because C3 never imaged it. Sulcanese et al. (2024) worked at
Sif Mons and Niobe Planitia, both inside C3 coverage.

## Second archive gap
Orbits **5300–5599** are also absent (known Magellan Cycle 3 transmitter
problems, mid-July – late Aug 1992). Estimated longitude hole at low latitude:
~243–303°E (rules out e.g. Themis Regio, ~284°E).

## Corrected orbit→longitude model (empirical, verified against 5 labels)
Longitude **increases** with orbit number (the old −0.133°/orbit westward
estimate was wrong — it came from comparing strips with different latitude
spans):

    orbit ≈ 4844 + (lon_E − 150.8) / 0.201        (lon at ~0.9°N; wrap mod 360)

Physics check: Venus sidereal rotation 243.02 d ÷ Magellan period 3.26 h
= 1789 orbits/rotation → 360/1789 = 0.201°/orbit. Matches the label data
(4844→4984: 26°/140 orbits = 0.19; 4844→5706-ish anchors consistent).

## C3 left-look coverage bands (approx, at low latitude)
- **Band A** (orbits ~3960–4984, Jan 24 – Jun 2, 1992): ~330°E east through 0°
  to ~177°E. Latitude span varies by orbit (e.g. 4318: 76.8°N–13.5°N;
  4844: 42.7°N–44.1°S).
- **Band B** (orbits 5164–5299, Jun 26 – ~Jul 13, 1992): ~215→242°E,
  latitudes ~0.9°N–51°S only.
- **Band C** (orbits 5600–5747, ~Aug 20 – Sep 1992): ~303→332°E,
  similar southern-hemisphere latitudes (e.g. 5708: 16.8°N–42.6°S).

## Viable alternative targets with confirmed C3 coverage
Verified by fetching real labels:
- **Tepev Mons, Bell Regio (29.8°N, 45°E)** — Band A. Orbit 4318 (1992-03-04,
  left-look) covers 76.8–13.5°N, 34.8–42.4°E; the strip through 45°E at 29.8°N
  is ~orbit 4341. Volcanic rise, not in Sulcanese et al.
- **Ushas Mons (24.3°S, 324.6°E) and Innini Mons (~34.6°S, 328.5°E), Dione
  Regio** — Band C. Orbits 5706–5708 (1992-09-08, left-look) cover
  ~16°N–43°S, 322–332°E. Dione Regio has VIRTIS thermal-emissivity anomalies
  suggesting geologically recent volcanism — scientifically attractive.
- **Gula Mons (21.9°N, 357.8°E)** — Band A (~orbit 4083), right next to
  Sulcanese's Sif Mons site; risk that they already examined it.

Next step if a target is chosen: find the exact C3 orbit(s) with the model
above, then find the matching C1 orbit over the same longitude, then download
both and update stage4_geo.py metadata.

## URL pattern notes (confirmed)
- Some orbits are v2 not v1; some orbit numbers are missing entirely.
  Always probe the directory listing / try v1 then v2.
- Directory listing of a range:
  https://pds-geosciences.wustl.edu/mgn/urn-nasa-pds-magellan_fbidr/data/orbits_XX00_to_XX99/
