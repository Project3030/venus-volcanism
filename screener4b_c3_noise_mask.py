"""
Screener Step 4b — Mask out noisy Cycle 3 radar around Kunapipi Mons.

WHY: Step 4a showed some Cycle 3 strips look blocky and grainy. If one
image of a pair is noisier, comparing them shows "change" that is really
just noise. So before any C1-vs-C3 comparison we must know where Cycle 3
is clean.

HOW:
  1. Stream the Left-Look (C1) and Stereo-Look (C3) mosaics at the full
     75 m resolution: every 4th row, plus the row directly below it, so we
     can compare each pixel with its vertical neighbour. (Cached.)
  2. Noise estimate: radar "speckle" makes neighbouring pixels jump at
     random, while real terrain changes smoothly. So the typical
     brightness jump between vertical neighbours measures noise.
     Per block of ~2.4 x 2.4 km:  sigma = mean|difference| * sqrt(pi)/2.
     (Vertical, because the C3 mosaic is smoothed east-west, which hides
     noise in horizontal differences.)
  3. Rough terrain also makes neighbours differ — in BOTH cycles. Dividing
     C3 noise by C1 noise cancels that out and leaves only what's special
     about Cycle 3. Clean ground clusters tightly; noisy blocks form a tail.
  4. Noisy = ratio > median + 3 robust sigmas of the ratio distribution.
     Then the Step 4a zone statistics are re-run without noisy ground.

Outputs:
  output/<target>/screener4b_noise_mask.png
  data/<target>/c3_noise_mask.npz   (block lat/lon, ratio, noisy flag)

Run: python3 screener4b_c3_noise_mask.py --target kunapipi   (~75 s first time, ~10 s after)
"""
import os
import threading
import warnings
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import rasterio
from rasterio.windows import Window
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import screener4a_fullres as s4a

HERE = s4a.HERE
R = s4a.R
BR, BC = 8, 32          # block = 8 sampled rows x 32 columns ≈ 2.4 x 2.4 km
N_SIGMA = 3


def load_pairs(look):
    """Every 4th row + the row below it, all columns, at 75 m. Shape (rows, 2, cols)."""
    tag = "c1" if look == "LeftLook" else "c3"
    path = os.path.join(s4a.CACHE, f"radar_{tag}_pairs.npz")
    if os.path.exists(path):
        d = np.load(path)
        return d["img"], d["lat"], d["lon"]

    lat_min, lat_max, lon_min, lon_max = s4a.box_bounds()
    url = s4a.MOSAIC.format(look)
    with rasterio.open(url) as src:
        tf = src.transform
    r0 = int((tf.f - R * np.radians(lat_max)) / -tf.e)
    r1 = int((tf.f - R * np.radians(lat_min)) / -tf.e)
    c0 = int((R * np.radians(lon_min) - tf.c) / tf.a)
    c1 = int((R * np.radians(lon_max) - tf.c) / tf.a)
    rows = list(range(r0, r1, 4))
    local = threading.local()

    def read_pair(r):
        if not hasattr(local, "src"):
            local.src = rasterio.open(url)
        return local.src.read(1, window=Window(c0, r, c1 - c0, 2))

    print(f"  streaming {look} row pairs: {len(rows)} ...", flush=True)
    with ThreadPoolExecutor(24) as ex:
        img = np.stack(list(ex.map(read_pair, rows)))
    lat = np.degrees((tf.f + (np.array(rows) + 0.5) * tf.e) / R)
    lon = np.degrees((tf.c + (np.arange(c0, c1) + 0.5) * tf.a) / R)
    os.makedirs(s4a.CACHE, exist_ok=True)
    np.savez_compressed(path, img=img, lat=lat, lon=lon)
    return img, lat, lon


def block_noise(img):
    """Per-block speckle sigma (DN) from vertical-neighbour differences."""
    a = img.astype(np.float32)
    a[img == 0] = np.nan
    dv = a[:, 1, :] - a[:, 0, :]
    nr, nc = dv.shape[0] // BR, dv.shape[1] // BC
    b = dv[:nr * BR, :nc * BC].reshape(nr, BR, nc, BC).transpose(0, 2, 1, 3).reshape(nr, nc, -1)
    full = np.mean(~np.isnan(b), axis=2) >= 0.8          # ignore blocks on strip edges / gaps
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)       # all-gap blocks -> NaN
        sigma = np.nanmean(np.abs(b), axis=2) * np.sqrt(np.pi) / 2
    sigma[~full] = np.nan
    return sigma


def block_centres(lat, lon):
    nr, nc = len(lat) // BR, len(lon) // BC
    return lat[:nr * BR].reshape(nr, BR).mean(1), lon[:nc * BC].reshape(nc, BC).mean(1)


