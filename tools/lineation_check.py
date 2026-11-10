"""
Line strength of the ground around each Step 4f candidate.

WHY: control plains gave "survivors", mostly on ground crossed by bright lines (ridge belts,
wrinkle ridges). This measures how lined the ground is, in the same units everywhere, so we
can test whether lined ground predicts false alarms. Rules: notes/session_2026-11-09_lineation.md

  A  texture amplitude (dB): fine detail (< ~1 km) present in BOTH cycles. C1 detail x C3 detail,
     averaged over ~2.4 km. Speckle differs between cycles, so it cancels.
  C  line coherence (0-1): 0 = detail points every way, 1 = it all runs one way.
  L  line strength = A x C.

Run:  python3 tools/lineation_check.py ctrl_kunapipi ctrl_niobe ...     (needs Step 4d and 4f outputs)
Out:  output/<slug>/lineation.csv  (one row per trustworthy candidate)
      output/<slug>/lineation_bg.npy (background L, A, C at random points in the zone)
"""
import csv
import os
import sys
import tomllib

import numpy as np
from scipy import ndimage

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R_KM = 6051.8
DB_PER_DN = 0.2          # Magellan MIDR: 5 DN per dB
HP_PX = 3                # high-pass scale: 3 px ~ 0.9 km
WIN_PX = 8               # averaging window sigma: 8 px ~ 2.4 km
N_BG = 3000
SEED = 20261109


def _norm_smooth(x, ok, s):
    """Gaussian smoothing that ignores missing pixels."""
    w = ndimage.gaussian_filter(ok.astype(np.float32), s)
    v = ndimage.gaussian_filter(np.where(ok, x, 0).astype(np.float32), s)
    with np.errstate(invalid="ignore", divide="ignore"):
        return v / w, w


def maps(slug):
    d = np.load(os.path.join(HERE, "data", slug, "ortho_c1_c3.npz"))
    lat, lon = d["lat"], d["lon"]
    n = len(lon) // 4 * 4

    def prep(k):
        a = d[k].astype(np.float32)[:, :n]
        a[(a <= 0) | (a >= 252)] = np.nan
        with np.errstate(invalid="ignore"):
            return np.nanmean(a.reshape(a.shape[0], -1, 4), 2) * DB_PER_DN      # ~300 m pixels, dB
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        a, b = prep("c1"), prep("c3")
    lon4 = lon[:n].reshape(-1, 4).mean(1)
    ok = np.isfinite(a) & np.isfinite(b)
    sa, _ = _norm_smooth(a, ok, HP_PX)
    sb, _ = _norm_smooth(b, ok, HP_PX)
    ha, hb = np.where(ok, a - sa, 0), np.where(ok, b - sb, 0)
    P, w = _norm_smooth(ha * hb, ok, WIN_PX)
    A = np.sqrt(np.clip(P, 0, None))
    # gradients of lightly smoothed images, in dB per pixel (pixels are ~square)
    ga, _ = _norm_smooth(a, ok, 1)
    gb, _ = _norm_smooth(b, ok, 1)
    gay, gax = np.gradient(np.where(ok, ga, 0))
    gby, gbx = np.gradient(np.where(ok, gb, 0))
    okg = ndimage.binary_erosion(ok, iterations=2)
    Jxx, _ = _norm_smooth(gax * gbx, okg, WIN_PX)
    Jyy, _ = _norm_smooth(gay * gby, okg, WIN_PX)
    Jxy, _ = _norm_smooth((gax * gby + gay * gbx) / 2, okg, WIN_PX)
    tr = Jxx + Jyy
    with np.errstate(invalid="ignore", divide="ignore"):
        C = np.where(tr > 0, np.sqrt((Jxx - Jyy) ** 2 + 4 * Jxy ** 2) / tr, 0)
    C = np.clip(C, 0, 1)
    good = w >= 0.8
    return lat, lon4, np.where(good, A, np.nan), np.where(good, C, np.nan)


def main(slugs):
    for slug in slugs:
        t = tomllib.load(open(os.path.join(HERE, "targets", slug + ".toml"), "rb"))
        flat = {k: v for sec in t.values() if isinstance(sec, dict) for k, v in sec.items()} | \
               {k: v for k, v in t.items() if not isinstance(v, dict)}
        lat0, lon0, zone = flat["lat"], flat["lon_east"], flat["zone_km"]
        lat, lon, A, C = maps(slug)
        L = A * C
        LA, LO = np.meshgrid(np.radians(lat), np.radians(lon), indexing="ij")
        dist = R_KM * np.hypot(LA - np.radians(lat0), (LO - np.radians(lon0)) * np.cos(np.radians(lat0)))
        pool = np.flatnonzero((dist < zone) & np.isfinite(L))
        rng = np.random.default_rng(SEED)
        k = rng.choice(pool, min(N_BG, pool.size), replace=False)
        bg = np.stack([L.flat[k], A.flat[k], C.flat[k]])
        np.save(os.path.join(HERE, "output", slug, "lineation_bg.npy"), bg)
        rows = list(csv.DictReader(open(os.path.join(HERE, "output", slug, "screener4f_candidates.csv"))))
        out = []
        for r in rows:
            i = int(round((float(r["lat"]) - lat[0]) / (lat[1] - lat[0])))
            j = int(round((float(r["lon_east"]) - lon[0]) / (lon[1] - lon[0])))
            inside = 0 <= i < L.shape[0] and 0 <= j < L.shape[1]
            v = [m[i, j] if inside else np.nan for m in (L, A, C)]
            pct = [float((bg[q] < v[q]).mean() * 100) if np.isfinite(v[q]) else np.nan for q in range(3)]
            out.append(dict(rank=r["rank"], sign=r["sign"], verdict=r["verdict"], peak_sigma=r["peak_sigma"],
                            area_km2=r["area_km2"], lat=r["lat"], lon_east=r["lon_east"],
                            L=f"{v[0]:.3f}", A=f"{v[1]:.3f}", C=f"{v[2]:.3f}",
                            L_pct=f"{pct[0]:.0f}", A_pct=f"{pct[1]:.0f}", C_pct=f"{pct[2]:.0f}"))
        with open(os.path.join(HERE, "output", slug, "lineation.csv"), "w", newline="") as f:
            wr = csv.DictWriter(f, fieldnames=list(out[0]))
            wr.writeheader()
            wr.writerows(out)
        print(f"{slug}: background L median {np.median(bg[0]):.3f}, 90th pct {np.percentile(bg[0], 90):.3f}; "
              f"A median {np.median(bg[1]):.2f} dB; C median {np.median(bg[2]):.2f}; {len(out)} candidates")


if __name__ == "__main__":
    main(sys.argv[1:])
