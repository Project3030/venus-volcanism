# Venus Volcanism — session summary (2026-07-15) and next-session prompt

## Summary of this session

**Task 1 (find/download C3 orbit over Maat Mons) is impossible — closed.**
- Orbit 4843 doesn't exist; neighbor 4844 (left-look, 1992-05-14) covers 146–156°E, not 194.5°E.
- The old drift estimate (−0.133°/orbit westward) was wrong. Verified from 5+ PDS
  labels: longitude INCREASES ~0.201°/orbit (= 360° / 1789 orbits per Venus rotation).
  Model: **orbit ≈ 4844 + (lon°E − 150.8) / 0.201** (lon near equator, wrap mod 360).
- Magellan hit superior conjunction mid-June 1992: orbits 4985–5163 were never
  acquired. At Maat's latitude, C3 coverage jumps from ~177°E (orbit 4984) to
  ~215°E (orbit 5165). **All of Atla Regio (Maat, Sapas, Ozza) has NO Cycle 3
  data.** This is why Herrick & Hensley used C1 vs C2 for Maat.
- Second gap: orbits 5300–5599 missing (transmitter problems) → no ~243–303°E.
- Full evidence tables: notes/c3_coverage_findings.md

**Alternative targets verified to have C1+C3 coverage:**
1. **Dione Regio — Ushas Mons (24.3°S, 324.6°E) + Innini Mons (~34.6°S, 328.5°E)
   — RECOMMENDED.** C3 orbits 5706–5708 confirmed (left-look, 1992-09-08,
   ~16°N–43°S, 322–332°E). Also has VIRTIS emissivity anomalies (independent
   evidence of recent volcanism) and is visible to Earth-based Arecibo radar
   (1988/2012/2015/2017/2020 maps on PDS) for a possible 30-yr follow-up.
2. Tepev Mons, Bell Regio (29.8°N, 45°E) — C3 orbit ~4341 (4318 verified nearby).
3. Gula Mons (21.9°N, 357.8°E) — C3 ~orbit 4083; risk Sulcanese already covered it.

**Target not yet chosen by user** (Dione Regio recommended). Nothing downloaded
this session. Also discussed non-Magellan data: only Magellan works for
1990s change detection; VIRTIS + Arecibo are targeting/corroboration tools.

---

## PROMPT FOR NEXT SESSION (copy-paste below the line)

---

I'm investigating active volcanism on Venus with NASA Magellan SAR data
(novice citizen scientist — explain concepts as we go). Project dir:
/Users/kt/venus-volcanism/. Read notes/c3_coverage_findings.md and
notes/next_session_prompt.md for full context.

Method: Sulcanese et al. (2024) style change detection comparing Magellan
Cycle 1 vs Cycle 3 (both left-looking, 1991 vs 1992) with my working pipeline
stage4_geo.py (geographic resampling onto a 0.001°/pixel grid, bilinear
interpolation, per-latitude-row offset correction, 3σ change flagging).

DECIDED LAST SESSION: Maat Mons is impossible (no C3 data exists — superior
conjunction gap covers 177–215°E). New target: **Dione Regio — Ushas Mons
(24.3°S, 324.6°E) and Innini Mons (~34.6°S, 328.5°E)** [change here if I
picked differently].

Key verified facts:
- Orbit→longitude model: orbit ≈ 4844 + (lon°E − 150.8)/0.201 within C3
  (anchor: orbit 4844 left-look at ~151°E near equator). Longitude increases
  with orbit number. Same 0.201°/orbit rate applies in C1
  (anchor: C1 orbit 1470, 1991-02-11, left-look, lon 186.72–202.53°E).
- C3 orbits 5706–5708 confirmed left-looking, 1992-09-08, lat ~16°N–43°S,
  lon 322–332°E. Ushas needs ~orbit 5687; Innini ~5706.
- C1 orbit estimate for 324.6°E: ~1470 + (324.6−194.6)/0.201 ≈ orbit 2117.
- Strip longitude varies with latitude within one orbit — always read the
  label's start/stop lat AND lon and interpolate to the target latitude;
  comparing strips with different latitude spans gave a wrong drift rate before.
- PDS URL patterns (some orbits are v2, some numbers missing — probe the
  directory listing first):
  Dir:   https://pds-geosciences.wustl.edu/mgn/urn-nasa-pds-magellan_fbidr/data/orbits_XX00_to_XX99/
  Label: .../fbidr_NNNN_vN/fbidr_NNNN_vN_eq.xml
  Data:  .../fbidr_NNNN_vN/fbidr_NNNN_vN_eq_data.img (~50–100 MB)

Tasks, in order:
1. Find the exact C3 orbit(s) whose swath crosses Ushas Mons at 24.3°S,
   324.6°E (start near 5687, interpolate label lon to −24.3° lat; also find
   the Innini orbit near 5706).
2. Find the matching C1 orbit(s) covering the same longitudes (start near
   2117; C1 ran Sep 1990 – May 1991, left-looking).
3. Download both .img files to /Users/kt/venus-volcanism/data/ with names
   like orbit_NNNN_c1_leftlook.img / orbit_NNNN_c3_leftlook.img, and record
   each orbit's nrows, start/stop lat/lon from the XML labels.
4. Update stage4_geo.py: point the second-image meta block at the C3 file
   with its label metadata (rename C2→C3, fix dates), point the C1 block at
   the new C1 orbit.
5. Run stage4_geo.py and generate change-detection images for
   Ushas/Innini Mons, Feb-ish 1991 vs Sep 1992.

Existing data: data/orbit_1470_c1_leftlook.img (C1, 186–202°E — wrong
longitude for Dione Regio, keep for reference) and a C2 orbit 3300 file
(right-look, unused).
