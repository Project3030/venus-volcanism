"""
Stage 4: Change Detection — Maat Mons C1 vs C2 with Pair-wise Burst Correction

PIPELINE:
  1. Load + crop to Maat Mons latitude band
  2. Individual destripe (51-row median envelope)
  3. Cross-correlation alignment (constrained to expected shift)
  4. Resample both to common lat grid
  5. Pair-wise row correction  <-- Option A key fix
  6. Sigma-scale difference, flag >3σ changes
  7. Visualize full overview + zoomed summit
"""

import numpy as np
import matplotlib.pyplot as plt
from scipy import ndimage, signal
from pathlib import Path

DATA   = Path("data")
OUTPUT = Path("output")
OUTPUT.mkdir(exist_ok=True)

# ── Orbit metadata from XML labels ───────────────────────────────────────────
C1_META = {
    "file":      DATA / "orbit_1470_c1_leftlook.img",
    "nrows":     196_812, "ncols": 512,
    "start_lat": 89.38936984, "stop_lat": -51.77569902,
    "start_lon": 186.72380908, "stop_lon": 202.52869651,
    "look": "Left",  "cycle": "C1",
}
C2_META = {
    "file":      DATA / "orbit_3300_c2_rightlook.img",
    "nrows":     121_024, "ncols": 512,
    "start_lat": 6.360200810, "stop_lat": -79.79864721,
    "start_lon": 192.65906064, "stop_lon": 195.82221084,
    "look": "Right", "cycle": "C2",
}

TARGET_LAT, TARGET_LON = 0.5, 194.5
CROP_LAT  = 1.5   # degrees above/below target
CROP_COLS = 220   # columns to cut (centered on Maat Mons column)

# ── Coordinate helpers ────────────────────────────────────────────────────────
def lat_to_row(lat, m):
    return int((m["start_lat"] - lat) / (m["start_lat"] - m["stop_lat"]) * (m["nrows"] - 1))

def lon_to_col(lon, m):
    lo = min(m["start_lon"], m["stop_lon"])
    hi = max(m["start_lon"], m["stop_lon"])
    return int(np.clip((lon - lo) / (hi - lo) * (m["ncols"] - 1), 0, m["ncols"] - 1))

# ── Step 1: Load and crop ─────────────────────────────────────────────────────
print("=" * 62)
print("STAGE 4 — Maat Mons Change Detection  (Option A destripe)")
print("=" * 62)
print(f"\nStep 1: Crop to {TARGET_LAT}°N, {TARGET_LON}°E ± {CROP_LAT}°")

