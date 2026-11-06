"""
Screener Step 4d — Does the parallax correction actually line Cycle 1 and Cycle 3 up?

WHY: The USGS mosaics are projected onto a perfect 6051 km sphere. Real ground
that sits higher than that sphere appears shifted TOWARD the radar (west) by
height x cot(incidence angle). Cycle 3's steeper angle (16.4° vs 30.7°) shifts
it about 1.7x further, so at Kunapipi Cycle 3 sat ~2.4 km west of Cycle 1.
Step 4c undid this using the stereo DEM. Here we check that it worked: after
correcting both images, matching features should line up (shift ≈ 0), and the
shift should no longer grow with elevation.

WHAT WE FOUND (2026-10-10): the simple "6051 km sphere" model is wrong in two ways.
  (a) Parallax follows LOCAL relief — height minus a ~70 km smoothed surface —
      as if the SAR processor used a smooth regional reference surface. With that,
      the measured height dependence matches theory (1.72 m per m) with no tuning.
  (b) On top of that, C3 sits a constant ~2.5 km further west of C1 (an orbit /
      processing registration offset between the cycles; cause unknown).
So the correction is: parallax on local relief (theory slope, fixed) + a C3 offset
fitted from the data. To keep the test honest, the offset is fitted on half the
windows (checkerboard) and the result is judged on the OTHER half.

UPDATE (2026-11-05, Sif Mons): the C3 offset is NOT one constant. It is constant within
north-south strips (groups of C3 orbits) and jumps between them: at Sif the N-S part runs
−1190 / −955 / −300 / +250 m strip by strip, beyond the old ±900 m search. So the N-S search
is now ±3 km, and the offset at each point is the median of the nearest training windows,
with east-west distance counted OFFSET_EW_WEIGHT times (so neighbours come from the same
strip). One constant is still reported, and its test-window result printed for comparison.

HOW:
  1. Average both mosaics to 300 m (linear power), then in ~19 km windows find the
     2-D shift that best matches C3 to C1 (cross-correlation of high-passed
     brightness, sub-pixel peak). This works far better than 75 m strips, because
     C1 and C3 look quite different (different angles and speckle).
  2. Fit the model on the training windows.
  3. Orthorectify both images (each output pixel = true ground position; read the
     image where the radar actually displayed it) with (i) the naive sphere model
     and (ii) the fitted model, and re-measure the shifts on the test windows.

Outputs:
  output/<target>/screener4d_alignment.png
  data/<target>/ortho_c1_c3.npz   (corrected images, for later steps)

Run: python3 screener4d_alignment_check.py --target kunapipi   (needs the 4a/4b caches; ~1–2 min)
"""
import os
import warnings  # noqa: E401

import numpy as np
from scipy import ndimage
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import screener4a_fullres as s4a
from screener4b_c3_noise_mask import load_pairs
from screener4c_slope_bias_model import INC_C1, INC_C3, REF_Z, incidence, look_geometry

HERE = s4a.HERE
R = s4a.R
W, SX, SY = 64, 20, 10      # 300 m pixels: 64 px (19 km) windows; search ±20 px E-W, ±10 px N-S
Z_CONF = 5.0                # match peak must stand this many sigmas above the background
RELIEF_CANDIDATES = (30, 40, 50, 60, 70, 80, 100, 125, 150)   # km; chosen on training windows
OFFSET_K = 7                # training windows whose median gives the local C3 offset
OFFSET_EW_WEIGHT = 4.0      # east-west distance counts this many times (offsets change across strips)


def dem_height_on(rlat, rlon):
    """DEM elevation (m, relative to the 6051 km image sphere) at every radar sample.
    Gaps in the stereo DEM are filled from the nearest valid pixel."""
    z, tf, cm = s4a.load_dem()
    _, _, zs, _, _ = s4a.slope_maps(z, tf, cm)
    miss = np.isnan(zs)
    idx = ndimage.distance_transform_edt(miss, return_distances=False, return_indices=True)
    filled = zs[tuple(idx)]
    la, lo = np.meshgrid(np.radians(rlat), np.radians(rlon - cm), indexing="ij")
    col = np.clip(((R * lo * np.cos(la) - tf.c) / tf.a).astype(int), 0, zs.shape[1] - 1)
    row = np.clip(((R * la - tf.f) / tf.e).astype(int), 0, zs.shape[0] - 1)
    return filled[row, col] - REF_Z, miss[row, col]


