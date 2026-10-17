"""
Stage 4 (v2): Geographic Resampling Change Detection — Maat Mons C1 vs C2

WHAT'S DIFFERENT FROM v1:
  v1 cropped both images by column, but C1 has a 7° swath and C2 has a 1.4° swath.
  Column 110 in the C1 crop and column 110 in the C2 crop represent different
  longitudes everywhere except the center. This made the comparison noisy.

  v2 projects both images onto a COMMON lat-lon geographic grid (0.001°/pixel ≈ 110m).
  Every grid cell at (lat, lon) samples the correct pixel from both C1 and C2,
  so we're always comparing the same point on Venus.

PIPELINE:
  1. Load a latitude band from each orbit (native space)
  2. Destripe each in native space (51-row column-wise median)
  3. Project both onto a common geographic grid via bilinear interpolation
  4. Pair-wise latitude-row offset correction (Option A)
  5. Sigma-scale difference, flag >3σ changes
  6. Cluster analysis, report lat-lon of every significant cluster
"""

import numpy as np
import matplotlib.pyplot as plt
from scipy import ndimage
from scipy.ndimage import map_coordinates
from pathlib import Path

DATA   = Path("data")
OUTPUT = Path("output")
OUTPUT.mkdir(exist_ok=True)

# ── Orbit metadata ────────────────────────────────────────────────────────────
C1_META = {
    "file":      DATA / "orbit_1470_c1_leftlook.img",
    "nrows":     196_812, "ncols": 512,
    "start_lat": 89.38936984, "stop_lat": -51.77569902,
    "start_lon": 186.72380908, "stop_lon": 202.52869651,
    "look": "Left",  "cycle": "C1",  "date": "1991-02-11",
}
C2_META = {
    "file":      DATA / "orbit_3300_c2_rightlook.img",
    "nrows":     121_024, "ncols": 512,
    "start_lat": 6.360200810, "stop_lat": -79.79864721,
    "start_lon": 192.65906064, "stop_lon": 195.82221084,
    "look": "Right", "cycle": "C2", "date": "1991-10-17",
}

# Geographic grid definition
# Only the longitude range where C1 and C2 both have data
LON_MIN = max(min(C1_META["start_lon"], C1_META["stop_lon"]),
              min(C2_META["start_lon"], C2_META["stop_lon"]))  # 192.66°E
LON_MAX = min(max(C1_META["start_lon"], C1_META["stop_lon"]),
              max(C2_META["start_lon"], C2_META["stop_lon"]))  # 195.82°E
LAT_MIN = -1.5   # south of Maat Mons
LAT_MAX =  4.0   # north domes of Maat Mons can extend to ~3-4°N

DEG_PER_PIX = 0.001  # ~111 m/pixel (close to native 75-80 m)

TARGET_LAT, TARGET_LON = 0.9, 194.5  # Maat Mons summit (Phys.org source)

# ── Coordinate helpers ────────────────────────────────────────────────────────
def lat_to_row(lat, m):
    return (m["start_lat"] - lat) / (m["start_lat"] - m["stop_lat"]) * (m["nrows"] - 1)

def lat_to_row_int(lat, m):
    return int(lat_to_row(lat, m))

# ── Step 1: Load latitude bands ───────────────────────────────────────────────
print("=" * 68)
print("STAGE 4 v2 — Geographic Resampling Change Detection  (Maat Mons)")
print("=" * 68)
print(f"\nOrbits: C1-1470 ({C1_META['date']}, {C1_META['look']}-look) vs "
      f"C2-3300 ({C2_META['date']}, {C2_META['look']}-look)")
print(f"Target: {TARGET_LAT}°N, {TARGET_LON}°E  (Maat Mons summit)")
print(f"Geo grid: {LON_MIN:.2f}–{LON_MAX:.2f}°E  ×  {LAT_MIN}–{LAT_MAX}°N  @ {DEG_PER_PIX}°/px\n")

print("Step 1: Load latitude bands from each orbit (with 1° buffer)")

