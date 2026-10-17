"""
Screener Step 2b — How steep is the ground everywhere Cycle 3 looked?

WHY: Cycle 3 viewed Venus at a steeper radar angle than Cycle 1 (on purpose —
it's the stereo cycle). On flat ground the data is already corrected for this,
but on a slope facing the radar the angle difference makes Cycle 3 look
brighter even when nothing changed — exactly what new lava looks like.
So a brightness change is only trustworthy on flat ground. This script maps
how flat the ground is, on the same 0.1° grid as Step 1's coverage map.

HOW (per Herrick DEM swath):
  1. Load heights; treat 0 and anything outside 7-23.5 km as no-data
     (maxwella contains junk spikes).
  2. Lightly smooth (3x3) — the DEM is only really sharp to ~1-2 km, so
     pixel-to-pixel noise would otherwise look like tiny cliffs.
  3. Slope from the height change between neighbouring pixels (600 m apart).
     The sinusoidal projection skews north-south away from the swath's
     central meridian; we correct that exactly:
        dz/dNorth = dz/dy - (lon - lon0) * sin(lat) * dz/dx
  4. Bin every pixel into its 0.1° cell and record, per cell:
     median slope, fraction < 1°, fraction < 3°, and how much of the cell
     has stereo topography at all.
Where swaths overlap, the swath with more pixels in that cell wins.

Output:
  data/slope_0p1deg.tif — 4 bands: median_slope_deg, frac_lt1, frac_lt3, dem_fraction
  output/screener2b_slope_map.png

Run: python3 screener2b_slope_map.py   (~2-3 min)
"""
import glob
import os

import numpy as np
import rasterio
from scipy import ndimage
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
DEM_GLOB = os.path.join(HERE, "data", "herrick_dem", "*", "dem-combined.tif")
COVERAGE = os.path.join(HERE, "data", "c3_coverage_0p1deg.tif")
R = 6051000.0                  # sphere radius used by the DEM projection (m)
Z_MIN, Z_MAX = 7000, 23500     # plausible heights above 6040 km (lowlands ~8 km, Maxwell ~22.8 km)


def load_grid():
    with rasterio.open(COVERAGE) as src:
        return src.read(1), src.transform


def swath_slopes(path):
    """Return (lat, lon, slope_deg) for every usable pixel in one swath."""
    with rasterio.open(path) as src:
        z = src.read(1)
        tf = src.transform
        wkt = src.crs.to_wkt()
    lon0 = float(wkt.split('longitude_of_center",')[1].split("]")[0])

    valid = (z >= Z_MIN) & (z <= Z_MAX)
    zf = np.where(valid, z, 0).astype(np.float32)

    # Smooth using only valid neighbours (normalised convolution)
    num = ndimage.uniform_filter(zf, 3)
    den = ndimage.uniform_filter(valid.astype(np.float32), 3)
    zs = num / np.maximum(den, 1e-6)
    del num, den, zf, z

    gy, gx = np.gradient(zs, -tf.e, tf.a)     # row axis increases southward
    gy = -gy                                  # -> dz/dy with y pointing north
    del zs

    # Keep only pixels whose whole 3x3 neighbourhood is real data
    good = ndimage.binary_erosion(valid, np.ones((3, 3), bool))
    rows, cols = np.nonzero(good)
    x = tf.c + (cols + 0.5) * tf.a
    y = tf.f + (rows + 0.5) * tf.e
    lat = y / R
    dlon = x / (R * np.cos(lat))
    gx, gy = gx[rows, cols], gy[rows, cols]

    g_north = gy - dlon * np.sin(lat) * gx    # undo sinusoidal shear
    slope = np.degrees(np.arctan(np.hypot(gx, g_north)))

    lon = (lon0 + np.degrees(dlon) + 180) % 360 - 180
    return np.degrees(lat), lon, slope.astype(np.float32)


