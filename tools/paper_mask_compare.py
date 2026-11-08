"""
Compare our blind Step 4e/4f result with the change masks published by Sulcanese et al. (2024).

Their masks are open data (Zenodo record 10875314, CC BY 4.0; geographic lat/lon grid):
    Mask_Sif.tif, Mask_Niobe_C1C3.tif
Download them into a folder of your choice and pass it with --masks. They are not part of this repository.

For each site the figure shows our aligned Cycle 1 and Cycle 3 images and our corrected 3 km change map,
zoomed to their mask, with the mask outline (cyan) and our Step 4f candidates (circles) drawn on top.
The script also prints how much of each mask lies near our candidates.

Run: python3 tools/paper_mask_compare.py --masks /path/to/zenodo_folder
     (needs Steps 4a–4f caches for sif and niobe; writes output/paper_mask_compare.png)
"""
import csv
import os
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITES = [("sif", "Sif Mons", "Mask_Sif.tif"), ("niobe", "Niobe Planitia (W)", "Mask_Niobe_C1C3.tif")]
OUT = os.path.join(HERE, "output", "paper_mask_compare.png")
R_KM = 6051.0


def dump(slug, path):
    """Fresh process per target (the screener modules read --target at import time)."""
    sys.argv = ["x", "--target", slug]
    sys.path.insert(0, HERE)
    import screener4a_fullres as s4a
    import screener4c_slope_bias_model as s4c
    import screener4e_surface_types as s4e
    z, tf, cm = s4a.load_dem()
    _, _, _, lat, lon = s4a.slope_maps(z, tf, cm)
    e = np.load(os.path.join(s4a.CACHE, "surface_types.npz"))
    r3 = np.where(e["use"], s4c.smooth(e["residual"], e["use"], s4e.K_CAND), np.nan)
    o = np.load(os.path.join(s4a.CACHE, "ortho_c1_c3.npz"))
    np.savez_compressed(path, r3=r3.astype(np.float32), lat=lat.astype(np.float32), lon=lon.astype(np.float32),
                        c1=o["c1"], c3=o["c3"], olat=o["lat"], olon=o["lon"])


def read_mask(path):
    import rasterio
    with rasterio.open(path) as r:
        m = r.read(1) > 0
        t = r.transform
    lon = (t.c + t.a * (np.arange(m.shape[1]) + 0.5)) % 360     # Sif's mask uses -180..180
    lat = t.f + t.e * (np.arange(m.shape[0]) + 0.5)
    return m, lat, lon


def candidates(slug):
    return list(csv.DictReader(open(os.path.join(HERE, "output", slug, "screener4f_candidates.csv"))))


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    masks = sys.argv[sys.argv.index("--masks") + 1]
    fig, axes = plt.subplots(len(SITES), 3, figsize=(17, 6 * len(SITES)), layout="constrained")
    tmp = tempfile.mkdtemp()
    for row, (slug, name, mfile) in enumerate(SITES):
        path = os.path.join(tmp, slug + ".npz")
        subprocess.run([sys.executable, __file__, "--dump", slug, path], check=True, stdout=subprocess.DEVNULL)
        d = np.load(path)
        m, mlat, mlon = read_mask(os.path.join(masks, mfile))
        yy, xx = np.nonzero(m)
        plat, plon = mlat[yy], mlon[xx]
        px_km2 = (np.radians(abs(mlat[1] - mlat[0])) * R_KM) ** 2 * np.cos(np.radians(plat.mean()))
        print(f"\n{name}: paper mask {m.sum() * px_km2:.1f} km², centroid {plat.mean():.3f}°N {plon.mean():.3f}°E")
        cands = candidates(slug)
        for c in cands:
            la, lo, a = float(c["lat"]), float(c["lon_east"]), float(c["area_km2"])
            dist = R_KM * np.radians(np.hypot(plat - la, (plon - lo) * np.cos(np.radians(la))))
            near = dist < np.sqrt(a / np.pi) + 1.0
            print(f"  #{c['rank']} {c['sign']:<15} {c['verdict']:<12} {a:5.1f} km² at {la:.3f} {lo:.3f}: "
                  f"nearest mask pixel {dist.min():5.1f} km, {near.mean():4.0%} of the mask within its radius + 1 km")

        pad = 0.08
        la0, la1 = plat.min() - pad, plat.max() + pad
        lo0, lo1 = plon.min() - pad, plon.max() + pad
        oi = (d["olat"] >= la0) & (d["olat"] <= la1)
        oj = (d["olon"] >= lo0) & (d["olon"] <= lo1)
        ext_o = [d["olon"][oj][0], d["olon"][oj][-1], d["olat"][oi][-1], d["olat"][oi][0]]
        if d["olat"][0] < d["olat"][-1]:
            ext_o = [ext_o[0], ext_o[1], d["olat"][oi][0], d["olat"][oi][-1]]
        for k, (key, title) in enumerate((("c1", "Cycle 1 (1990), aligned"), ("c3", "Cycle 3 (1992), aligned"))):
            im = d[key][np.ix_(oi, oj)].astype(np.float32)
            v = im[np.isfinite(im) & (im > 0)]
            axes[row, k].imshow(im, cmap="gray", extent=ext_o, vmin=np.percentile(v, 2), vmax=np.percentile(v, 98),
                                origin="upper" if d["olat"][0] > d["olat"][-1] else "lower", interpolation="nearest")
            axes[row, k].set_title(f"{name}: {title}", fontsize=10)
        ax = axes[row, 2]
        lat, lon = d["lat"], d["lon"]
        ext = [lon.min(), lon.max(), lat.min(), lat.max()]
        im = ax.imshow(d["r3"], cmap="RdBu_r", vmin=-1.5, vmax=1.5, extent=ext,
                       origin="lower" if lat[0, 0] < lat[-1, 0] else "upper", interpolation="nearest")
        ax.set_title(f"{name}: our corrected change C3 − C1 (3 km, dB)", fontsize=10)
        fig.colorbar(im, ax=ax, fraction=0.04, pad=0.02)
        for a in axes[row]:
            a.contour(mlon, mlat, m.astype(float), levels=[0.5], colors="cyan", linewidths=0.7)
            for c in cands:
                la, lo, ar = float(c["lat"]), float(c["lon_east"]), float(c["area_km2"])
                if not (la0 < la < la1 and lo0 < lo < lo1):
                    continue
                r = np.degrees(np.sqrt(ar / np.pi) / R_KM)
                t = np.linspace(0, 2 * np.pi, 100)
                a.plot(lo + r * np.cos(t) / np.cos(np.radians(la)), la + r * np.sin(t), color="#eb6834", lw=1.4)
                a.text(lo + r / np.cos(np.radians(la)), la + r, f"#{c['rank']}", color="#eb6834", fontsize=10,
                       fontweight="bold", clip_on=True)
            a.set_xlim(lo0, lo1)
            a.set_ylim(la0, la1)
            a.set_aspect(1 / np.cos(np.radians((la0 + la1) / 2)))
            a.set_xlabel("longitude (°E)")
            a.set_ylabel("latitude (°)")
    fig.suptitle("Blind screener result vs the change masks of Sulcanese et al. (2024)  —  cyan = their mask, "
                 "orange circles = our Step 4f candidates", fontsize=12)
    fig.savefig(OUT, dpi=110, bbox_inches="tight")
    print("\nwrote", OUT)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--dump":
        dump(sys.argv[2], sys.argv[3])
    else:
        main()