bands = {}
for meta in [C1_META, C2_META]:
    r0 = lat_to_row_int(LAT_MAX + 1.0, meta)
    r1 = lat_to_row_int(LAT_MIN - 1.0, meta)
    r0, r1 = max(0, r0), min(meta["nrows"], r1)
    full = np.fromfile(meta["file"], dtype=np.uint8).reshape(meta["nrows"], meta["ncols"])
    band = full[r0:r1].astype(float)
    band[band == 0] = np.nan
    bands[meta["cycle"]] = {"data": band, "r0": r0, "meta": meta}
    print(f"  {meta['cycle']}: rows {r0:,}–{r1:,}  ({band.shape[0]} rows × 512 cols)")

# ── Step 2: Destripe in native space ─────────────────────────────────────────
print("\nStep 2: Destripe each image in native row/col space (51-row median)")
print("""
  Magellan's pulsed radar creates horizontal brightness stripes (burst pattern).
  We remove this by subtracting a 51-row column-wise median envelope from each
  image while it is still in its native row/col orientation — BEFORE projecting
  to geographic coordinates.  This is important because the stripes are strictly
  horizontal in native space; after geographic projection they would be oblique.
""")

for cyc, b in bands.items():
    img = b["data"]
    filled   = np.where(np.isnan(img), np.nanmedian(img), img)
    envelope = ndimage.median_filter(filled, size=(51, 1))
    ds       = img - envelope + np.nanmedian(img)
    ds[np.isnan(img)] = np.nan
    b["destriped"] = ds
    print(f"  {cyc}: destriped {img.shape[0]}×{img.shape[1]} band — done")

# ── Step 3: Project to geographic grid ───────────────────────────────────────
print("\nStep 3: Project both images onto a common lat-lon geographic grid")
print(f"""
  We define a grid every {DEG_PER_PIX}° in both lat and lon (~{DEG_PER_PIX*111:.0f} m/pixel).
  For each grid point (lat, lon) we look up the corresponding pixel in each
  orbit image and read its brightness via bilinear interpolation.

  This is the key fix vs v1: now every cell (lat_i, lon_j) always compares
  the same point on Venus from C1 and C2, regardless of their different swath
  widths (C1 = 15.8°, C2 = 3.2°).
""")

geo_lons = np.arange(LON_MIN, LON_MAX + DEG_PER_PIX/2, DEG_PER_PIX)
geo_lats = np.arange(LAT_MAX, LAT_MIN - DEG_PER_PIX/2, -DEG_PER_PIX)
print(f"  Grid size: {len(geo_lats)} rows × {len(geo_lons)} cols")
print(f"  Lon range: {geo_lons[0]:.4f} – {geo_lons[-1]:.4f}°E")
print(f"  Lat range: {geo_lats[0]:.4f} – {geo_lats[-1]:.4f}°N")

def project_to_geo(band_ds, meta, r0, geo_lats, geo_lons):
    """
    Project a destriped native-space image band onto a geographic lat-lon grid.
    Uses bilinear interpolation via scipy.ndimage.map_coordinates.

    band_ds : 2D float array, shape (nrows_band, 512), already destriped
    meta    : orbit metadata dict
    r0      : first row of the band within the full orbit image
    geo_lats: 1D array of target latitudes  (descending: north first)
    geo_lons: 1D array of target longitudes (ascending)
    """
    lo = min(meta["start_lon"], meta["stop_lon"])
    hi = max(meta["start_lon"], meta["stop_lon"])

    # For each geo latitude: fractional row index in the band
    # lat_to_row gives the row in the FULL image; subtract r0 to get band index
    row_f = ((meta["start_lat"] - geo_lats) /
             (meta["start_lat"] - meta["stop_lat"]) * (meta["nrows"] - 1) - r0)

    # For each geo longitude: fractional column index in the full-width image
    col_f = (geo_lons - lo) / (hi - lo) * (meta["ncols"] - 1)

    # Build 2-D grids (nlats × nlons)
    row_grid = row_f[:, np.newaxis] * np.ones(len(geo_lons))  # broadcast
    col_grid = np.ones(len(geo_lats))[:, np.newaxis] * col_f  # broadcast

    # Replace NaN in band with 0 so map_coordinates can interpolate
    img_fill = np.where(np.isnan(band_ds), 0.0, band_ds)

    # Bilinear interpolation (order=1)
    out = map_coordinates(
        img_fill,
        [row_grid.ravel(), col_grid.ravel()],
        order=1, mode='constant', cval=0.0
    ).reshape(len(geo_lats), len(geo_lons))

    out = out.astype(np.float64)

    # Mask pixels where the band had NaN  →  map_coordinates gave 0 there
    # We detect these by finding 0-valued output where the fill-image was also 0
    # Better: mask points outside the valid row/col range
    valid = ((row_grid >= 0) & (row_grid < band_ds.shape[0] - 1) &
             (col_grid >= 0) & (col_grid < meta["ncols"] - 1))
    out[~valid] = np.nan

    # Any pixel that came from a zero (masked) source pixel → NaN
    # Detect: interpolated value is 0 AND the source wasn't zero (unlikely in SAR)
    # Simple rule: < 0.5 = was masked (SAR is uint8, minimum non-zero is 1)
    out[out < 0.5] = np.nan

    return out