def main():
    c1, lat, lon = load_pairs("LeftLook")
    c3, lat3, lon3 = load_pairs("StereoLook")
    assert np.allclose(lat, lat3) and np.allclose(lon, lon3), "mosaic grids differ"

    s1, s3 = block_noise(c1), block_noise(c3)
    blat, blon = block_centres(lat, lon)

    ratio = s3 / s1
    v = ratio[~np.isnan(ratio)]
    med = np.median(v)
    rsig = (med - np.percentile(v, 25)) / 0.6745    # robust sigma from the clean (lower) half
    thresh = med + N_SIGMA * rsig
    noisy = ratio > thresh
    print(f"C3/C1 noise ratio: median {med:.2f}, robust sigma {rsig:.2f} -> noisy above {thresh:.2f}")
    print(f"  C3 speckle sigma: clean blocks median {np.nanmedian(s3[ratio <= thresh]):.1f} DN, "
          f"noisy blocks median {np.nanmedian(s3[noisy]):.1f} DN")
    np.savez_compressed(os.path.join(s4a.CACHE, "c3_noise_mask.npz"), lat=blat, lon=blon,
                        ratio=ratio.astype(np.float32), noisy=noisy, thresh=thresh,
                        sigma_c1=s1.astype(np.float32), sigma_c3=s3.astype(np.float32))

    # ---- re-run the Step 4a zone statistics with noisy ground removed
    z, tf, cm = s4a.load_dem()
    slope, ew, zs, dlat, dlon = s4a.slope_maps(z, tf, cm)
    dist = s4a.gc_km(dlat, dlon)
    c3img, rlat3, rlon3 = s4a.load_radar("StereoLook")
    zone = dist <= s4a.ZONE_KM
    imaged = s4a.sample_radar(c3img, rlat3, rlon3, dlat, dlon) > 0
    topo = ~np.isnan(slope)

    bi = np.round((dlat - blat[0]) / (blat[1] - blat[0])).astype(int)
    bj = np.round((dlon - blon[0]) / (blon[1] - blon[0])).astype(int)
    inb = (bi >= 0) & (bi < len(blat)) & (bj >= 0) & (bj < len(blon))
    px_noisy = np.zeros(dlat.shape, bool)
    px_noisy[inb] = noisy[bi[inb], bj[inb]]
    clean = imaged & ~px_noisy

    flat_before = imaged & topo & (slope < 1)
    flat_after = clean & topo & (slope < 1)
    print(f"\n{s4a.NAME}, {s4a.ZONE_KM} km zone:")
    print(f"  imaged by C3 ................ {imaged[zone].mean():6.1%}")
    print(f"  ... of which noisy .......... {(imaged & px_noisy)[zone].mean():6.1%} of the zone "
          f"({(imaged & px_noisy)[zone].sum() / imaged[zone].sum():.0%} of imaged ground)")
    print(f"  clean C3 .................... {clean[zone].mean():6.1%}")
    print(f"  flat (<1°) + C3 + topo ...... {flat_before[zone].mean():6.1%}  (Step 4a)")
    print(f"  flat (<1°) + CLEAN C3 + topo  {flat_after[zone].mean():6.1%}  (now)")
    noisy_flat = flat_before & px_noisy & zone
    print(f"  Noisy ground removed is flat in {noisy_flat.sum() / max((imaged & px_noisy & zone & topo).sum(), 1):.0%} "
          f"of cases — the noise mask, not slope, is what removes it.")

    # ---- figure
    extent = [lon[0], lon[-1], lat[-1], lat[0]]
    bext = [blon[0], blon[-1], blat[-1], blat[0]]
    aspect = 1 / np.cos(np.radians(s4a.LAT0))
    zx, zy = s4a.circle(s4a.ZONE_KM)

    fig, ax = plt.subplots(2, 3, figsize=(19, 13))
    ax = ax.ravel()
    c3d = c3[:, 0, ::4].astype(float)
    c3d[c3d == 0] = np.nan
    vv = c3d[~np.isnan(c3d)]
    for a in (ax[0], ax[1]):
        a.imshow(c3d, extent=extent, cmap="gray", aspect=aspect, interpolation="nearest",
                 vmin=np.percentile(vv, 1), vmax=np.percentile(vv, 99))
    ax[0].set_title("Cycle 3 radar (Stereo-Look mosaic)")
    ax[1].imshow(np.where(noisy, 1.0, np.nan), extent=bext, cmap="autumn", alpha=0.55,
                 aspect=aspect, interpolation="nearest")
    ax[1].set_title("Cycle 3 with NOISY blocks in red")

    for a, sig, title in ((ax[2], s1, "Cycle 1 noise (DN)"), (ax[3], s3, "Cycle 3 noise (DN)")):
        im = a.imshow(sig, extent=bext, cmap="magma", vmin=3, vmax=15, aspect=aspect,
                      interpolation="nearest")
        a.set_title(title + "\nrough terrain raises it in both cycles")
        fig.colorbar(im, ax=a, shrink=0.7)

    im = ax[4].imshow(ratio, extent=bext, cmap="magma", vmin=0.5, vmax=2.5, aspect=aspect,
                      interpolation="nearest")
    ax[4].set_title("Noise ratio C3 / C1 — terrain cancels, instrument noise remains")
    fig.colorbar(im, ax=ax[4], shrink=0.7)

    for a in ax[:5]:
        a.plot(zx, zy, "c--", lw=1.2)
        a.set_xlim(extent[0], extent[1])
        a.set_ylim(extent[2], extent[3])
        a.set_xlabel("Longitude (°E)")
        a.set_ylabel("Latitude (°)")

    a = ax[5]
    a.hist(v, bins=200, color="#555")
    a.axvline(thresh, color="r", ls="--", label=f"noisy above {thresh:.2f}")
    a.axvline(med, color="#1b9e77", ls=":", label=f"typical clean {med:.2f}")
    a.set_yscale("log")
    a.set_xlabel("C3 / C1 noise ratio (per 2.4 km block)")
    a.set_ylabel("number of blocks (log scale)")
    a.set_title(f"Clean blocks cluster; noisy ones form a tail ({noisy.sum() / (~np.isnan(ratio)).sum():.0%} of blocks)")
    a.legend()

    fig.suptitle(f"{s4a.NAME} — Cycle 3 data-quality (noise) mask. Dashed circle = {s4a.ZONE_KM} km study zone",
                 fontsize=14)
    fig.tight_layout()
    png = s4a.T.out("screener4b_noise_mask.png")
    fig.savefig(png, dpi=130, bbox_inches="tight")
    print(f"\nSaved {png}")


if __name__ == "__main__":
    main()