def summarise(lat, lon, slope, grid_tf, shape):
    """Per-cell stats for one swath: count, median, frac<1, frac<3."""
    cell = grid_tf.a
    r = ((grid_tf.f - lat) / cell).astype(np.int64)
    c = ((lon - grid_tf.c) / cell).astype(np.int64)
    ok = (r >= 0) & (r < shape[0]) & (c >= 0) & (c < shape[1])
    idx = r[ok] * shape[1] + c[ok]
    s = slope[ok]

    n = np.bincount(idx, minlength=shape[0] * shape[1])
    lt1 = np.bincount(idx, weights=s < 1, minlength=n.size)
    lt3 = np.bincount(idx, weights=s < 3, minlength=n.size)

    # Median per cell: sort by (cell, slope), take the middle element of each run
    order = np.lexsort((s, idx))
    idx_sorted, s_sorted = idx[order], s[order]
    cells, starts, counts = np.unique(idx_sorted, return_index=True, return_counts=True)
    med = np.full(n.size, np.nan, np.float32)
    med[cells] = s_sorted[starts + (counts - 1) // 2]
    return n, med, lt1, lt3


def main():
    coverage, grid_tf = load_grid()
    shape = coverage.shape
    size = shape[0] * shape[1]

    best_n = np.zeros(size, np.int64)
    median = np.full(size, np.nan, np.float32)
    frac1 = np.full(size, np.nan, np.float32)
    frac3 = np.full(size, np.nan, np.float32)

    for path in sorted(glob.glob(DEM_GLOB)):
        name = os.path.basename(os.path.dirname(path))
        lat, lon, slope = swath_slopes(path)
        n, med, lt1, lt3 = summarise(lat, lon, slope, grid_tf, shape)
        win = n > best_n
        best_n[win] = n[win]
        median[win] = med[win]
        frac1[win] = lt1[win] / n[win]
        frac3[win] = lt3[win] / n[win]
        print(f"  {name:9s} {slope.size / 1e6:5.1f} M px  median slope {np.median(slope):.2f}°")
        del lat, lon, slope

    # Expected 600 m pixels in a full cell shrinks with cos(lat)
    lats = grid_tf.f - grid_tf.a * (np.arange(shape[0]) + 0.5)
    km_per_deg = np.pi * R / 180 / 1000
    cell_km2 = (grid_tf.a * km_per_deg) ** 2 * np.cos(np.radians(lats))
    expected = (cell_km2 / 0.36)[:, None] * np.ones(shape)
    dem_frac = np.clip(best_n.reshape(shape) / expected, 0, 1).astype(np.float32)

    median, frac1, frac3 = (a.reshape(shape) for a in (median, frac1, frac3))
    out = os.path.join(HERE, "data", "slope_0p1deg.tif")
    with rasterio.open(out, "w", driver="GTiff", width=shape[1], height=shape[0], count=4,
                       dtype="float32", crs="+proj=longlat +R=6051000 +no_defs",
                       transform=grid_tf, nodata=np.nan) as dst:
        for i, (band, desc) in enumerate([(median, "median_slope_deg"), (frac1, "frac_lt1"),
                                          (frac3, "frac_lt3"), (dem_frac, "dem_fraction")], 1):
            dst.write(band, i)
            dst.set_band_description(i, desc)

    # Summary over cells with decent C3 imaging AND decent stereo topography
    w = np.cos(np.radians(lats))[:, None] * np.ones(shape)
    usable = (coverage > 0.5) & (dem_frac > 0.3) & ~np.isnan(median)
    c3 = coverage > 0.5
    print(f"\nC3-imaged area that also has stereo topography: "
          f"{(w * usable).sum() / (w * c3).sum():.0%}")
    for t in (1, 2, 3, 5):
        share = (w * (usable & (median < t))).sum() / (w * usable).sum()
        print(f"  cells with median slope < {t}°: {share:.0%}")

    extent = [grid_tf.c, grid_tf.c + grid_tf.a * shape[1],
              grid_tf.f - grid_tf.a * shape[0], grid_tf.f]
    fig, axes = plt.subplots(2, 1, figsize=(14, 11))
    im = axes[0].imshow(np.where(usable, median, np.nan), extent=extent, cmap="viridis_r",
                        vmin=0, vmax=5, aspect="equal", interpolation="nearest")
    axes[0].set_title("Median local slope (°) where Cycle 3 imaged AND stereo topography exists")
    fig.colorbar(im, ax=axes[0], shrink=0.8, label="median slope (°)  — lower = more trustworthy")

    cls = np.full(shape, np.nan)
    cls[c3] = 0                                   # imaged, no topography to judge
    cls[usable] = 1                               # steep (>=3°)
    cls[usable & (median < 3)] = 2                # moderate
    cls[usable & (median < 1)] = 3                # flat
    cmap = matplotlib.colors.ListedColormap(["#bbbbbb", "#d95f02", "#fdd835", "#1b9e77"])
    axes[1].imshow(cls, extent=extent, cmap=cmap, vmin=-0.5, vmax=3.5, aspect="equal",
                   interpolation="nearest")
    axes[1].set_title("Where would a C1-vs-C3 brightness change be trustworthy?")
    handles = [matplotlib.patches.Patch(color=col, label=lab) for col, lab in zip(
        cmap.colors, ["C3 imaged, no stereo topography", "steep (median ≥ 3°)",
                      "moderate (1–3°)", "flat (< 1°) — best"])]
    axes[1].legend(handles=handles, loc="lower left", fontsize=9)
    for ax in axes:
        ax.set_xlim(-20, 180)
        ax.set_ylim(-47, 78)
        ax.set_xlabel("Longitude (°E)")
        ax.set_ylabel("Latitude (°)")
    png = os.path.join(HERE, "output", "screener2b_slope_map.png")
    fig.savefig(png, dpi=150, bbox_inches="tight")
    print("\nSaved", out, "and", png)


if __name__ == "__main__":
    main()