def local_relief(h, rlat, km):
    """Height minus a Gaussian-smoothed (sigma = km) reference surface."""
    sig = (km / 0.3, km / (0.075 * np.cos(np.radians(np.mean(rlat)))))
    return h - ndimage.gaussian_filter(h, sig, mode="nearest")


def _offset_tree(tab):
    from scipy.spatial import cKDTree
    lat0 = np.radians(np.mean(tab[:, 0]))
    xy = lambda la, lo: np.column_stack([np.radians(lo) * np.cos(lat0) * R * OFFSET_EW_WEIGHT, np.radians(la) * R])
    return cKDTree(xy(tab[:, 0], tab[:, 1])), xy


def local_offsets(tab, lat, lon, leave_one_out=False):
    """Local C3 offset (east m, north m) at points (lat, lon): median of the OFFSET_K nearest
    training windows in tab = rows of (lat, lon, offset east, offset north)."""
    tree, xy = _offset_tree(tab)
    k = OFFSET_K + (1 if leave_one_out else 0)
    _, idx = tree.query(xy(np.ravel(lat), np.ravel(lon)), k)
    if leave_one_out:
        idx = idx[:, 1:]
    return (np.median(tab[idx, 2], 1).reshape(np.shape(lat)),
            np.median(tab[idx, 3], 1).reshape(np.shape(lat)))


def offset_grids(tab, rlat, rlon, step=8):
    """local_offsets on the full radar grid (computed every `step` pixels, then interpolated)."""
    ri, cj = np.arange(0, len(rlat), step), np.arange(0, len(rlon), step)
    la, lo = np.meshgrid(rlat[ri], rlon[cj], indexing="ij")
    oe, on = local_offsets(tab, la, lo)
    up = lambda g: np.array([np.interp(np.arange(len(rlon)), cj, row) for row in
                             np.array([np.interp(np.arange(len(rlat)), ri, col) for col in g.T]).T],
                            np.float32)
    return up(oe), up(on)


def offsets(d, rlat, rlon):
    """C3 offset (east, north) to pass to orthorectify, from a saved ortho_c1_c3.npz."""
    if "off_tab" in d:
        return offset_grids(d["off_tab"], rlat, rlon)
    return float(d["off_e"]), float(d["off_n"])           # caches made before 2026-11-05


def orthorectify(img, rlat, rlon, h, theta_tab, off_e=0.0, off_n=0.0):
    """Resample one image so each pixel shows the ground at its true position.
    h = height that causes parallax; (off_e, off_n) = extra offset (m) of where this image
    displays features (e.g. C3 shows everything 2.5 km west -> off_e = -2500): constants, or
    arrays the shape of the image (see offset_grids)."""
    a = img.astype(np.float32)
    a[img == 0] = np.nan
    la = rlat[:, None] * np.ones((1, len(rlon)))
    _, az = look_geometry(la)
    shift = h / np.tan(np.radians(incidence(la, theta_tab)))       # metres toward the radar
    de = -shift * np.sin(np.radians(az)) + off_e                     # where the image shows it
    dn = -shift * np.cos(np.radians(az)) + off_n
    src_c = (rlon[None, :] + np.degrees(de / (R * np.cos(np.radians(la)))) - rlon[0]) / (rlon[1] - rlon[0])
    src_r = (la + np.degrees(dn / R) - rlat[0]) / (rlat[1] - rlat[0])
    c0 = np.clip(np.floor(src_c).astype(int), 0, len(rlon) - 2)
    r0 = np.clip(np.floor(src_r).astype(int), 0, len(rlat) - 2)
    wc = np.clip(src_c - c0, 0, 1)
    wr = np.clip(src_r - r0, 0, 1)
    out = ((1 - wr) * ((1 - wc) * a[r0, c0] + wc * a[r0, c0 + 1])
           + wr * ((1 - wc) * a[r0 + 1, c0] + wc * a[r0 + 1, c0 + 1]))
    out[(src_c < 0) | (src_c > len(rlon) - 1) | (src_r < 0) | (src_r > len(rlat) - 1)] = np.nan
    return out


