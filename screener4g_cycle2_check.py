"""
Screener Step 4g — Use Magellan Cycle 2 (Aug 1991) as a third date for the C1–C3 candidates.

WHY: Steps 4e–4f left a few outlier patches on trustworthy ground between Cycle 1 (~Nov 1990)
and Cycle 3 (30 Mar 1992) that the small-topography filter didn't explain. Cycle 2 imaged
Kunapipi on 2–8 Aug 1991, roughly halfway between. If a patch really CHANGED, then in Cycle 2
it must look like Cycle 1 (change happened after Aug 1991) or like Cycle 3 (change happened
before) — the surface can't be "halfway changed" twice. If the C1–C3 difference was a
geometry or noise artefact, Cycle 2 has no reason to match either.

WARNING (2026-11-10): the reasoning above did not survive a control test. On a plain with no reported
change, bright candidates and most bright-in-C3 ground also read "like C1" in Cycle 2. So "like C1" is NOT
evidence of change. See notes/session_2026-11-10_cycle2_control.md.

CAVEAT BUILT INTO THE TEST: Cycle 2 looked from the OPPOSITE side (right-looking, from the
east) at 25.2° incidence. On flat ground that mostly doesn't matter; on slopes and small relief
it does. So we run the identical test on candidates already classified as small topography
(controls) to see what an artefact looks like in this test.

DATA: Cycle 2 full-resolution F-BIDR strips (orbits ~2740–2770, PDS4 bundle), fetched with
HTTP range requests (only the image lines near each candidate). Georeferencing: sinusoidal,
lat = fy·75/R, lon = lon0 + (fx + col)·75/(R cos lat), R = 6051.8 km (verified July 2026).
C2 is binned onto the Step 4d grid over the whole box, then aligned to (corrected) C1 the same
way Step 4d aligned C3: parallax on local relief — but toward the EAST, because C2's radar was
to the east — at the theoretical cot(25.2°) = 2.12 m per m, plus one constant offset, fitted on
training windows and checked on held-out windows. (Matching chips one at a time failed: C1 and
C2 look too different from opposite sides for small windows to lock on.)

FIXES 2026-11-09 (found at Niobe, where the first run was too noisy to decide anything):
  1. Brightness levelling. Each C2 strip brightens ~6 dB from its west edge to its east edge; overlapping
     strips made sharp seams in the mosaic. Each strip's own cross-track profile is now removed, then
     whole strips are levelled against each other where they overlap. C1/C3 are not used for this.
  2. Place-by-place alignment. After parallax + constant offset, what's left varies across the box
     (each orbit has its own small position error), so, as Step 4d does for C3, the offset is the
     local median of nearby training windows. Niobe held-out: 75% -> 99% within 600 m.

MEASURE: each candidate's brightness contrast (disk vs a 2–8 km surrounding ring, in dB) in C1,
C2 and C3, with an uncertainty from same-size disks placed at random in the surroundings.
  f = (C2 − C1) / (C3 − C1):  f ≈ 0 -> C2 looks like C1;  f ≈ 1 -> C2 looks like C3.

Outputs:
  output/<target>/screener4g_cycle2.png, output/<target>/screener4g_cycle2_chips.png, output/<target>/screener4g_cycle2.csv
  data/<target>/c2/ (cached linemeta + fetched image lines)

Run: python3 screener4g_cycle2_check.py --target kunapipi   (first run downloads ~70 MB of line tables)
"""
import csv
import os
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from scipy import ndimage
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import screener4a_fullres as s4a

HERE = s4a.HERE
C2_DIR = os.path.join(s4a.CACHE, "c2")
FBIDR = "https://pds-geosciences.wustl.edu/mgn/urn-nasa-pds-magellan_fbidr/data"
R_FB = 6051800.0          # F-BIDR projection radius
if s4a.T.c2_orbits is None:
    raise SystemExit(f"{s4a.T.name}: Cycle 2 never imaged this target (no [cycle2] in its settings file), "
                     "so there is no third date to check. Step 4g skipped.")
ORBITS = s4a.T.c2_orbits     # Cycle 2 orbits covering the target (from the target file)
CHIP_KM = 15              # half-width of the area fetched / aligned around each candidate
RING_KM = (2, 8)          # surroundings for the contrast measurement (beyond the disk edge)