geo = {}
for cyc, b in bands.items():
    print(f"  Projecting {cyc} ...", flush=True)
    g = project_to_geo(b["destriped"], b["meta"], b["r0"], geo_lats, geo_lons)
    geo[cyc] = g
    n_valid = (~np.isnan(g)).sum()
    print(f"  {cyc} projected: {n_valid:,} valid pixels  ({100*n_valid/g.size:.0f}%)")

# ── Step 4: Pair-wise row correction (Option A) ───────────────────────────────
print("\nStep 4: Pair-wise latitude-row offset correction  [Option A]")
print("""
  Even after destriping, residual burst-timing differences between C1 and C2
  create horizontal stripes in the difference image.  We compute the per-row
  median of (C1 - C2) and subtract it from C1 before taking the final diff.
  A genuine vent change (~20 px across) cannot bias a row median over 3160 columns.
""")

valid = (~np.isnan(geo["C1"])) & (~np.isnan(geo["C2"]))
print(f"  Overlap: {valid.sum():,} pixels  ({100*valid.sum()/valid.size:.0f}%)")

# Normalize both to zero-mean, unit-std using the overlap region
c1_med = np.nanmedian(geo["C1"][valid])
c1_std = np.nanstd(geo["C1"][valid])
c2_med = np.nanmedian(geo["C2"][valid])
c2_std = np.nanstd(geo["C2"][valid])

c1_norm = (geo["C1"] - c1_med) / (c1_std + 1e-9)
c2_norm = (geo["C2"] - c2_med) / (c2_std + 1e-9)

raw_diff = c1_norm - c2_norm
raw_diff[~valid] = np.nan

row_offsets = np.nanmedian(raw_diff, axis=1)
row_offsets_safe = np.where(np.isnan(row_offsets), 0.0, row_offsets)
row_offsets_smooth = ndimage.median_filter(row_offsets_safe, size=5)

print(f"  Row offset range: {row_offsets_smooth.min():.4f} to {row_offsets_smooth.max():.4f} σ")

c1_corrected = c1_norm - row_offsets_smooth[:, np.newaxis]

# ── Step 5: Difference, flag, cluster ────────────────────────────────────────
print("\nStep 5: Compute difference, flag >3σ, cluster analysis")

diff = c1_corrected - c2_norm
diff[~valid] = np.nan

valid_final = valid & ~np.isnan(diff)
diff_vals   = diff[valid_final]
diff_mu, diff_sig = diff_vals.mean(), diff_vals.std()
thr = 3.0 * diff_sig

change_mask = (np.abs(diff - diff_mu) > thr) & valid_final

n_ch = change_mask.sum()
pct  = 100 * n_ch / valid.sum()
print(f"  Difference: mean={diff_mu:.5f}, σ={diff_sig:.5f}")
print(f"  3σ threshold: ±{thr:.5f}")
print(f"  Flagged: {n_ch:,}  ({pct:.2f}%)")
print(f"  Expected by noise: {0.0027*valid.sum():,.0f}  (0.27%)")

labeled, n_labels = ndimage.label(change_mask)
cluster_sizes = np.array(ndimage.sum(change_mask, labeled, range(1, n_labels+1)))
sig_idx = np.where(cluster_sizes >= 5)[0] + 1
sig_mask = np.isin(labeled, sig_idx)

print(f"\n  Connected clusters total: {n_labels}")
print(f"  Clusters ≥5 pixels:       {len(sig_idx)}")

