"""
Screener Step 1 — Where did Magellan Cycle 3 image Venus?

WHY: Change detection (Cycle 1 vs Cycle 3) is only possible where Cycle 3
exists. USGS already published the Cycle 3 footprint as the "Stereo-Look
Global Mosaic" (75 m/pixel, 82 GB). We don't download it — we stream every
~141st row (≈0.1° of latitude) over HTTP and record, for each 0.1° cell,
what fraction of pixels have data (DN > 0; 0 = no data).

Output:
  data/c3_coverage_0p1deg.tif   — coverage fraction grid (0..1), lon/lat georeferenced
  output/screener1_c3_coverage.png

Run: python3 screener1_c3_coverage.py   (~5 min, ~600 MB streamed, nothing large saved)
"""
import os
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import rasterio
from rasterio.transform import from_origin
from rasterio.windows import Window
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

URL = ("/vsicurl/https://asc-pds-services.s3.us-west-2.amazonaws.com/"
       "mosaic/Venus_Magellan_StereoLook_mosaic_global_75m.tif")
STEP = 141            # pixels per output cell; 1° ≈ 1408 px at 75 m, so 141 px ≈ 0.1°
WORKERS = 8
HERE = os.path.dirname(os.path.abspath(__file__))

GDAL_ENV = dict(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_MAX_RETRY="5",
                GDAL_HTTP_RETRY_DELAY="2")


def read_rows(rows):
    """Each thread opens its own handle (rasterio handles aren't thread-safe)."""
    out = {}
    with rasterio.Env(**GDAL_ENV), rasterio.open(URL) as src:
        ncells = src.width // STEP
        for r in rows:
            row = src.read(1, window=Window(0, r, src.width, 1))[0]
            covered = (row[:ncells * STEP] > 0).reshape(ncells, STEP)
            out[r] = covered.mean(axis=1)
    return out


def main():
    with rasterio.Env(**GDAL_ENV), rasterio.open(URL) as src:
        width, height, tf = src.width, src.height, src.transform
        # metres -> degrees on the mosaic's sphere
        m_per_deg = np.pi * 6051000 / 180

    # Sample the middle row of each STEP-tall band
    rows = list(range(STEP // 2, height, STEP))
    chunks = [rows[i::WORKERS] for i in range(WORKERS)]
    print(f"Streaming {len(rows)} of {height} rows with {WORKERS} threads...")

    results = {}
    with ThreadPoolExecutor(WORKERS) as pool:
        for part in pool.map(read_rows, chunks):
            results.update(part)
    grid = np.array([results[r] for r in rows], dtype=np.float32)

    # Georeference the coarse grid in degrees (lon -180..180, lat top->bottom)
    west = tf.c / m_per_deg
    north = tf.f / m_per_deg
    cell_deg = STEP * tf.a / m_per_deg
    out_tf = from_origin(west, north, cell_deg, cell_deg)

    tif = os.path.join(HERE, "data", "c3_coverage_0p1deg.tif")
    with rasterio.open(tif, "w", driver="GTiff", width=grid.shape[1], height=grid.shape[0],
                       count=1, dtype="float32", crs="+proj=longlat +R=6051000 +no_defs",
                       transform=out_tf) as dst:
        dst.write(grid, 1)

    # Area-weighted coverage (cells shrink by cos(lat))
    lats = north - cell_deg * (np.arange(grid.shape[0]) + 0.5)
    w = np.cos(np.radians(lats))[:, None] * np.ones_like(grid)
    frac_band = (grid * w).sum() / w.sum()
    band_area = (np.sin(np.radians(north)) - np.sin(np.radians(lats[-1]))) / 2
    print(f"Grid {grid.shape[1]} x {grid.shape[0]} cells, {cell_deg:.4f}° each")
    print(f"Latitude span {lats[-1]:.1f}° to {north:.1f}°")
    print(f"C3 covers {frac_band:.1%} of that band = {frac_band * band_area:.1%} of Venus")

    fig, ax = plt.subplots(figsize=(14, 5.5))
    im = ax.imshow(grid, extent=[west, west + cell_deg * grid.shape[1], lats[-1] - cell_deg / 2, north],
                   cmap="magma", vmin=0, vmax=1, aspect="equal")
    ax.set_xlabel("Longitude (°E, -180..180)")
    ax.set_ylabel("Latitude (°)")
    ax.set_title("Magellan Cycle 3 (stereo) coverage — fraction of each 0.1° cell imaged")
    fig.colorbar(im, ax=ax, label="coverage fraction", shrink=0.8)
    png = os.path.join(HERE, "output", "screener1_c3_coverage.png")
    fig.savefig(png, dpi=150, bbox_inches="tight")
    print("Saved", tif, "and", png)


if __name__ == "__main__":
    main()