def orbit_dirs():
    """Available F-BIDR product directory for each orbit in ORBITS."""
    out = {}
    for start in sorted({o // 100 * 100 for o in ORBITS}):
        rng = f"orbits_{start:04d}_to_{start + 99:04d}"
        html = subprocess.run(["curl", "-s", f"{FBIDR}/{rng}/"], capture_output=True, text=True).stdout
        for v in sorted(set(re.findall(r"fbidr_(\d+)_v(\d)", html))):
            o = int(v[0])
            if o in ORBITS:
                out[o] = f"{FBIDR}/{rng}/fbidr_{o}_v{v[1]}/fbidr_{o}_v{v[1]}"
    return out


def label_lon0(base):
    x = subprocess.run(["curl", "-s", base + "_eq.xml"], capture_output=True, text=True).stdout
    phase = re.search(r"<mgn:mission_phase_name>([^<]+)<", x).group(1)
    look = re.search(r"<mgn:radar_look_direction>([^<]+)<", x).group(1)
    return float(re.search(r"projection_origin_lon>([-\d.]+)<", x).group(1)), phase, look


def linemeta(o, base):
    path = os.path.join(C2_DIR, f"lm_{o}.npy")
    if os.path.exists(path):
        return np.load(path)
    txt = subprocess.run(["curl", "-s", base + "_eq_linemeta.csv"], capture_output=True, text=True).stdout
    a = np.loadtxt(txt.splitlines()[1:], delimiter=",", dtype=np.int64)
    np.save(path, a)
    return a


def fetch_lines(o, base, l0, l1):
    """Image lines l0..l1-1 (512 bytes each) via an HTTP range request (cached)."""
    path = os.path.join(C2_DIR, f"img_{o}_{l0}_{l1}.npy")
    if os.path.exists(path):
        return np.load(path)
    raw = subprocess.run(["curl", "-s", "-r", f"{l0 * 512}-{l1 * 512 - 1}", base + "_eq_data.img"],
                         capture_output=True).stdout
    a = np.frombuffer(raw, np.uint8).reshape(-1, 512)
    np.save(path, a)
    return a


def c2_samples(orbits, lat0, lon0, half_km):
    """All valid C2 pixels (lat, lon, DN) within half_km of a point, from every covering orbit."""
    dlat = np.degrees(half_km * 1000 / R_FB)
    dlon = dlat / np.cos(np.radians(lat0))
    out = []
    for o, (base, lon_c, lm) in orbits.items():
        lat = np.degrees(lm[:, 4] * 75 / R_FB)
        sel = np.flatnonzero(np.abs(lat - lat0) < dlat)
        if sel.size == 0:
            continue
        cols = np.arange(512)
        lon_first = lon_c + np.degrees(lm[sel, 5] * 75 / (R_FB * np.cos(np.radians(lat[sel]))))
        lon_last = lon_first + np.degrees(511 * 75 / (R_FB * np.cos(np.radians(lat[sel]))))
        hit = sel[(lon_last > lon0 - dlon) & (lon_first < lon0 + dlon)]
        if hit.size == 0:
            continue
        l0, l1 = hit.min(), hit.max() + 1
        img = fetch_lines(o, base, l0, l1)
        la = lat[l0:l1, None] * np.ones((1, 512))
        lo = lon_c + np.degrees((lm[l0:l1, 5, None] + cols[None, :]) * 75 /
                                (R_FB * np.cos(np.radians(lat[l0:l1, None]))))
        ok = (img > 0) & (img < 252) & (np.abs(la - lat0) < dlat) & (np.abs(lo - lon0) < dlon)
        out.append(np.stack([la[ok], lo[ok], img[ok].astype(float), np.full(ok.sum(), o)], 1))
    return np.concatenate(out) if out else np.zeros((0, 4))


def cross_track_profile(img, ok):
    """Brightness (dB) vs image column, from the strip itself: the median over all lines of each column,
    smoothed with a cubic. Terrain averages out over hundreds of km of strip; what's left is the
    instrument's cross-track ramp. Returned with zero median so it only reshapes, not re-levels."""
    db = np.where(ok, to_db(img.astype(float)), np.nan)
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        med = np.nanmedian(db, 0)
    n = ok.sum(0)
    cols = np.arange(img.shape[1])
    use = n > max(50, 0.2 * n.max())
    if use.sum() < 50:
        return np.zeros(img.shape[1])
    prof = np.polyval(np.polyfit(cols[use], med[use], 3, w=np.sqrt(n[use])), cols)
    return prof - np.median(prof[use])


def orbit_offsets(per, min_cells=30):
    """Per-orbit brightness offsets (dB) from overlaps between strips, by least squares on the median
    difference of every overlapping pair (mean offset fixed at 0). C1 is not used, so the levelling
    can't 'remove' a real C1-to-C2 change."""
    O = sorted(per)
    rows, rhs, wts = [], [], []
    for a_i, a in enumerate(O):
        for b_i in range(a_i + 1, len(O)):
            b = O[b_i]
            m = np.isfinite(per[a]) & np.isfinite(per[b])
            if m.sum() < min_cells:
                continue
            r = np.zeros(len(O))
            r[a_i], r[b_i] = 1, -1
            rows.append(r)
            rhs.append(np.median(per[a][m] - per[b][m]))
            wts.append(np.sqrt(m.sum()))
    rows.append(np.ones(len(O)))      # sum of offsets = 0
    rhs.append(0.0)
    wts.append(100.0)
    A, y, w = np.array(rows), np.array(rhs), np.array(wts)
    x = np.linalg.lstsq(A * w[:, None], y * w, rcond=None)[0]
    resid = (A[:-1] @ x - y[:-1])
    return dict(zip(O, x)), resid


def build_c2_grid(orbits, rlat, rlon):
    """Mean C2 brightness (dB) in each cell of the Step 4d grid (rows = rlat, ~300 m apart; cols = rlon),
    raw C2 geometry. Each orbit's lines over the box are fetched with one range request (cached).

    LEVELLING (added 2026-11-09): every Cycle 2 F-BIDR strip gets ~5-6 dB brighter from its west edge to
    its east edge (found at Niobe; the stripes in the first 4g chips). Where two strips overlap, one
    strip's bright edge lies on the other's dark edge, so the mosaic had sharp seams. We (1) remove each
    strip's own cross-track profile (cross_track_profile) and (2) then level whole strips against each
    other from their overlaps (orbit_offsets). Neither step uses C1 or C3."""
    path = os.path.join(C2_DIR, "c2_grid_levelled.npz")
    if os.path.exists(path):
        z = np.load(path)
        return fill_column_gaps(z["g"].astype(np.float32)), z["orbit"]
    H, W = len(rlat), len(rlon)
    dr, dc = rlat[1] - rlat[0], rlon[1] - rlon[0]
    s_p = np.zeros(H * W)
    n_p = np.zeros(H * W)
    best_n = np.zeros(H * W)
    orbit_id = np.zeros(H * W, np.int32)
    lat_lo, lat_hi = rlat[-1] - 0.01, rlat[0] + 0.01
    def one(item):
        o, (base, lon_c, lm) = item
        lat = np.degrees(lm[:, 4] * 75 / R_FB)
        sel = np.flatnonzero((lat > lat_lo) & (lat < lat_hi))
        if sel.size == 0:
            return None
        l0, l1 = sel.min(), sel.max() + 1
        return o, l0, l1, fetch_lines(o, base, l0, l1), lat, lon_c, lm
    print("  fetching Cycle 2 image lines over the box ...")
    with ThreadPoolExecutor(8) as ex:
        results = [r for r in ex.map(one, orbits.items()) if r]
    cols = np.arange(512)
    CR, CC = 4, 16                        # 1.2 km cells for the strip-overlap levelling
    h2, w2 = H // CR, W // CC
    prepared, per = [], {}
    for o, l0, l1, img, lat, lon_c, lm in results:
        la = lat[l0:l1, None] * np.ones((1, 512))
        lo = lon_c + np.degrees((lm[l0:l1, 5, None] + cols[None, :]) * 75 /
                                (R_FB * np.cos(np.radians(lat[l0:l1, None]))))
        ok = (img > 0) & (img < 252)
        prof = cross_track_profile(img, ok)
        db = to_db(img.astype(float)) - prof[None, :]
        i = np.round((la[ok] - rlat[0]) / dr).astype(int)
        j = np.round((lo[ok] - rlon[0]) / dc).astype(int)
        inb = (i >= 0) & (i < H) & (j >= 0) & (j < W)
        if not inb.any():
            continue
        i, j, v = i[inb], j[inb], db[ok][inb]
        prepared.append((o, i, j, v, prof))
        ci = np.minimum(i // CR, h2 - 1) * w2 + np.minimum(j // CC, w2 - 1)
        s = np.bincount(ci, 10 ** (v / 10), minlength=h2 * w2)
        n = np.bincount(ci, minlength=h2 * w2)
        with np.errstate(invalid="ignore", divide="ignore"):
            per[o] = np.where(n > 20, 10 * np.log10(s / n), np.nan)
    off, resid = orbit_offsets(per)
    ramps = [p.max() - p.min() for *_, p in prepared]
    print(f"  levelling: cross-track ramp per strip {np.median(ramps):.1f} dB (range {min(ramps):.1f}-{max(ramps):.1f}) "
          f"removed; strip offsets {min(off.values()):+.2f} to {max(off.values()):+.2f} dB, overlap misfit "
          f"{np.median(np.abs(resid)):.2f} dB (median)")
    for o, i, j, v, _ in prepared:
        idx = i * W + j
        p = 10 ** ((v - off[o]) / 10)
        s_p += np.bincount(idx, p, minlength=H * W)
        cnt = np.bincount(idx, minlength=H * W)
        n_p += cnt
        better = cnt > best_n
        orbit_id[better] = o
        best_n[better] = cnt[better]
    with np.errstate(invalid="ignore", divide="ignore"):
        g = (10 * np.log10(s_p / n_p)).reshape(H, W).astype(np.float32)
    orbit_id = orbit_id.reshape(H, W)
    np.savez_compressed(path, g=g, orbit=orbit_id)
    return fill_column_gaps(g), orbit_id


def fill_column_gaps(g):
    """C2 pixels are 75 m wide but grid columns are 75·cos(lat) ≈ 62 m, so every ~6th column gets no
    pixel. Fill single-cell gaps between two valid neighbours with their mean."""
    left, right = np.roll(g, 1, 1), np.roll(g, -1, 1)
    gap = np.isnan(g) & np.isfinite(left) & np.isfinite(right)
    out = g.copy()
    out[gap] = 0.5 * (left[gap] + right[gap])
    return out


def to300(a):
    """dB image on the 75 m-column grid -> ~300 m columns (linear-power mean)."""
    import warnings
    n = a.shape[1] // 4 * 4
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        return 10 * np.log10(np.nanmean(10 ** (a[:, :n] / 10).reshape(a.shape[0], -1, 4), 2))


def _bandpass(w):
    f = np.where(np.isnan(w), np.nanmean(w), w)
    return ndimage.gaussian_filter(f, 1.5) - ndimage.gaussian_filter(f, 12)


def global_offset(a_db, b_db, rlat, search_rows=60, search_cols=160):
    """Whole-box offset of image b relative to a (metres E, N) by normalised cross-correlation of
    band-passed 300 m images, using a large central template of a."""
    from scipy import signal
    A, B = to300(a_db), to300(b_db)
    ma, mb = np.isfinite(A), np.isfinite(B)
    a = np.where(ma, _bandpass(A), 0)
    b = np.where(mb, _bandpass(B), 0)
    r0, r1 = A.shape[0] // 5, A.shape[0] * 4 // 5
    c0, c1 = A.shape[1] // 7, A.shape[1] * 6 // 7
    T = a[r0:r1, c0:c1] - a[r0:r1, c0:c1].mean()
    cc = signal.fftconvolve(b, T[::-1, ::-1], mode="same")
    nb = np.sqrt(signal.fftconvolve(b ** 2, np.ones_like(T), mode="same"))
    ncc = cc / (nb * np.sqrt((T ** 2).sum()) + 1e-9)
    ci, cj = (r0 + r1) // 2, (c0 + c1) // 2
    win = ncc[ci - search_rows:ci + search_rows + 1, cj - search_cols:cj + search_cols + 1]
    ky, kx = np.unravel_index(np.argmax(win), win.shape)
    lat_c = rlat[ci]
    return ((kx - search_cols) * 300 * np.cos(np.radians(lat_c)), -(ky - search_rows) * 300.0, win[ky, kx])


CW, CSX, CSY = 128, 16, 4      # coarse matcher: 38 km windows, search ±16 cols (~4 km) E-W, ±4 rows N-S


def coarse_match(a_db, b_db, rlat, rlon, h):
    """Per-window shift of b relative to a (m; +E, +N) from band-passed 300 m brightness."""
    A, B = to300(a_db), to300(b_db)
    H = h[:, :h.shape[1] // 4 * 4].reshape(h.shape[0], -1, 4).mean(2)
    res = []
    for i in range(CSY, A.shape[0] - CW - CSY, CW // 2):
        for j in range(CSX, A.shape[1] - CW - CSX, CW // 2):
            wb = B[i:i + CW, j:j + CW]
            if np.isnan(wb).mean() > 0.05:
                continue
            y = _bandpass(wb)
            cc = np.full((2 * CSY + 1, 2 * CSX + 1), np.nan)
            for dy in range(-CSY, CSY + 1):
                for dx in range(-CSX, CSX + 1):
                    wa = A[i - dy:i - dy + CW, j - dx:j - dx + CW]
                    if np.isnan(wa).mean() > 0.05:
                        continue
                    x = _bandpass(wa)
                    cc[dy + CSY, dx + CSX] = (x * y).sum() / np.sqrt((x * x).sum() * (y * y).sum())
            if np.isnan(cc).mean() > 0.1:
                continue
            ky, kx = np.unravel_index(np.nanargmax(cc), cc.shape)
            z = (cc[ky, kx] - np.nanmedian(cc)) / np.nanstd(cc)
            edge = kx in (0, 2 * CSX) or ky in (0, 2 * CSY)
            fx = fy = 0.0
            if not edge:
                for (m1, m0, p1), which in (((cc[ky, kx - 1], cc[ky, kx], cc[ky, kx + 1]), "x"),
                                            ((cc[ky - 1, kx], cc[ky, kx], cc[ky + 1, kx]), "y")):
                    den = m1 - 2 * m0 + p1
                    v = 0.5 * (m1 - p1) / den if np.isfinite(m1 + p1) and den < 0 else 0.0
                    fx, fy = (v, fy) if which == "x" else (fx, v)
            lat_w = rlat[i + CW // 2]
            res.append((lat_w, rlon[4 * (j + CW // 2)], (kx - CSX + fx) * 300 * np.cos(np.radians(lat_w)),
                        -(ky - CSY + fy) * 300.0, z, H[i + CW // 2, j + CW // 2], edge, i, j, cc[ky, kx]))
    return np.array(res)


def coarse_checkerboard(m):
    return ((m[:, 7] // (CW // 2) + m[:, 8] // (CW // 2)) % 2 == 0)


def rel_at(rel, m):
    R3 = rel[:, :rel.shape[1] // 4 * 4].reshape(rel.shape[0], -1, 4).mean(2)
    return R3[m[:, 7].astype(int) + CW // 2, m[:, 8].astype(int) + CW // 2]


def to_db(dn):
    return (dn - 1) / 5 - 20


def bin_to_grid(samples, rlat, rlon, rr, cc, de_m=0.0, dn_m=0.0):
    """Average C2 linear power into the (rr, cc) block of the ortho grid, after shifting the
    C2 samples by (de_m east, dn_m north) metres."""
    la = samples[:, 0] + np.degrees(dn_m / R_FB)
    lo = samples[:, 1] + np.degrees(de_m / (R_FB * np.cos(np.radians(samples[:, 0]))))
    i = np.round((la - rlat[rr.start]) / (rlat[1] - rlat[0])).astype(int)
    j = np.round((lo - rlon[cc.start]) / (rlon[1] - rlon[0])).astype(int)
    H, W = rr.stop - rr.start, cc.stop - cc.start
    ok = (i >= 0) & (i < H) & (j >= 0) & (j < W)
    p = 10 ** (to_db(samples[ok, 2]) / 10)
    n = np.bincount(i[ok] * W + j[ok], minlength=H * W)
    s = np.bincount(i[ok] * W + j[ok], p, minlength=H * W)
    with np.errstate(invalid="ignore", divide="ignore"):
        g = 10 * np.log10(s / n)
    return g.reshape(H, W)                       # dB, NaN where empty


def ortho_db(a):
    with np.errstate(invalid="ignore"):
        return np.where((a > 0) & (a < 252), to_db(a), np.nan)


def downs(a):
    n = a.shape[1] // 4 * 4
    with np.errstate(invalid="ignore"), np.errstate(all="ignore"):
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            return np.nanmean(a[:, :n].reshape(a.shape[0], -1, 4), 2)


def align(c1, c2, max_e=20, max_n=4):
    """Best shift (cols of ~250 m, rows of 300 m) of C2 relative to C1 by high-passed
    cross-correlation. Returns (dx_cols, dy_rows, peak r, z-score)."""
    a, b = downs(c1), downs(c2)
    fill = lambda x: np.where(np.isnan(x), np.nanmean(x), x)
    hp = lambda x: x - ndimage.gaussian_filter(x, 4)
    A = hp(fill(a))
    best, cc = None, np.full((2 * max_n + 1, 2 * max_e + 1), np.nan)
    va = ~np.isnan(a)
    for dy in range(-max_n, max_n + 1):
        for dx in range(-max_e, max_e + 1):
            bs = np.roll(np.roll(b, dy, 0), dx, 1)
            m = va & ~np.isnan(bs)
            m[:max_n] = m[-max_n:] = False
            m[:, :max_e] = m[:, -max_e:] = False
            if m.mean() < 0.3:
                continue
            B = hp(fill(bs))
            x, y = A[m], B[m]
            cc[dy + max_n, dx + max_e] = (x * y).sum() / np.sqrt((x * x).sum() * (y * y).sum())
    if np.isnan(cc).all():
        return 0, 0, np.nan, np.nan
    ky, kx = np.unravel_index(np.nanargmax(cc), cc.shape)
    z = (cc[ky, kx] - np.nanmedian(cc)) / np.nanstd(cc)
    return kx - max_e, ky - max_n, cc[ky, kx], z


def contrasts3(imgs, rlat, rlon, lat0, lon0, rad_km, rng, n_rand=80):
    """Disk-vs-ring contrast (dB) of each image at the candidate, plus the same measure at random
    same-size disks centred in the ring (identical positions for all images). The spread of the
    BETWEEN-CYCLE differences at the random disks is the right noise for comparing cycles: shared
    terrain texture cancels, while speckle, residual misalignment and look-direction effects stay in."""
    yy = (rlat[:, None] - lat0) * np.pi / 180 * R_FB / 1000 * np.ones((1, len(rlon)))
    xx = (rlon[None, :] - lon0) * np.pi / 180 * R_FB / 1000 * np.cos(np.radians(lat0)) * np.ones((len(rlat), 1))
    d = np.hypot(yy, xx)
    P = [10 ** (im / 10) for im in imgs]
    ok = np.all([np.isfinite(p) for p in P], axis=0)
    ring = ok & (d > rad_km + RING_KM[0]) & (d <= rad_km + RING_KM[1])
    disk = ok & (d <= rad_km)
    if disk.sum() < 0.6 * (d <= rad_km).sum() or ring.sum() < 50:
        return None, None
    at = lambda mask: [10 * np.log10(p[mask].mean() / p[ring].mean()) for p in P]
    ri, rj = np.nonzero(ring)
    rand = []
    for k in rng.choice(ri.size, min(n_rand, ri.size), replace=False):
        dd = np.hypot(yy - yy[ri[k], rj[k]], xx - xx[ri[k], rj[k]])
        m = ok & (dd <= rad_km)
        if m.sum() > 0.6 * (dd <= rad_km).sum():
            rand.append(at(m))
    return np.array(at(disk)), np.array(rand)


def contrast(img, rlat, rlon, lat0, lon0, rad_km, rng):
    """Disk-vs-ring contrast (dB, linear-power means) and its noise from random disks in the ring."""
    yy = (rlat[:, None] - lat0) * np.pi / 180 * R_FB / 1000 * np.ones((1, len(rlon)))
    xx = (rlon[None, :] - lon0) * np.pi / 180 * R_FB / 1000 * np.cos(np.radians(lat0)) * np.ones((len(rlat), 1))
    d = np.hypot(yy, xx)
    p = 10 ** (img / 10)
    ok = np.isfinite(p)
    disk = ok & (d <= rad_km)
    ring = ok & (d > rad_km + RING_KM[0]) & (d <= rad_km + RING_KM[1])
    if disk.sum() < 0.6 * (d <= rad_km).sum() or ring.sum() < 50:
        return np.nan, np.nan
    c = 10 * np.log10(p[disk].mean() / p[ring].mean())
    # noise: same-size disks centred at random ring positions, contrast vs the same ring
    ri, rj = np.nonzero(ring)
    vals = []
    for k in rng.choice(ri.size, min(60, ri.size), replace=False):
        dd = np.hypot(yy - yy[ri[k], rj[k]], xx - xx[ri[k], rj[k]])
        m = ok & (dd <= rad_km)
        if m.sum() > 0.6 * (dd <= rad_km).sum():
            vals.append(10 * np.log10(p[m].mean() / p[ring].mean()))
    return c, (np.std(vals) if len(vals) > 5 else np.nan)


def fit_c2_alignment(o1, o3, c2raw, rlat, rlon, h, k2, inc2_tab, to_dn, dn_to_db, s4d):
    """Fit and verify the C2 -> C1 alignment (bulk offset, then parallax on local relief + constant)."""
    de0, dn0, r0 = global_offset(o1, c2raw, rlat)
    print(f"  Whole-box offset: C2 shows features {de0 / 1000:+.1f} km E, {dn0 / 1000:+.1f} km N of C1 (ncc {r0:.2f})")
    pre = s4d.orthorectify(to_dn(c2raw), rlat, rlon, np.zeros_like(h), inc2_tab, de0, dn0)
    m_raw = coarse_match(o1, dn_to_db(pre), rlat, rlon, h)
    conf = lambda m: (m[:, 9] > 0.4) & (m[:, 6] == 0)   # broad peaks: z-scores are low, use peak r
    good = conf(m_raw)
    train = coarse_checkerboard(m_raw)
    t = good & train
    print(f"  {good.sum()} confident window matches after the bulk shift ({t.sum()} for training); "
          f"remaining shift median {np.median(m_raw[good, 2]):+.0f} m E, {np.median(m_raw[good, 3]):+.0f} m N")
    best = None
    for km in s4d.RELIEF_CANDIDATES:
        rel = s4d.local_relief(h, rlat, km)
        x = rel_at(rel, m_raw[t])
        free = np.polyfit(x, m_raw[t, 2], 1)[0]
        off = np.median(m_raw[t, 2] - k2 * x)
        spread = np.std(m_raw[t, 2] - (k2 * x + off))
        print(f"    {km:4d} km reference: free-fit slope {free:+.2f} m/m (theory {k2:+.2f}), residual {spread:4.0f} m")
        if best is None or spread < best[0]:
            best = (spread, km, rel, off)
    _, rkm, relief, off_e1 = best
    off_e, off_n = de0 + off_e1, dn0 + np.median(m_raw[t, 3])
    print(f"  -> {rkm} km; total C2 offset {off_e:+.0f} m E / {off_n:+.0f} m N beyond parallax")
    # radar to the east: displacement is toward the east -> pass negative height to the left-look routine
    c2 = s4d.orthorectify(to_dn(c2raw), rlat, rlon, -relief, inc2_tab, off_e, off_n)
    m_const = coarse_match(o1, dn_to_db(c2), rlat, rlon, h)
    test_c = ~coarse_checkerboard(m_const) & conf(m_const)
    # What's left varies from place to place (each C2 orbit has its own small position error, as C3's
    # strips did in Step 4d). Same remedy as 4d: the local median of nearby TRAINING windows, with 4d's
    # settings (7 nearest, east-west distance weighted 4x), interpolated over the box.
    tab = m_const[coarse_checkerboard(m_const) & conf(m_const)][:, :4]
    ge, gn = s4d.offset_grids(tab, rlat, rlon)
    c2 = s4d.orthorectify(to_dn(c2raw), rlat, rlon, -relief, inc2_tab, off_e + ge, off_n + gn)
    c2db = dn_to_db(c2)
    m_ort = coarse_match(o1, c2db, rlat, rlon, h)
    test = ~coarse_checkerboard(m_ort) & conf(m_ort)
    for nm, m, t_ in (("constant offset", m_const, test_c), ("place-by-place", m_ort, test)):
        q = np.percentile(m[t_, 2], [25, 50, 75])
        r_ = np.hypot(m[t_, 2], m[t_, 3])
        print(f"  Held-out check, {nm:15s}: median {q[1]:+5.0f} m E (middle half {q[0]:+.0f} to {q[2]:+.0f}), "
              f"N {np.median(m[t_, 3]):+.0f} m; {np.mean(r_ <= 300):.0%} within 300 m, {np.mean(r_ <= 600):.0%} "
              f"within 600 m (n = {t_.sum()})")
    print(f"  (place-by-place C2 offsets, 10th-90th percentile: east {np.percentile(tab[:, 2], 10):+.0f} to "
          f"{np.percentile(tab[:, 2], 90):+.0f} m, north {np.percentile(tab[:, 3], 10):+.0f} to "
          f"{np.percentile(tab[:, 3], 90):+.0f} m)")
    # same-side control for the matcher's own precision
    m_ctl = coarse_match(o1, o3, rlat, rlon, h)
    ctl = conf(m_ctl)
    print(f"  (Matcher precision on aligned C1 vs C3: {np.mean(np.hypot(m_ctl[ctl, 2], m_ctl[ctl, 3]) <= 600):.0%} "
          f"within 600 m)")
    return c2db, m_raw, m_const, m_ort, m_ctl, rkm, good, test, ctl



def main():
    os.makedirs(C2_DIR, exist_ok=True)
    rng = np.random.default_rng(20261011)
    cands = list(csv.DictReader(open(s4a.T.out("screener4f_candidates.csv"))))
    for c in cands:
        for k in ("lat", "lon_east", "area_km2", "peak_db"):
            c[k] = float(c[k])

    print("Finding Cycle 2 orbits ...")
    dirs = orbit_dirs()
    orbits = {}
    def prep(o):
        lon0, phase, look = label_lon0(dirs[o])
        if "Cycle 2" not in phase:
            return None
        return o, (dirs[o], lon0, linemeta(o, dirs[o])), look
    with ThreadPoolExecutor(8) as ex:
        for r in ex.map(prep, sorted(dirs)):
            if r:
                orbits[r[0]] = r[1]
    print(f"  {len(orbits)} Cycle 2 orbits ({min(orbits)}–{max(orbits)}), all right-looking")

    d = np.load(os.path.join(s4a.CACHE, "ortho_c1_c3.npz"))
    o1, o3 = ortho_db(d["c1"].astype(np.float32)), ortho_db(d["c3"].astype(np.float32))
    rlat, rlon = d["lat"], d["lon"]

    import screener4d_alignment_check as s4d
    to_dn = lambda db: np.where(np.isfinite(db), 5 * (db + 20) + 1, np.nan)
    dn_to_db = lambda dn: np.where(np.isfinite(dn), (dn - 1) / 5 - 20, np.nan)
    inc2_tab = s4a.T.inc_c2   # GEOM.TAB, from the target file

    # ---- A. Cycle 2 image over the whole box, on the Step 4d grid (raw C2 geometry)
    c2raw, c2_orbit = build_c2_grid(orbits, rlat, rlon)
    print(f"  C2 grid built: {np.isfinite(c2raw).mean():.0%} of the box has Cycle 2 data")

    # ---- B. fit and verify the C2 -> C1 alignment
    # Fine-scale matching fails for opposite-side looks (slope shading is roughly inverted), so we
    # match broad brightness patterns (band-pass ~0.5–4 km) in 38 km windows. First a whole-box
    # cross-correlation finds the overall offset (it turned out to be ~2 km north-south, beyond a
    # normal window search), then windows measure what's left, which we fit with parallax on local
    # relief toward the EAST at the theoretical cot(C2 incidence) plus a constant.
    h, _ = s4d.dem_height_on(rlat, rlon)
    inc2 = float(np.interp(s4a.LAT0, inc2_tab[:, 0], inc2_tab[:, 1]))   # 25.2° at Kunapipi
    k2 = 1 / np.tan(np.radians(inc2))
    align_cache = os.path.join(C2_DIR, "c2_alignment_v3.npz")   # v3 = levelled strips + place-by-place offsets
    if os.path.exists(align_cache):
        z_ = np.load(align_cache)
        c2db, m_raw, m_ort, m_ctl, rkm = z_["c2db"].astype(np.float32), z_["m_raw"], z_["m_ort"], z_["m_ctl"], int(z_["rkm"])
        m_const = z_["m_const"]
        conf = lambda m: (m[:, 9] > 0.4) & (m[:, 6] == 0)
        good, ctl = conf(m_raw), conf(m_ctl)
        test = ~coarse_checkerboard(m_ort) & conf(m_ort)
        q = np.percentile(m_ort[test, 2], [25, 50, 75])
        print(f"  (cached alignment) held-out: median {q[1]:+.0f} m E, middle half {q[0]:+.0f} to {q[2]:+.0f}; "
              f"{np.mean(np.hypot(m_ort[test, 2], m_ort[test, 3]) <= 600):.0%} within 600 m "
              f"(C1 vs C3 control {np.mean(np.hypot(m_ctl[ctl, 2], m_ctl[ctl, 3]) <= 600):.0%})")
    else:
        c2db, m_raw, m_const, m_ort, m_ctl, rkm, good, test, ctl = fit_c2_alignment(
            o1, o3, c2raw, rlat, rlon, h, k2, inc2_tab, to_dn, dn_to_db, s4d)
        np.savez_compressed(align_cache, c2db=c2db.astype(np.float16), m_raw=m_raw, m_const=m_const, m_ort=m_ort,
                            m_ctl=m_ctl, rkm=rkm)

    # ---- C. three-date contrasts per candidate
    rows = []
    chips = []
    print("\nPer candidate: contrast (disk vs surrounding ring) in each cycle")
    for c in cands:
        lat0, lon0 = c["lat"], c["lon_east"]
        dlat = np.degrees(CHIP_KM * 1000 / s4a.R)
        dlon = dlat / np.cos(np.radians(lat0))
        rr = slice(np.searchsorted(-rlat, -(lat0 + dlat)), np.searchsorted(-rlat, -(lat0 - dlat)))
        cc = slice(np.searchsorted(rlon, lon0 - dlon), np.searchsorted(rlon, lon0 + dlon))
        c1c, g, c3c = o1[rr, cc], c2db[rr, cc], o3[rr, cc]
        sub_lat, sub_lon = rlat[rr], rlon[cc]
        rad = np.sqrt(c["area_km2"] / np.pi)
        main_c, rand = contrasts3((c1c, g, c3c), sub_lat, sub_lon, lat0, lon0, rad, rng)
        if main_c is None or len(rand) < 20:
            rows.append(dict(rank=c["rank"], verdict=c["verdict"], sign=c["sign"], lat=lat0, lon=lon0,
                             area=c["area_km2"], c2_cover=np.isfinite(g).mean(), c2_reading="no data"))
            continue
        k1, k2c, k3 = main_c
        d21, d31, d23 = k2c - k1, k3 - k1, k2c - k3
        s21 = np.std(rand[:, 1] - rand[:, 0])
        s31 = np.std(rand[:, 2] - rand[:, 0])
        s23 = np.std(rand[:, 1] - rand[:, 2])
        f = d21 / d31 if abs(d31) > 1e-6 else np.nan
        like1, like3 = abs(d21) < 2 * s21, abs(d23) < 2 * s23
        reading = ("like C1" if like1 and not like3 else "like C3" if like3 and not like1 else
                   "matches neither" if not (like1 or like3) else "inconclusive (consistent with both)")
        sig13 = abs(d31) / s31
        rec = dict(rank=c["rank"], verdict=c["verdict"], sign=c["sign"], lat=lat0, lon=lon0, area=c["area_km2"],
                   c2_cover=np.isfinite(g).mean(), c1=k1, c2=k2c, c3=k3, d21=d21, d31=d31, s21=s21, s23=s23,
                   s31=s31, sig13=sig13, f=f, c2_reading=reading)
        print(f"  #{c['rank']:>2} {c['verdict']:12s}: C3−C1 {d31:+5.2f} ({sig13:3.1f}σ) | C2−C1 {d21:+5.2f} ±{s21:.2f} | "
              f"C2−C3 {d23:+5.2f} ±{s23:.2f} dB -> C2 {reading}")
        rows.append(rec)
        chips.append((c, c1c, g, c3c, sub_lat, sub_lon, rad))

    # ---- summary
    def show(group, title):
        from collections import Counter
        g = [x for x in rows if x["verdict"] in group and "d21" in x]
        print(f"\n  {title}: n = {len(g)} -> " + ", ".join(f"{k}: {v}" for k, v in Counter(x["c2_reading"] for x in g).items()))
    show(("SURVIVES", "can't judge"), "Survivors (and can't-judge)")
    show(("topography",), "Controls: candidates already classified as small topography")

    out_csv = s4a.T.out("screener4g_cycle2.csv")
    keys = ["rank", "verdict", "sign", "lat", "lon", "area", "c2_cover", "c1", "c2", "c3", "d21", "d31",
            "s21", "s31", "s23", "sig13", "f", "c2_reading"]
    with open(out_csv, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)

    # ---- figures
    fig, ax = plt.subplots(1, 2, figsize=(16, 7))
    a = ax[0]
    for x in rows:
        if "d21" not in x:
            continue
        surv = x["verdict"] != "topography"
        a.errorbar(x["d31"], x["d21"], xerr=x["s31"], yerr=x["s21"], fmt="o" if surv else "x", ms=9 if surv else 7,
                   color="#d95f02" if surv else "#777", capsize=2, lw=0.8)
        a.annotate(str(x["rank"]), (x["d31"], x["d21"]), xytext=(5, 4),
                   textcoords="offset points", fontsize=9, fontweight="bold" if surv else "normal")
    lim = np.array([-5, 5])
    a.plot(lim, lim, "b--", lw=1, label="C2 = C3 (changed before Aug 1991)")
    a.plot(lim, 0 * lim, "g--", lw=1, label="C2 = C1 (changed after Aug 1991)")
    a.axvline(0, color="k", lw=0.4)
    a.set_xlim(*lim)
    a.set_ylim(*lim)
    a.set_xlabel("C3 − C1 contrast change (dB)")
    a.set_ylabel("C2 − C1 contrast change (dB)")
    a.set_title("Three-date test: orange = survivors, grey x = known small topography")
    a.legend(fontsize=8, loc="upper left")

    a = ax[1]
    bins = np.arange(-4000, 4001, 150)
    a.hist(m_raw[good, 2], bins, alpha=0.6, color="#d95f02", label="C2 vs C1 after bulk shift only")
    tc = ~coarse_checkerboard(m_const) & (m_const[:, 9] > 0.4) & (m_const[:, 6] == 0)
    a.hist(m_const[tc, 2], bins, histtype="step", color="#7570b3", lw=1.2, label="C2 vs C1, constant offset (held-out)")
    a.hist(m_ort[test, 2], bins, alpha=0.6, color="#1b9e77", label="C2 vs C1, place-by-place offsets (held-out)")
    a.hist(m_ctl[ctl, 2], bins, histtype="step", color="k", lw=1.2, label="matcher precision: C1 vs C3 (aligned)")
    a.axvline(0, color="k", lw=0.8)
    a.set_xlabel("C2 − C1 east-west shift (m)")
    a.set_ylabel("window matches")
    a.set_title(f"C2 alignment: parallax toward the east ({rkm} km reference) + place-by-place offset")
    a.legend()
    fig.suptitle(f"{s4a.NAME} — Cycle 2 (Aug 1991) as a third date for the C1–C3 candidates", fontsize=13)
    fig.tight_layout()
    png = s4a.T.out("screener4g_cycle2.png")
    fig.savefig(png, dpi=120, bbox_inches="tight")

    keep = [ch for ch in chips if ch[0]["verdict"] != "topography"]
    keep += [ch for ch in chips if ch[0]["verdict"] == "topography"][:2]     # two controls for comparison
    if keep:
        fig, ax = plt.subplots(len(keep), 3, figsize=(12, 3.9 * len(keep)), squeeze=False)
        for r_, (c, a1, a2, a3, sl, so, rad) in enumerate(keep):
            sub = (np.abs(sl - c["lat"]) < np.degrees(9000 / s4a.R))
            subc = (np.abs(so - c["lon_east"]) < np.degrees(9000 / s4a.R) / np.cos(np.radians(c["lat"])))
            ext = [so[subc][0], so[subc][-1], sl[sub][-1], sl[sub][0]]
            i1, i2, i3 = (np.interp(c["lat"], t[:, 0], t[:, 1]) for t in (s4a.T.inc_c1, s4a.T.inc_c2, s4a.T.inc_c3))
            for k, (img, nm) in enumerate(((a1, f"C1 1990 (from W, {i1:.0f}°)"), (a2, f"C2 1991 (from E, {i2:.0f}°)"),
                                          (a3, f"C3 1992 (from W, {i3:.0f}°)"))):
                ch = img[np.ix_(sub, subc)]
                v = ch[np.isfinite(ch)]
                axx = ax[r_, k]
                if v.size:
                    axx.imshow(ch, extent=ext, cmap="gray", vmin=np.percentile(v, 2), vmax=np.percentile(v, 98),
                               aspect=1 / np.cos(np.radians(c["lat"])), interpolation="nearest")
                t = np.linspace(0, 2 * np.pi, 100)
                axx.plot(c["lon_east"] + np.degrees(rad * 1000 * np.cos(t) / (s4a.R * np.cos(np.radians(c["lat"])))),
                         c["lat"] + np.degrees(rad * 1000 * np.sin(t) / s4a.R), color="#d95f02", lw=1)
                axx.set_title(f"#{int(c['rank'])} [{c['verdict']}] {nm}", fontsize=9)
                axx.tick_params(labelsize=7)
        fig.suptitle(f"{s4a.NAME} — candidates in all three cycles (circle = candidate patch)", fontsize=11)
        fig.tight_layout()
        fig.savefig(s4a.T.out("screener4g_cycle2_chips.png"), dpi=105, bbox_inches="tight")
    print(f"\nSaved {png}\n      {s4a.T.out('screener4g_cycle2_chips.png')}\n      {out_csv}")


if __name__ == "__main__":
    main()