# Report lat-lon of top clusters
if len(sig_idx) > 0:
    top = sorted(zip(cluster_sizes[sig_idx-1], sig_idx), reverse=True)[:20]
    print(f"\n  Top clusters (lat-lon coordinates on Venus):")
    print(f"  {'Rank':>4} {'Px':>6} {'Lat(°N)':>9} {'Lon(°E)':>9}  Dist to summit")
    print(f"  {'-'*55}")
    for rank, (sz, cid) in enumerate(top, 1):
        ys, xs = np.where(labeled == cid)
        lat_c = geo_lats[int(ys.mean())]
        lon_c = geo_lons[int(xs.mean())]
        dist_lat = lat_c - TARGET_LAT
        dist_lon = lon_c - TARGET_LON
        dist_km  = np.sqrt((dist_lat*111)**2 + (dist_lon*111*np.cos(np.radians(TARGET_LAT)))**2)
        print(f"  {rank:>4} {sz:>6.0f}  {lat_c:>+9.4f}  {lon_c:>9.4f}  {dist_km:5.1f} km")

# ── Step 6: Visualize ─────────────────────────────────────────────────────────
print("\nStep 6: Generating figures ...")

# Determine column and row of summit on geo grid
summit_col = np.argmin(np.abs(geo_lons - TARGET_LON))
summit_row = np.argmin(np.abs(geo_lats - TARGET_LAT))

ext = [geo_lons[0], geo_lons[-1], geo_lats[-1], geo_lats[0]]  # left,right,bot,top

def pv(arr, lo=2, hi=98):
    v = arr[~np.isnan(arr)]
    return (np.percentile(v, lo), np.percentile(v, hi)) if len(v) else (0, 1)

def mark(ax, col=summit_col, row=summit_row, lons=geo_lons, lats=geo_lats):
    ax.axhline(geo_lats[row], color="red", lw=0.8, alpha=0.55)
    ax.axvline(geo_lons[col], color="red", lw=0.8, alpha=0.55)
    ax.plot(geo_lons[col], geo_lats[row], "r+", ms=14, mew=2)

def style(ax, title):
    ax.set_title(title, color="white", fontsize=9, pad=5)
    ax.set_xlabel("Longitude (°E)", color="#888", fontsize=7)
    ax.set_ylabel("Latitude (°N)", color="#888", fontsize=7)
    ax.tick_params(colors="#888", labelsize=7)
    for s in ax.spines.values(): s.set_edgecolor("#333")

# Figure 1: 2×4 pipeline overview
fig1, axs = plt.subplots(2, 4, figsize=(22, 12))
fig1.patch.set_facecolor("#0c0c0c")
plt.subplots_adjust(hspace=0.28, wspace=0.22)

panels = [
    (axs[0,0], geo["C1"],              f"C1 Projected  ({C1_META['date']}, Left)",  "gray",  False),
    (axs[0,1], geo["C2"],              f"C2 Projected  ({C2_META['date']}, Right)", "gray",  False),
    (axs[0,2], c1_norm,                "C1 Normalized",                              "gray",  False),
    (axs[0,3], c2_norm,                "C2 Normalized",                              "gray",  False),
    (axs[1,0], raw_diff,               "Difference BEFORE row correction",            "bwr",   True),
    (axs[1,1], diff,                   "Difference AFTER  row correction",            "bwr",   True),
    (axs[1,2], change_mask.astype(float), "Change Mask  (>3σ)",                      "Reds",  False),
    (axs[1,3], None,                   "Per-row Offset Profile",                      None,    False),
]

for ax, img, title, cmap, sym in panels:
    ax.set_facecolor("#1a1a1a")
    if img is None:
        ax.plot(row_offsets_smooth, geo_lats, color="#4af", lw=1.2)
        ax.axvline(0,           color="#888", lw=0.7, ls="--")
        ax.axhline(TARGET_LAT,  color="red",  lw=0.8, alpha=0.5)
        ax.set_xlabel("Offset (σ)", color="#888", fontsize=7)
        ax.set_ylabel("Latitude (°N)", color="#888", fontsize=7)
        ax.tick_params(colors="#888", labelsize=7)
        ax.set_title("Burst Offset Removed\n(Step 4 correction profile)",
                     color="white", fontsize=9, pad=5)
        for s in ax.spines.values(): s.set_edgecolor("#333")
        continue

    if sym:
        v = np.nanpercentile(np.abs(img[valid_final]), 97)
        ax.imshow(img, cmap=cmap, vmin=-v, vmax=v, aspect="auto",
                  extent=ext, interpolation="nearest")
    else:
        lo, hi = pv(img)
        ax.imshow(img, cmap=cmap, vmin=lo, vmax=hi, aspect="auto",
                  extent=ext, interpolation="nearest")
    mark(ax)
    style(ax, title)

