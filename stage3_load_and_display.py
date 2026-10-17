"""
Stage 3: Load the raw Magellan image files and display them

WHY THIS STEP EXISTS:
Before doing any science, we need to confirm the files actually loaded
correctly and look like real radar images. Raw binary files can be
corrupted, mis-formatted, or have unexpected properties. We check first,
then analyze.

WHAT WE'RE LOOKING AT:
Each pixel in these images represents a 75m x 75m patch of Venus surface.
The brightness value = how strongly that patch reflected the radar signal back.
  Bright (high value) = rough, rocky terrain — scattered lots of radar back
  Dark (low value)   = smooth terrain — reflected radar away like a mirror
"""

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import rasterio
from pathlib import Path

DATA = Path("data")
OUTPUT = Path("output")
OUTPUT.mkdir(exist_ok=True)

C1_FILE = DATA / "orbit_1490_c1_leftlook.img"
C2_FILE = DATA / "orbit_3300_c2_rightlook.img"

# ── Load both images ─────────────────────────────────────────────────────────
print("Loading image files...")

images = {}
for label, path in [("C1 Left-look (Orbit 1490)", C1_FILE),
                    ("C2 Right-look (Orbit 3300)", C2_FILE)]:
    with rasterio.open(path) as src:
        data = src.read(1).astype(float)
        transform = src.transform
        bounds = src.bounds

        # Replace nodata/zero-border pixels with NaN so they display cleanly
        data[data == 0] = np.nan

        images[label] = {
            "data":      data,
            "transform": transform,
            "bounds":    bounds,
            "shape":     data.shape,
        }

        print(f"\n  {label}")
        print(f"    Size:       {data.shape[1]} x {data.shape[0]} pixels")
        print(f"    Coverage:   lon {bounds.left:.1f}–{bounds.right:.1f}°E, "
              f"lat {bounds.bottom:.1f}–{bounds.top:.1f}°N")
        print(f"    Pixel size: {abs(transform.a)*111:.2f} km x "
              f"{abs(transform.e)*111:.2f} km")
        print(f"    Value range: {np.nanmin(data):.1f} – {np.nanmax(data):.1f}")
        print(f"    Valid pixels: {(~np.isnan(data)).sum():,} of {data.size:,}")

# ── Display side by side ─────────────────────────────────────────────────────
print("\nGenerating images...")

fig = plt.figure(figsize=(18, 10))
fig.patch.set_facecolor('#0a0a0a')
gs = gridspec.GridSpec(1, 2, figure=fig, wspace=0.05)

titles = list(images.keys())
colors = ["#4a9eff", "#ff7043"]

for i, (title, info) in enumerate(images.items()):
    ax = fig.add_subplot(gs[i])
    d = info["data"]
    b = info["bounds"]

    # Stretch contrast: show 2nd–98th percentile range for best visibility
    vmin = np.nanpercentile(d, 2)
    vmax = np.nanpercentile(d, 98)

    ax.imshow(
        d,
        cmap="gray",
        vmin=vmin,
        vmax=vmax,
        aspect="auto",
        extent=[b.left, b.right, b.bottom, b.top],
        interpolation="nearest",
    )

    # Mark Maat Mons summit location
    ax.plot(194.5, 0.5, "r+", markersize=18, markeredgewidth=2,
            label="Maat Mons (0.5°N, 194.5°E)")
    ax.legend(loc="upper right", fontsize=9, facecolor="#1a1a1a",
              labelcolor="white", edgecolor="#444")

    ax.set_title(title, color="white", fontsize=13, pad=10)
    ax.set_xlabel("Longitude (°E)", color="#aaa")
    ax.set_ylabel("Latitude (°N)", color="#aaa")
    ax.tick_params(colors="#aaa")
    for spine in ax.spines.values():
        spine.set_edgecolor("#444")

fig.suptitle(
    "Magellan SAR — Maat Mons Area\nC1 vs C2 Comparison (75m/pixel)",
    color="white", fontsize=15, y=1.01
)

out_path = OUTPUT / "stage3_both_passes.png"
plt.savefig(out_path, dpi=150, bbox_inches="tight",
            facecolor=fig.get_facecolor())
print(f"\n  Saved: {out_path}")
plt.show()

print("\nStage 3 complete.")
print("Next: Stage 4 — co-register the two images so they align pixel-by-pixel")