crops = {}
for meta in [C1_META, C2_META]:
    r0 = lat_to_row(TARGET_LAT + CROP_LAT, meta)
    r1 = lat_to_row(TARGET_LAT - CROP_LAT, meta)
    cc = lon_to_col(TARGET_LON, meta)
    cl = max(0, cc - CROP_COLS // 2)
    cr = min(meta["ncols"], cc + CROP_COLS // 2)

    full = np.fromfile(meta["file"], dtype=np.uint8).reshape(meta["nrows"], meta["ncols"])
    crop = full[r0:r1, cl:cr].astype(float)
    crop[crop == 0] = np.nan

    lo = min(meta["start_lon"], meta["stop_lon"])
    hi = max(meta["start_lon"], meta["stop_lon"])
    lats = np.linspace(TARGET_LAT + CROP_LAT, TARGET_LAT - CROP_LAT, crop.shape[0])
    lons = np.linspace(lo, hi, meta["ncols"])[cl:cr]

    print(f"  {meta['cycle']}: rows {r0:,}–{r1:,}, cols {cl}–{cr}, "
          f"center col {cc} ({100*cc/511:.0f}% across swath)")
    crops[meta["cycle"]] = {"data": crop, "lats": lats, "lons": lons,
                             "meta": meta, "col_center": cc, "col_left": cl}

# ── Step 2: Individual destripe ───────────────────────────────────────────────
print("\nStep 2: Individual destripe (51-row column-wise median envelope)")
print("""
  Each Magellan radar burst is slightly brighter or darker than its neighbors.
  The 51-row median filter estimates this 'burst envelope' per column and removes
  it — without touching the across-swath (column-to-column) terrain signal.
""")
for cycle, c in crops.items():
    img = c["data"]
    filled = np.where(np.isnan(img), np.nanmedian(img), img)
    envelope = ndimage.median_filter(filled, size=(51, 1))
    ds = img - envelope + np.nanmedian(img)
    ds[np.isnan(img)] = np.nan
    c["destriped"] = ds
    print(f"  {cycle}: {img.shape[0]}×{img.shape[1]} — done")

# ── Step 3: Column shift via cross-correlation ────────────────────────────────
print("\nStep 3: Find best column shift (constrained NCC on gradient images)")
print("""
  C1 and C2 imaged Maat Mons from different orbital positions, so the same
  terrain feature appears at different column positions in each image.
  We use the gradient magnitude (edges rather than brightness) because C1 and C2
  are brightness-inverted on slopes — but edges are at the same locations.
""")

def grad_mag(img):
    v = np.nan_to_num(img, nan=0.0)
    return np.sqrt(ndimage.sobel(v, axis=1)**2 + ndimage.sobel(v, axis=0)**2)

def norm_for_corr(a):
    return (a - a.mean()) / (a.std() + 1e-9)

c1_edge = grad_mag(crops["C1"]["destriped"])
c2_edge = grad_mag(crops["C2"]["destriped"])

h1, h2 = c1_edge.shape[0], c2_edge.shape[0]
nr = min(h1 // 3, h2 // 3)
s1 = norm_for_corr(c1_edge[h1//3: h1//3+nr].mean(axis=0))
s2 = norm_for_corr(c2_edge[h2//3: h2//3+nr].mean(axis=0))

corr = signal.correlate(s1, s2, mode="full")
expected = crops["C2"]["col_center"] - crops["C1"]["col_center"]
center = len(corr) // 2
lo_s = max(0, center + expected - 60)
hi_s = min(len(corr), center + expected + 60)
best_shift = corr[lo_s:hi_s].argmax() + lo_s - (len(s2) - 1)
print(f"  Expected shift (lon mapping): {expected:+d} px")
print(f"  NCC best shift (±60 px window): {best_shift:+d} px")

def apply_shift(img, shift):
    out = np.full_like(img, np.nan)
    if shift >= 0:
        out[:, shift:] = img[:, :img.shape[1]-shift]
    else:
        out[:, :img.shape[1]+shift] = img[:, -shift:]
    return out

c1_shifted = apply_shift(crops["C1"]["destriped"], best_shift)
print(f"  C1 shifted {best_shift:+d} columns to align with C2")

# ── Step 4: Resample to common lat grid ───────────────────────────────────────
print("\nStep 4: Resample to common latitude grid (80 m/row)")

PIXEL_DEG  = 0.000718
common_lat = np.arange(TARGET_LAT + CROP_LAT, TARGET_LAT - CROP_LAT - PIXEL_DEG, -PIXEL_DEG)

def resamp(img, src_lats, dst_lats):
    out = np.full((len(dst_lats), img.shape[1]), np.nan)
    for col in range(img.shape[1]):
        col_d = img[:, col]
        ok    = ~np.isnan(col_d)
        if ok.sum() < 2:
            continue
        out[:, col] = np.interp(dst_lats, src_lats[::-1], col_d[::-1],
                                left=np.nan, right=np.nan)
    return out

print(f"  Common grid: {len(common_lat)} rows")
c1_grid = resamp(c1_shifted,              crops["C1"]["lats"], common_lat)
c2_grid = resamp(crops["C2"]["destriped"], crops["C2"]["lats"], common_lat)
print(f"  C1 grid: {c1_grid.shape},  C2 grid: {c2_grid.shape}")

valid = (~np.isnan(c1_grid)) & (~np.isnan(c2_grid))
print(f"  Overlap: {valid.sum():,} pixels ({100*valid.sum()/valid.size:.0f}%)")

# ── Step 5: Pair-wise row offset correction (Option A) ─────────────────────────
print("\nStep 5: Pair-wise row correction  [Option A key step]")
print("""
  Even after per-image destriping, C1 and C2 have different burst timings.
  Their residual burst patterns are independent, so when we subtract the images
  we still get horizontal stripes.

  FIX: For each latitude row, compute the MEDIAN (C1 - C2) across all 220 columns.
  That median is the burst-mismatch offset for that row — NOT a real surface change
  (a genuine change like the Herrick vent affects only ~5 of 220 columns and cannot
  bias a column median). We subtract this per-row offset from C1 before differencing.

  This step collapses the inter-image burst stripes to near zero while leaving
  real column-to-column terrain changes untouched.
""")

# Compute per-row offset on normalized images so scale doesn't matter
c1_med_val = np.nanmedian(c1_grid[valid])
c1_std_val  = np.nanstd(c1_grid[valid])
c2_med_val = np.nanmedian(c2_grid[valid])
c2_std_val  = np.nanstd(c2_grid[valid])

c1_norm = (c1_grid - c1_med_val) / (c1_std_val + 1e-9)
c2_norm = (c2_grid - c2_med_val) / (c2_std_val + 1e-9)

# Row offset: median(C1 - C2) per row, over valid pixels only
raw_diff = c1_norm - c2_norm
raw_diff[~valid] = np.nan

row_offsets = np.nanmedian(raw_diff, axis=1)  # one value per latitude row

# Smooth the offset profile slightly (5-row median) to avoid over-fitting noise
# Fill NaN offsets (rows with no overlap) with 0 before smoothing
row_offsets_safe = np.where(np.isnan(row_offsets), 0.0, row_offsets)
row_offsets_smooth = ndimage.median_filter(row_offsets_safe, size=5)
print(f"  Row offset range before correction: "
      f"{np.nanmin(row_offsets_smooth):.3f} to {np.nanmax(row_offsets_smooth):.3f} σ")

# Apply correction: subtract smoothed offset from C1
c1_corrected = c1_norm - row_offsets_smooth[:, np.newaxis]

# ── Step 6: Difference, flag, stats ──────────────────────────────────────────
print("\nStep 6: Compute difference and flag significant changes")
print("""
  3σ threshold: SAR speckle noise is roughly Gaussian after normalization.
  Flagging >3σ differences catches the top 0.3% of pixels by noise alone.
  Genuine surface changes should appear as spatially clustered flagged pixels —
  unlike random noise, which would be scattered uniformly.
""")

diff = c1_corrected - c2_norm
diff[~valid] = np.nan

valid_final = valid & ~np.isnan(diff)
diff_vals = diff[valid_final]
diff_mu, diff_sig = diff_vals.mean(), diff_vals.std()
thr = 3.0 * diff_sig

change_mask = (np.abs(diff - diff_mu) > thr) & valid_final

n_ch  = change_mask.sum()
pct   = 100 * n_ch / valid.sum()
print(f"  Difference: mean={diff_mu:.4f}, σ={diff_sig:.4f}")
print(f"  3σ threshold: ±{thr:.4f}")
print(f"  Flagged: {n_ch:,} pixels ({pct:.2f}%)")
print(f"  (Random noise predicts ~{0.0027*valid.sum():,.0f} flagged at 3σ)")

# ── Step 7: Visualize ─────────────────────────────────────────────────────────
print("\nStep 7: Generating figures ...")

def pv(arr, lo=2, hi=98):
    v = arr[~np.isnan(arr)]
    return (np.percentile(v, lo), np.percentile(v, hi)) if len(v) else (0, 1)

ext_full = [0, c1_grid.shape[1], TARGET_LAT - CROP_LAT, TARGET_LAT + CROP_LAT]
col_mm   = c1_grid.shape[1] // 2   # Maat Mons column (center of crop)

def mark(ax):
    ax.axhline(TARGET_LAT, color="red", lw=0.8, alpha=0.55)
    ax.axvline(col_mm,     color="red", lw=0.8, alpha=0.55)
    ax.plot(col_mm, TARGET_LAT, "r+", ms=14, mew=2)

def style(ax, title, xlabel="Column (px)", ylabel="Latitude (°N)"):
    ax.set_title(title, color="white", fontsize=9, pad=5)
    ax.set_xlabel(xlabel, color="#888", fontsize=7)
    ax.set_ylabel(ylabel, color="#888", fontsize=7)
    ax.tick_params(colors="#888", labelsize=7)
    for s in ax.spines.values(): s.set_edgecolor("#333")

# ── Figure 1: Full pipeline 2×4 ──────────────────────────────────────────────
fig1, axs = plt.subplots(2, 4, figsize=(22, 12))
fig1.patch.set_facecolor("#0c0c0c")
plt.subplots_adjust(hspace=0.28, wspace=0.22)

raw_c2_grid = resamp(crops["C2"]["data"], crops["C2"]["lats"], common_lat)
raw_c1_grid = resamp(apply_shift(crops["C1"]["data"], best_shift),
                     crops["C1"]["lats"], common_lat)

panels = [
    (axs[0,0], raw_c1_grid,   "C1 Raw  (Orbit 1470, Left-look)", "gray", False),
    (axs[0,1], raw_c2_grid,   "C2 Raw  (Orbit 3300, Right-look)","gray", False),
    (axs[0,2], c1_norm,       "C1 Destriped + Normalized",        "gray", False),
    (axs[0,3], c2_norm,       "C2 Destriped + Normalized",        "gray", False),
    (axs[1,0], raw_diff,      "Difference BEFORE row correction", "bwr",  True),
    (axs[1,1], diff,          "Difference AFTER  row correction", "bwr",  True),
    (axs[1,2], change_mask.astype(float), "Change Mask  (>3σ)",   "Reds", False),
    (axs[1,3], None,          "Row Offset Profile",               None,   False),
]

for ax, img, title, cmap, sym in panels:
    if img is None:
        # Row offset profile plot
        ax.set_facecolor("#1a1a1a")
        ax.plot(row_offsets_smooth, common_lat, color="#4af", lw=1.2)
        ax.axvline(0, color="#888", lw=0.7, ls="--")
        ax.axhline(TARGET_LAT, color="red", lw=0.8, alpha=0.5)
        ax.set_xlabel("Offset (σ units)", color="#888", fontsize=7)
        ax.set_ylabel("Latitude (°N)", color="#888", fontsize=7)
        ax.tick_params(colors="#888", labelsize=7)
        ax.set_title("Per-row Burst Offset Removed\n(Step 5 correction profile)",
                     color="white", fontsize=9, pad=5)
        for s in ax.spines.values(): s.set_edgecolor("#333")
        continue

    if sym:
        v  = np.nanpercentile(np.abs(img[valid_final]), 97)
        ax.imshow(img, cmap=cmap, vmin=-v, vmax=v, aspect="auto",
                  extent=ext_full, interpolation="nearest")
    else:
        lo, hi = pv(img)
        ax.imshow(img, cmap=cmap, vmin=lo, vmax=hi, aspect="auto",
                  extent=ext_full, interpolation="nearest")

    mark(ax)
    style(ax, title)

fig1.suptitle(
    f"Maat Mons — C1 (Oct 1990) vs C2 (1991)  |  Shift: {best_shift:+d} px  |  "
    f"Overlap: {valid.sum()//1000}k px  |  Flagged: {n_ch:,} ({pct:.2f}%)",
    color="white", fontsize=11, y=1.00
)
fig1.text(0.01, 0.002,
    "Red + = Maat Mons summit (0.5°N, 194.5°E)  |  "
    "Diff: red = C1 brighter, blue = C2 brighter  |  "
    "Change mask: warm = >3σ  |  Col 0 of crop = leftmost extracted column",
    color="#777", fontsize=7.5)

out1 = OUTPUT / "stage4_pipeline.png"
plt.savefig(out1, dpi=130, bbox_inches="tight", facecolor=fig1.get_facecolor())
plt.close()
print(f"  Saved: {out1}")

# ── Figure 2: Summit zoom ─────────────────────────────────────────────────────
ZOOM_DEG = 0.4
zr0 = np.argmin(np.abs(common_lat - (TARGET_LAT + ZOOM_DEG)))
zr1 = np.argmin(np.abs(common_lat - (TARGET_LAT - ZOOM_DEG)))
zc0 = max(0,  col_mm - 50)
zc1 = min(c1_grid.shape[1], col_mm + 50)
zext = [zc0, zc1, TARGET_LAT - ZOOM_DEG, TARGET_LAT + ZOOM_DEG]

def zm(arr): return arr[zr0:zr1, zc0:zc1]

fig2, axs2 = plt.subplots(1, 4, figsize=(22, 6))
fig2.patch.set_facecolor("#0c0c0c")
plt.subplots_adjust(wspace=0.22)

z_panels = [
    (axs2[0], zm(c1_norm),             "C1 Normalized (summit ±0.4°)", "gray", False),
    (axs2[1], zm(c2_norm),             "C2 Normalized (summit ±0.4°)", "gray", False),
    (axs2[2], zm(diff),                "Difference (after correction)", "bwr",  True),
    (axs2[3], zm(change_mask.astype(float)), "Change Mask >3σ",         "Reds", False),
]

for ax, img, title, cmap, sym in z_panels:
    if sym:
        v = max(abs(np.nanpercentile(img, 2)), abs(np.nanpercentile(img, 98)))
        ax.imshow(img, cmap=cmap, vmin=-v, vmax=v, aspect="auto",
                  extent=zext, interpolation="nearest")
    else:
        lo, hi = pv(img)
        ax.imshow(img, cmap=cmap, vmin=lo, vmax=hi, aspect="auto",
                  extent=zext, interpolation="nearest")
    ax.axhline(TARGET_LAT, color="red", lw=1, alpha=0.6)
    ax.axvline(col_mm,     color="red", lw=1, alpha=0.6)
    ax.plot(col_mm, TARGET_LAT, "r+", ms=16, mew=2)
    style(ax, title)

fig2.suptitle(
    f"Summit Zoom — ±{ZOOM_DEG}° = ±{ZOOM_DEG*111:.0f} km around Maat Mons  |  "
    f"{n_ch:,} flagged pixels total  |  Option A: pair-wise row correction applied",
    color="white", fontsize=12, y=1.02
)

out2 = OUTPUT / "stage4_summit_zoom.png"
plt.savefig(out2, dpi=150, bbox_inches="tight", facecolor=fig2.get_facecolor())
plt.close()
print(f"  Saved: {out2}")

# ── Figure 3: Change clusters (where ARE the 3σ pixels?) ─────────────────────
print("\n  Analysing spatial distribution of flagged pixels ...")

# Cluster the change mask — are flagged pixels clumped (signal) or scattered (noise)?
labeled, n_clusters = ndimage.label(change_mask)
cluster_sizes = ndimage.sum(change_mask, labeled, range(1, n_clusters+1))
cluster_sizes = np.array(cluster_sizes)

# Only clusters with ≥ 5 connected pixels (larger than speckle noise)
sig_clusters = np.where(cluster_sizes >= 5)[0] + 1
print(f"  Total connected clusters: {n_clusters}")
print(f"  Clusters ≥5 pixels: {len(sig_clusters)}")

sig_mask = np.isin(labeled, sig_clusters)

if len(sig_clusters) > 0:
    print(f"  Largest clusters:")
    top = sorted(zip(cluster_sizes, range(1, n_clusters+1)), reverse=True)[:5]
    for sz, cid in top:
        if sz < 5: continue
        ys, xs = np.where(labeled == cid)
        lat_c  = common_lat[int(ys.mean())]
        print(f"    Cluster {cid}: {sz:.0f} px, lat={lat_c:.3f}°N, col={xs.mean():.0f}")

fig3, axs3 = plt.subplots(1, 3, figsize=(18, 8))
fig3.patch.set_facecolor("#0c0c0c")
plt.subplots_adjust(wspace=0.2)

# Panel 1: all changes
lo, hi = pv(c1_norm)
axs3[0].imshow(c1_norm, cmap="gray", vmin=lo, vmax=hi, aspect="auto",
               extent=ext_full, interpolation="nearest", alpha=0.7)
cy, cx = np.where(change_mask)
axs3[0].scatter(cx, common_lat[cy], c="red", s=0.5, alpha=0.5)
mark(axs3[0])
style(axs3[0], f"All {n_ch:,} flagged pixels (>3σ)\nscattered = noise, clustered = signal")

# Panel 2: only significant clusters (≥5 px)
axs3[1].imshow(c1_norm, cmap="gray", vmin=lo, vmax=hi, aspect="auto",
               extent=ext_full, interpolation="nearest", alpha=0.7)
if sig_mask.any():
    sy, sx = np.where(sig_mask)
    axs3[1].scatter(sx, common_lat[sy], c="orange", s=3, alpha=0.9)
mark(axs3[1])
style(axs3[1], f"Clusters ≥5 connected pixels\n({len(sig_clusters)} clusters, {sig_mask.sum()} px)")

# Panel 3: change mask zoomed to summit
zm_sig = zm(sig_mask.astype(float))
zm_c1  = zm(c1_norm)
lo2, hi2 = pv(zm_c1)
axs3[2].imshow(zm_c1, cmap="gray", vmin=lo2, vmax=hi2, aspect="auto",
               extent=zext, interpolation="nearest", alpha=0.75)
axs3[2].imshow(zm_sig, cmap="Reds", vmin=0, vmax=1.5, aspect="auto",
               extent=zext, interpolation="nearest", alpha=0.6)
axs3[2].axhline(TARGET_LAT, color="red", lw=1, alpha=0.6)
axs3[2].axvline(col_mm,     color="red", lw=1, alpha=0.6)
axs3[2].plot(col_mm, TARGET_LAT, "r+", ms=16, mew=2)
style(axs3[2], f"Summit zoom — significant clusters\n(±{ZOOM_DEG}° = ±{ZOOM_DEG*111:.0f}km)")

fig3.suptitle("Spatial Distribution of Detected Changes\n"
              "Herrick vent should appear as a tight cluster of pixels near the red + summit marker",
              color="white", fontsize=12, y=1.01)

out3 = OUTPUT / "stage4_change_clusters.png"
plt.savefig(out3, dpi=150, bbox_inches="tight", facecolor=fig3.get_facecolor())
plt.close()
print(f"  Saved: {out3}")

# ── Summary ───────────────────────────────────────────────────────────────────
print("\n" + "=" * 62)
print("STAGE 4 COMPLETE")
print("=" * 62)
print(f"""
Output files:
  {out1}  — 2×4 pipeline overview (before/after row correction)
  {out2}  — Summit zoom: C1, C2, diff, mask
  {out3}  — Cluster analysis (separates signal from noise)

Key stats:
  Column shift applied:      {best_shift:+d} px (expected {expected:+d})
  Valid overlap pixels:      {valid.sum():,}
  Flagged at >3σ:            {n_ch:,}  ({pct:.2f}%)
  Expected by chance alone:  {int(0.0027*valid.sum()):,}  (0.27%)
  Significant clusters (≥5): {len(sig_clusters)}

What to look for:
  • The "Difference BEFORE/AFTER row correction" panels should show
    the horizontal stripes collapsing to noise in the AFTER panel.
  • The cluster analysis panel shows if any flagged pixels are spatially
    clustered near the summit (real signal) vs scattered (noise).
  • The Herrick vent change: a cluster of ~10-30 pixels within ~0.2°
    of the summit (within ±25km of the red + marker).
""")