fig1.suptitle(
    f"Maat Mons — C1 ({C1_META['date']}) vs C2 ({C2_META['date']})  |  "
    f"Geographic grid  |  Flagged: {n_ch:,} ({pct:.2f}%)",
    color="white", fontsize=11, y=1.00
)
fig1.text(0.01, 0.002,
    f"Red + = Maat Mons ({TARGET_LAT}°N, {TARGET_LON}°E)  |  "
    "bwr diff: red=C1 brighter, blue=C2 brighter  |  "
    f"Geo grid: {DEG_PER_PIX}°/px  |  Both images projected to same lat-lon",
    color="#777", fontsize=7.5)

out1 = OUTPUT / "stage4geo_pipeline.png"
plt.savefig(out1, dpi=130, bbox_inches="tight", facecolor=fig1.get_facecolor())
plt.close()
print(f"  Saved: {out1}")

# Figure 2: Zoom around summit  (±1.5° = ±165 km)
ZOOM_DEG = 1.5
z_lat_lo = TARGET_LAT - ZOOM_DEG
z_lat_hi = TARGET_LAT + ZOOM_DEG
z_lon_lo = TARGET_LON - ZOOM_DEG * 0.5
z_lon_hi = TARGET_LON + ZOOM_DEG * 0.5

zr0 = np.searchsorted(-geo_lats, -z_lat_hi)
zr1 = np.searchsorted(-geo_lats, -z_lat_lo)
zc0 = np.searchsorted(geo_lons, z_lon_lo)
zc1 = np.searchsorted(geo_lons, z_lon_hi)

zext = [geo_lons[zc0], geo_lons[min(zc1, len(geo_lons)-1)],
        geo_lats[min(zr1, len(geo_lats)-1)], geo_lats[zr0]]

def zm(arr): return arr[zr0:zr1, zc0:zc1]

fig2, axs2 = plt.subplots(1, 4, figsize=(22, 6))
fig2.patch.set_facecolor("#0c0c0c")
plt.subplots_adjust(wspace=0.22)

z_panels = [
    (axs2[0], zm(c1_norm),              f"C1  ({C1_META['date']})", "gray", False),
    (axs2[1], zm(c2_norm),              f"C2  ({C2_META['date']})", "gray", False),
    (axs2[2], zm(diff),                  "Difference  (C1 − C2)", "bwr",  True),
    (axs2[3], zm(sig_mask.astype(float)), "Change Mask  ≥5px clusters", "Reds", False),
]

for ax, img, title, cmap, sym in z_panels:
    ax.set_facecolor("#1a1a1a")
    if sym:
        v = max(abs(np.nanpercentile(img[~np.isnan(img)], 2)),
                abs(np.nanpercentile(img[~np.isnan(img)], 98))) if (~np.isnan(img)).any() else 1
        ax.imshow(img, cmap=cmap, vmin=-v, vmax=v, aspect="auto",
                  extent=zext, interpolation="nearest")
    else:
        lo, hi = pv(img)
        ax.imshow(img, cmap=cmap, vmin=lo, vmax=hi, aspect="auto",
                  extent=zext, interpolation="nearest")
    ax.axhline(TARGET_LAT, color="red", lw=1, alpha=0.6)
    ax.axvline(TARGET_LON, color="red", lw=1, alpha=0.6)
    ax.plot(TARGET_LON, TARGET_LAT, "r+", ms=16, mew=2)
    style(ax, title)

fig2.suptitle(
    f"Maat Mons Region  ±{ZOOM_DEG}° lat × ±{ZOOM_DEG*0.5}° lon  |  "
    f"{len(sig_idx)} clusters ≥5px  |  Geographic resampling (v2)",
    color="white", fontsize=12, y=1.02
)