def to_300m(a):
    """75 m columns -> 300 m: average 4 columns in linear power (0.2 dB per DN)."""
    n = a.shape[1] // 4 * 4
    p = 10 ** (((a[:, :n] - 1) / 5 - 20) / 10)
    with np.errstate(invalid="ignore"), warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        return 10 * np.log10(np.nanmean(p.reshape(a.shape[0], -1, 4), 2))


def match_windows(a1, a3, rlat, rlon, h):
    """2-D shift of C3 relative to C1 per window (metres; +dx = C3 east, +dy = C3 north)."""
    a1, a3 = to_300m(a1), to_300m(a3)
    hc = h[:, :h.shape[1] // 4 * 4].reshape(h.shape[0], -1, 4).mean(2)
    hp = lambda w: w - ndimage.gaussian_filter(w, 4)
    fill = lambda w: np.where(np.isnan(w), np.nanmean(w), w)
    res = []
    for i in range(SY, a1.shape[0] - W - SY, W // 2):
        for j in range(SX, a1.shape[1] - W - SX, W // 2):
            w3 = a3[i:i + W, j:j + W]
            if np.isnan(w3).mean() > 0.05:
                continue
            y = hp(fill(w3))
            cc = np.full((2 * SY + 1, 2 * SX + 1), np.nan)
            for dy in range(-SY, SY + 1):
                for dx in range(-SX, SX + 1):
                    w1 = a1[i - dy:i - dy + W, j - dx:j - dx + W]
                    if np.isnan(w1).mean() > 0.05:
                        continue
                    x = hp(fill(w1))
                    cc[dy + SY, dx + SX] = (x * y).sum() / np.sqrt((x * x).sum() * (y * y).sum())
            if np.isnan(cc).mean() > 0.1:
                continue
            ky, kx = np.unravel_index(np.nanargmax(cc), cc.shape)
            zsc = (cc[ky, kx] - np.nanmedian(cc)) / np.nanstd(cc)
            edge = kx in (0, 2 * SX) or ky in (0, 2 * SY)
            sub = lambda m1, m0, p1: 0.5 * (m1 - p1) / (m1 - 2 * m0 + p1) if np.isfinite(m1 + p1) and (m1 - 2 * m0 + p1) < 0 else 0.0
            fx = 0.0 if edge else sub(cc[ky, kx - 1], cc[ky, kx], cc[ky, kx + 1])
            fy = 0.0 if edge else sub(cc[ky - 1, kx], cc[ky, kx], cc[ky + 1, kx])
            # C1 at (i - dy, j - dx) matches C3 at (i, j): C3 − C1 = +dx cols (east), +dy rows (south).
            # Mosaic columns are 75 m only at the equator: on the ground they're 75·cos(lat) wide.
            lat_w = rlat[i + W // 2]
            res.append((lat_w, rlon[4 * (j + W // 2)], (kx - SX + fx) * 300.0 * np.cos(np.radians(lat_w)),
                        -(ky - SY + fy) * 300.0, zsc, hc[i + W // 2, j + W // 2], edge, i, j))
    return np.array(res)


def summarise(name, m, sel=None):
    good = (m[:, 4] > Z_CONF) & (m[:, 6] == 0)
    if sel is not None:
        good &= sel
    g = m[good]
    fit = np.polyfit(g[:, 5], g[:, 2], 1)
    q = np.percentile(g[:, 2], [25, 50, 75])
    print(f"  {name:22s}: {good.sum():4d} matches | E-W shift median {q[1]:+6.0f} m "
          f"(middle half {q[0]:+.0f} to {q[2]:+.0f}) | N-S median {np.median(g[:, 3]):+5.0f} m | "
          f"trend with height {fit[0]:+.2f} m/m")
    return g, fit


def checkerboard(m):
    """Training windows = even (row, col) block parity; test = odd."""
    return ((m[:, 7] // (W // 2) + m[:, 8] // (W // 2)) % 2 == 0)


def main():
    c1, rlat, rlon = load_pairs("LeftLook")
    c3, _, _ = load_pairs("StereoLook")
    r1, r3 = c1[:, 0, :].astype(np.float32), c3[:, 0, :].astype(np.float32)
    r1[c1[:, 0, :] == 0] = np.nan
    r3[c3[:, 0, :] == 0] = np.nan

    h, dem_gap = dem_height_on(rlat, rlon)
    print(f"Height above the 6051 km image sphere in the box: median {np.median(h):.0f} m, "
          f"range {np.percentile(h, 1):.0f} to {np.percentile(h, 99):.0f} m")
    th1, th3 = incidence(s4a.LAT0, INC_C1), incidence(s4a.LAT0, INC_C3)
    k = 1 / np.tan(np.radians(th3)) - 1 / np.tan(np.radians(th1))
    print(f"Theory: C3 sits {k:.2f} m further toward the radar (west) per m of height "
          f"-> {k * np.median(h):.0f} m at the median height.\n")

    print("Matching raw images ...")
    m_raw = match_windows(r1, r3, rlat, rlon, h)
    train = checkerboard(m_raw)
    good = (m_raw[:, 4] > Z_CONF) & (m_raw[:, 6] == 0)

    # Fit the model on TRAINING windows only: shift = −k·relief + offset, with k fixed by
    # theory. The only choices are the reference-surface smoothing scale and the offset, which
    # varies strip by strip (local median of training windows; leave-one-out when choosing).
    blk = lambda a: a[:, :a.shape[1] // 4 * 4].reshape(a.shape[0], -1, 4).mean(2)
    at_w = lambda a, m: blk(a)[m[:, 7].astype(int) + W // 2, m[:, 8].astype(int) + W // 2]
    t = good & train
    print(f"  choosing the reference-surface scale on {t.sum()} training windows:")
    best = None
    for km in RELIEF_CANDIDATES:
        rel = local_relief(h, rlat, km)
        x = at_w(rel, m_raw[t])
        free = np.polyfit(x, m_raw[t, 2], 1)[0]
        off = np.median(m_raw[t, 2] + k * x)
        tab = np.column_stack([m_raw[t, 0], m_raw[t, 1], m_raw[t, 2] + k * x, m_raw[t, 3]])
        loc_e, _ = local_offsets(tab, tab[:, 0], tab[:, 1], leave_one_out=True)
        spread = np.std(tab[:, 2] - loc_e)
        print(f"    {km:4d} km: free-fit slope {free:+.2f} m/m (theory {-k:+.2f}), "
              f"fixed-slope residual {spread:4.0f} m")
        if best is None or spread < best[0]:
            best = (spread, km, rel, off, tab)
    _, RELIEF_KM, relief, off_e, off_tab = best
    off_n = np.median(m_raw[t, 3])
    print(f"  -> {RELIEF_KM} km. Beyond parallax on local relief, C3 shows features on average {off_e:+.0f} m east / "
          f"{off_n:+.0f} m north of C1;")
    pe, pn = np.percentile(off_tab[:, 2], [10, 90]), np.percentile(off_tab[:, 3], [10, 90])
    print(f"     strip by strip (10th–90th percentile of training windows): east {pe[0]:+.0f} to {pe[1]:+.0f} m, "
          f"north {pn[0]:+.0f} to {pn[1]:+.0f} m")
    grid_e, grid_n = offset_grids(off_tab, rlat, rlon)

    print("Orthorectifying ...")
    s1 = orthorectify(c1[:, 0, :], rlat, rlon, h, INC_C1)                      # naive sphere model
    s3 = orthorectify(c3[:, 0, :], rlat, rlon, h, INC_C3)
    o1 = orthorectify(c1[:, 0, :], rlat, rlon, relief, INC_C1)                 # fitted model
    o3c = orthorectify(c3[:, 0, :], rlat, rlon, relief, INC_C3, off_e, off_n)    # one constant offset
    o3 = orthorectify(c3[:, 0, :], rlat, rlon, relief, INC_C3, grid_e, grid_n)
    np.savez_compressed(os.path.join(s4a.CACHE, "ortho_c1_c3.npz"), c1=o1.astype(np.float16),
                        c3=o3.astype(np.float16), lat=rlat, lon=rlon, dem_gap=dem_gap,
                        off_e=off_e, off_n=off_n, off_tab=off_tab, relief_km=RELIEF_KM)

    print("Matching corrected images ...")
    m_sph = match_windows(s1, s3, rlat, rlon, h)
    m_con = match_windows(o1, o3c, rlat, rlon, h)
    m_ort = match_windows(o1, o3, rlat, rlon, h)

    print("\nResults on the held-out TEST windows (never used for fitting):")
    g_raw, f_raw = summarise("raw", m_raw, ~checkerboard(m_raw))
    g_sph, f_sph = summarise("sphere model", m_sph, ~checkerboard(m_sph))
    g_con, _ = summarise("constant offset", m_con, ~checkerboard(m_con))
    g_ort, f_ort = summarise("fitted model", m_ort, ~checkerboard(m_ort))

    within = lambda g, d: np.mean(np.hypot(g[:, 2], g[:, 3]) <= d)
    print(f"\n  Share of test matches within 300 m (one 300 m pixel): raw {within(g_raw, 300):.0%}, "
          f"sphere {within(g_sph, 300):.0%}, constant {within(g_con, 300):.0%}, fitted {within(g_ort, 300):.0%}")
    print(f"  Share within 600 m:                                  raw {within(g_raw, 600):.0%}, "
          f"sphere {within(g_sph, 600):.0%}, constant {within(g_con, 600):.0%}, fitted {within(g_ort, 600):.0%}")
    print(f"  Typical remaining misalignment (fitted, robust spread): "
          f"{1.4826 * np.median(np.abs(g_ort[:, 2] - np.median(g_ort[:, 2]))):.0f} m E-W")

    # ------------------------------------------------------------ figure
    fig = plt.figure(figsize=(19, 13))
    gs = fig.add_gridspec(2, 4)

    # Visual: colour overlay (C1 red, C3 cyan) on a high-relief patch, before / after
    zi = np.unravel_index(np.nanargmax(ndimage.uniform_filter(np.nan_to_num(h), 61)
                                       * ~np.isnan(r3) * ~np.isnan(r1)), h.shape)
    ri, cj = zi
    rr = slice(max(ri - 60, 0), ri + 60)                 # 120 rows x 300 m = 36 km
    cc_ = slice(max(cj - 240, 0), cj + 240)              # 480 cols x 75 m = 36 km
    ext = [rlon[cc_][0], rlon[cc_][-1], rlat[rr][-1], rlat[rr][0]]

    def overlay(ax, a, b, title):
        def nrm(x):
            v = x[~np.isnan(x)]
            lo_, hi_ = np.percentile(v, [2, 98]) if v.size else (0, 1)
            return np.clip((np.nan_to_num(x, nan=lo_) - lo_) / (hi_ - lo_), 0, 1)
        A, B = nrm(a[rr, cc_]), nrm(b[rr, cc_])
        ax.imshow(np.dstack([A, B, B]), extent=ext, aspect=1 / np.cos(np.radians(s4a.LAT0)),
                  interpolation="nearest")
        ax.set_title(title, fontsize=10)
        ax.set_xlabel("Longitude (°E)")
        ax.set_ylabel("Latitude (°)")

    overlay(fig.add_subplot(gs[0, 0]), r1, r3,
            f"RAW overlay — C1 red, C3 cyan\n(~{np.median(h[rr, cc_]):.0f} m above the sphere: "
            "colour fringes = misaligned)")
    overlay(fig.add_subplot(gs[0, 1]), o1, o3,
            "CORRECTED overlay (fitted model)\n(features grey where C1 and C3 agree)")

    ax = fig.add_subplot(gs[0, 2:])
    bins = np.arange(-SX * 300, SX * 300 + 1, 150)
    ax.hist(g_raw[:, 2], bins, alpha=0.6, color="#d95f02", label=f"raw (n={len(g_raw)})")
    ax.hist(g_sph[:, 2], bins, alpha=0.5, color="#7570b3", label=f"sphere model (n={len(g_sph)})")
    ax.hist(g_ort[:, 2], bins, alpha=0.6, color="#1b9e77", label=f"fitted model (n={len(g_ort)})")
    ax.axvline(0, color="k", lw=1)
    ax.set_xlabel("C3 − C1 east-west shift (m)   negative = C3 west of C1")
    ax.set_ylabel("confident window matches")
    ax.set_title("Measured misalignment (held-out test windows)")
    ax.legend()

    ax = fig.add_subplot(gs[1, :2])
    hh = np.array([g_raw[:, 5].min(), g_raw[:, 5].max()])
    ax.scatter(g_raw[:, 5], g_raw[:, 2], s=14, color="#d95f02", alpha=0.6, label="raw")
    ax.scatter(g_sph[:, 5], g_sph[:, 2], s=10, color="#7570b3", alpha=0.4, label="sphere model")
    ax.scatter(g_ort[:, 5], g_ort[:, 2], s=14, color="#1b9e77", alpha=0.6, label="fitted model")
    ax.plot(hh, -k * hh, "k--", lw=1, label=f"sphere-parallax theory (−{k:.2f} m/m)")
    ax.plot(hh, np.polyval(f_raw, hh), color="#d95f02", lw=1.5, label=f"raw fit ({f_raw[0]:+.2f} m/m)")
    ax.plot(hh, np.polyval(f_ort, hh), color="#1b9e77", lw=1.5,
            label=f"fitted-model trend ({f_ort[0]:+.2f} m/m)")
    ax.axhline(0, color="k", lw=0.5)
    ax.set_xlabel("height above the 6051 km image sphere (m)")
    ax.set_ylabel("C3 − C1 shift (m)")
    ax.set_title("Shift vs height: sphere model over-corrects high ground; fitted model is flat")
    ax.legend(fontsize=8)

    ax = fig.add_subplot(gs[1, 2:])
    sc = ax.scatter(g_ort[:, 1], g_ort[:, 0], c=np.hypot(g_ort[:, 2], g_ort[:, 3]), cmap="viridis", vmin=0, vmax=900, s=30,
                    edgecolor="k", lw=0.3)
    zx, zy = s4a.circle(s4a.ZONE_KM)
    ax.plot(zx, zy, "k--", lw=1)
    ax.set_aspect(1 / np.cos(np.radians(s4a.LAT0)))
    ax.set_xlim(rlon[0], rlon[-1])
    ax.set_ylim(rlat[-1], rlat[0])
    fig.colorbar(sc, ax=ax, shrink=0.8, label="remaining misalignment (m)")
    ax.set_title(f"Where the corrected images were checked (dashed = {s4a.ZONE_KM} km zone)")
    ax.set_xlabel("Longitude (°E)")
    ax.set_ylabel("Latitude (°)")

    fig.suptitle(f"{s4a.NAME} — Cycle 1 / Cycle 3 alignment check (stereo-parallax correction)",
                 fontsize=14)
    fig.tight_layout()
    png = s4a.T.out("screener4d_alignment.png")
    fig.savefig(png, dpi=130, bbox_inches="tight")
    print(f"\nSaved {png}")


if __name__ == "__main__":
    main()