out2 = OUTPUT / "stage4geo_zoom.png"
plt.savefig(out2, dpi=150, bbox_inches="tight", facecolor=fig2.get_facecolor())
plt.close()
print(f"  Saved: {out2}")

# Figure 3: Tight zoom — just the vent region (±0.5° = ±55km)
TIGHT_DEG = 0.5
tr0 = np.searchsorted(-geo_lats, -(TARGET_LAT + TIGHT_DEG))
tr1 = np.searchsorted(-geo_lats, -(TARGET_LAT - TIGHT_DEG))
tc0 = np.searchsorted(geo_lons, TARGET_LON - TIGHT_DEG * 0.5)
tc1 = np.searchsorted(geo_lons, TARGET_LON + TIGHT_DEG * 0.5)
text = [geo_lons[tc0], geo_lons[min(tc1, len(geo_lons)-1)],
        geo_lats[min(tr1, len(geo_lats)-1)], geo_lats[tr0]]

def tz(arr): return arr[tr0:tr1, tc0:tc1]

fig3, axs3 = plt.subplots(1, 4, figsize=(22, 7))
fig3.patch.set_facecolor("#0c0c0c")
plt.subplots_adjust(wspace=0.22)

t_panels = [
    (axs3[0], tz(c1_norm),              f"C1  ({C1_META['date']}, Left)",  "gray", False),
    (axs3[1], tz(c2_norm),              f"C2  ({C2_META['date']}, Right)", "gray", False),
    (axs3[2], tz(diff),                  "Difference  (C1 − C2)",          "bwr",  True),
    (axs3[3], tz(sig_mask.astype(float)), "Clusters ≥5px",                 "Reds", False),
]

for ax, img, title, cmap, sym in t_panels:
    ax.set_facecolor("#1a1a1a")
    if sym:
        v = max(abs(np.nanpercentile(img[~np.isnan(img)], 2)),
                abs(np.nanpercentile(img[~np.isnan(img)], 98))) if (~np.isnan(img)).any() else 1
        ax.imshow(img, cmap=cmap, vmin=-v, vmax=v, aspect="auto",
                  extent=text, interpolation="nearest")
    else:
        lo, hi = pv(img)
        ax.imshow(img, cmap=cmap, vmin=lo, vmax=hi, aspect="auto",
                  extent=text, interpolation="nearest")
    ax.axhline(TARGET_LAT, color="red", lw=1, alpha=0.6)
    ax.axvline(TARGET_LON, color="red", lw=1, alpha=0.6)
    ax.plot(TARGET_LON, TARGET_LAT, "r+", ms=18, mew=2)
    style(ax, title)

fig3.suptitle(
    f"Tight zoom  ±{TIGHT_DEG}° lat × ±{TIGHT_DEG*0.5}° lon  ({TIGHT_DEG*111:.0f} km)  |  "
    f"Herrick vent should be within ~50 km of red +",
    color="white", fontsize=12, y=1.02
)

out3 = OUTPUT / "stage4geo_tight.png"
plt.savefig(out3, dpi=150, bbox_inches="tight", facecolor=fig3.get_facecolor())
plt.close()
print(f"  Saved: {out3}")

# ── Summary ───────────────────────────────────────────────────────────────────
print("\n" + "=" * 68)
print("STAGE 4 v2 COMPLETE")
print("=" * 68)
print(f"""
Output files:
  {out1}  — 2×4 pipeline overview
  {out2}  — ±{ZOOM_DEG}° regional zoom
  {out3}  — ±{TIGHT_DEG}° tight zoom near summit

Key stats:
  Geographic grid:  {len(geo_lats)} × {len(geo_lons)} pixels
  Valid overlap:    {valid.sum():,} pixels
  Flagged at >3σ:  {n_ch:,}  ({pct:.2f}%)
  Expected noise:  {int(0.0027*valid.sum()):,}  (0.27%)
  Clusters ≥5px:   {len(sig_idx)}

What to look for:
  • "Difference BEFORE/AFTER row correction": stripes should collapse AFTER.
  • Tight zoom clusters within ±50 km of the red + (Herrick vent location).
  • The Herrick vent change: ~20×20 px bright cluster in C2 not in C1
    (lava filling a pit = C2 brighter than C1 at that spot → blue in bwr diff).
  • Check the cluster lat-lon printout above for anything within 30 km of summit.
""")
