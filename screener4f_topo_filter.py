"""
Screener Step 4f — Filter out outliers caused by small, unresolved topography.

WHY: Step 4e's strongest outliers on trustworthy ground were all small pits, cones,
scarps and fractures, too small for the ~1.8 km stereo DEM to resolve. Their walls look
very different at 16° (C3) than at 31° (C1), so they masquerade as change. Two clues
separate them from a genuine new deposit:

  1. DIPOLE ALONG THE LOOK DIRECTION. Both cycles look east from the west. A wall facing
     the radar brightens relatively in C3; the opposite wall darkens. So a hill or pit
     leaves a bright lobe and a dark lobe side by side EAST-WEST. A new lava flow changes
     brightness with one sign over its whole area — no opposite lobe next to it.
     Score = strongest opposite-sign lobe within ±7 km east-west, as a fraction of the
     main lobe (compared with the same measured north-south, as a control).
  2. SAME SHAPE IN BOTH CYCLES. Topographic features show the same outlines in C1 and
     C3; a new deposit adds outlines that weren't there. Score = correlation of the
     fine-scale (high-passed) C1 and C3 images around the outlier, as a percentile of
     the same measure at random trustworthy spots.

  3. SITS ON A SHARP EDGE. Many artefacts hug the wall of a fracture, graben or pit rim
     (one wall faces away from the radar and darkens in C3). Score = strongest brightness
     edge in the both-cycle average image within 2.5 km of the outlier, as a percentile of
     random trustworthy spots. A new flow can land anywhere, so it is rarely on the
     strongest edges.

HOW THE THRESHOLDS ARE SET (so we don't tune them on the very candidates we judge):
  plant synthetic "new flows" — irregular patches of 10–40 km², ±2 to +4 dB —
  into the C3 image at random trustworthy spots, rerun the Step 4e residual and candidate
  search, and measure both scores on the detected fakes. Thresholds are set on half the
  fakes (so ~95% of fake flows survive) and the survival rate is checked on the other half.
  The same run gives the detection rate for real-sized flows.

Outputs:
  output/screener4f_topo_filter.png
  output/screener4f_survivors.png        (chips of real candidates that survive the filter)
  output/screener4f_candidates.csv

Run: python3 screener4f_topo_filter.py   (needs Steps 4a–4e caches; ~3–5 min)
"""
import csv
import os
import warnings

import numpy as np
from scipy import ndimage
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import screener4a_kunapipi_fullres as s4a
import screener4c_slope_bias_model as s4c
import screener4e_surface_types as s4e

HERE = s4a.HERE
R = s4a.R
AMPLITUDES = (4.0, 3.0, 2.0, -2.0, -3.0)   # dB planted into C3
PER_BATCH, BATCHES = 12, 4                 # 48 fake flows per amplitude
AREA_KM2 = (10, 40)
PROFILE_PX = 12                    # ±12 DEM px = ±7 km for the dipole profiles
SHAPE_HALF_KM = 4
EDGE_KM = 2.5                      # edge search radius (was 1.5 km: missed graben walls ~2 km off the bright line)
SEED = 20261010


# ------------------------------------------------------------------ pipeline pieces
class Pipeline:
    """Recomputes the Step 4e residual and candidate list for a (possibly modified) C3 image."""

    def __init__(self):
        self.z, self.tf, self.cm = s4a.load_dem()
        self.slope, _, _, self.lat, self.lon = s4a.slope_maps(self.z, self.tf, self.cm)
        self.pred = np.load(os.path.join(s4a.CACHE, "slope_bias.npz"))["pred"]
        self.noisy = np.load(os.path.join(s4a.CACHE, "c3_noise_mask.npz"))
        st = np.load(os.path.join(s4a.CACHE, "surface_types.npz"))
        self.cls, self.use = st["cls"].astype(int), st["use"]
        self.offsets, self.b, self.sig = st["offsets"], float(st["b"]), float(st["sigma_3km"])
        self.trust = self.use & (np.abs(self.pred) < s4e.TRUST_BIAS) & (self.slope < s4e.TRUST_SLOPE)
        self.names = [f"B{i + 1}/R{j + 1}" for i in range(s4e.N_BRIGHT) for j in range(s4e.N_ROUGH)]
        d = np.load(os.path.join(s4a.CACHE, "ortho_c1_c3.npz"))
        self.o1, self.o3 = d["c1"].astype(np.float32), d["c3"].astype(np.float32)
        self.rlat, self.rlon = d["lat"], d["lon"]
        self.model = np.where(self.use, self.offsets[np.clip(self.cls, 0, None)] + self.b * self.pred, np.nan)

    def residual(self, o3=None):
        p1, p3 = s4c.bin_aligned(self.tf, self.cm, self.z.shape, self.noisy,
                                 images=(self.o1, self.o3 if o3 is None else o3))
        with np.errstate(divide="ignore", invalid="ignore"):
            D = s4c.local_offset_removed(10 * np.log10(p3 / p1))
        return np.where(self.use, D - self.model, np.nan)

    def candidates(self, res):
        r3 = s4c.smooth(res, self.use, s4e.K_CAND)
        zmap = r3 / self.sig
        cands = s4e.find_candidates(zmap, r3, self.use, self.trust, self.lat, self.lon, self.slope,
                                    self.cls, self.names, self.tf)
        labels = {s: ndimage.label(self.use & (s * zmap > s4e.Z_CAND))[0] for s in (1, -1)}
        return cands, labels

    def dem_index(self, rows, cols):
        """DEM flat indices of ortho-grid pixels."""
        la, lo = np.radians(self.rlat[rows]), self.rlon[cols]
        col = ((R * np.radians(lo - self.cm) * np.cos(la) - self.tf.c) / self.tf.a).astype(int)
        row = ((R * la - self.tf.f) / self.tf.e).astype(int)
        ok = (row >= 0) & (row < self.z.shape[0]) & (col >= 0) & (col < self.z.shape[1])
        return np.unique(row[ok] * self.z.shape[1] + col[ok])


# ------------------------------------------------------------------ the two scores
def dipole_scores(res, use, row, col, sgn):
    """Opposite-sign lobe strength east-west and north-south, as a fraction of the main lobe."""
    rs = s4c.smooth(res, use, 3)                         # 1.8 km
    main = sgn * rs[row, col]
    if not np.isfinite(main) or main <= 0:
        return np.nan, np.nan
    P = PROFILE_PX
    r0, r1 = max(row - 2, 0), row + 3
    c0, c1 = max(col - 2, 0), col + 3
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        ew = np.nanmean(rs[r0:r1, max(col - P, 0):col + P + 1], axis=0)
        ns = np.nanmean(rs[max(row - P, 0):row + P + 1, c0:c1], axis=1)
    def opp(prof, centre):
        off = np.abs(np.arange(prof.size) - centre)
        v = -sgn * prof[off >= 2]
        v = v[np.isfinite(v)]
        return max(v.max(), 0) / main if v.size else np.nan
    return opp(ew, min(col, P)), opp(ns, min(row, P))


def shape_corr(o1, o3, rlat, rlon, lat0, lon0):
    """Correlation of fine-scale C1 and C3 structure in a ±4 km window."""
    dr = SHAPE_HALF_KM * 1000 / 300
    i = int(round((lat0 - rlat[0]) / (rlat[1] - rlat[0])))
    j = int(round((lon0 - rlon[0]) / (rlon[1] - rlon[0])))
    dc = int(SHAPE_HALF_KM * 1000 / (75 * np.cos(np.radians(lat0))))
    r0, r1, c0, c1 = i - int(dr), i + int(dr) + 1, j - dc, j + dc + 1
    if r0 < 0 or c0 < 0 or r1 > o1.shape[0] or c1 > o1.shape[1]:
        return np.nan
    a, b = o1[r0:r1, c0:c1], o3[r0:r1, c0:c1]
    n = a.shape[1] // 4 * 4                              # 62 m columns -> ~250 m, ~square with rows
    a = a[:, :n].reshape(a.shape[0], -1, 4).mean(2)
    b = b[:, :n].reshape(b.shape[0], -1, 4).mean(2)
    if np.isnan(a).mean() > 0.1 or np.isnan(b).mean() > 0.1:
        return np.nan
    a = np.where(np.isnan(a), np.nanmean(a), a)
    b = np.where(np.isnan(b), np.nanmean(b), b)
    ha = a - ndimage.gaussian_filter(a, 3)
    hb = b - ndimage.gaussian_filter(b, 3)
    return float((ha * hb).sum() / np.sqrt((ha * ha).sum() * (hb * hb).sum()))


def edge_strength(o1, o3, rlat, rlon, lat0, lon0, inner_km=EDGE_KM, outer_km=5):
    """Strongest brightness edge in the (C1+C3)/2 image within inner_km of a point."""
    i = int(round((lat0 - rlat[0]) / (rlat[1] - rlat[0])))
    j = int(round((lon0 - rlon[0]) / (rlon[1] - rlon[0])))
    dr = int(outer_km * 1000 / 300)
    dc = int(outer_km * 1000 / (75 * np.cos(np.radians(lat0)))) // 4 * 4
    r0, r1, c0, c1 = i - dr, i + dr + 1, j - dc, j + dc
    if r0 < 0 or c0 < 0 or r1 > o1.shape[0] or c1 > o1.shape[1]:
        return np.nan
    a = (o1[r0:r1, c0:c1] + o3[r0:r1, c0:c1]) / 2
    a = a.reshape(a.shape[0], -1, 4).mean(2)                  # ~300 m x ~250 m
    if np.isnan(a).mean() > 0.1:
        return np.nan
    a = np.where(np.isnan(a), np.nanmean(a), a)
    g = ndimage.gaussian_gradient_magnitude(a, 1.0)
    ci, cj = g.shape[0] // 2, g.shape[1] // 2
    ri = int(inner_km * 1000 / 300)
    rj = int(inner_km * 1000 / (300 * np.cos(np.radians(lat0))))
    return float(g[ci - ri:ci + ri + 1, cj - rj:cj + rj + 1].max())


# ------------------------------------------------------------------ synthetic flows
def plant_flows(pl, rng, n, amp, avoid):
    """Plant n irregular patches of +amp dB into a copy of C3. Returns image and flow records."""
    o3 = pl.o3.copy()
    flows = []
    trust_idx = np.flatnonzero(pl.trust & (pl.lat > pl.rlat[-1] + 0.2) & (pl.lat < pl.rlat[0] - 0.2))
    tries = 0
    while len(flows) < n and tries < 5000:
        tries += 1
        k = rng.choice(trust_idx)
        la0, lo0 = pl.lat.flat[k], pl.lon.flat[k]
        if any(_gc(la0, lo0, a, b) < dmin for a, b, dmin in avoid):
            continue
        area = rng.uniform(*AREA_KM2)
        i = int(round((la0 - pl.rlat[0]) / (pl.rlat[1] - pl.rlat[0])))
        j = int(round((lo0 - pl.rlon[0]) / (pl.rlon[1] - pl.rlon[0])))
        hr, hc = 25, 120                                  # ±7.5 km box on the ortho grid
        if i - hr < 0 or j - hc < 0 or i + hr >= o3.shape[0] or j + hc >= o3.shape[1]:
            continue
        box = (slice(i - hr, i + hr + 1), slice(j - hc, j + hc + 1))
        if np.isnan(o3[box]).mean() > 0.05 or np.isnan(pl.o1[box]).mean() > 0.05:
            continue
        # irregular blob: smoothed noise x radial falloff, thresholded to the target area
        px_km2 = 0.3 * 0.075 * np.cos(np.radians(la0))
        yy, xx = np.mgrid[-hr:hr + 1, -hc:hc + 1]
        rr = np.hypot(yy * 0.3, xx * 0.075 * np.cos(np.radians(la0)))       # km
        noise = ndimage.gaussian_filter(rng.normal(size=yy.shape), (3, 12))
        field = noise / noise.std() - (rr / np.sqrt(area / np.pi)) ** 2
        thr = np.sort(field.ravel())[::-1][int(area / px_km2)]
        blob = ndimage.binary_opening(field > thr, np.ones((2, 5)))
        lab, nl = ndimage.label(blob)
        if nl == 0:
            continue
        blob = lab == (np.argmax(ndimage.sum(blob, lab, range(1, nl + 1))) + 1)
        o3[box] = np.where(blob & np.isfinite(o3[box]), np.clip(o3[box] + 5 * amp, 1, 251), o3[box])
        rows, cols = np.nonzero(blob)
        flows.append(dict(lat=la0, lon=lo0, area_km2=blob.sum() * px_km2, amp=amp,
                          dem_idx=pl.dem_index(rows + i - hr, cols + j - hc)))
        avoid.append((la0, lo0, 40))
    return o3, flows


def _gc(la, lo, la0, lo0):
    a, b, c, d = map(np.radians, (la, lo, la0, lo0))
    return R / 1000 * np.arccos(np.clip(np.sin(a) * np.sin(c) + np.cos(a) * np.cos(c) * np.cos(b - d), -1, 1))


def score(pl, res, c, o3):
    ew, ns = dipole_scores(res, pl.use, c["row"], c["col"], c["sgn"])
    sc = shape_corr(pl.o1, o3, pl.rlat, pl.rlon, c["lat"], c["lon_east"])
    # edge is measured on the ORIGINAL images: a planted flow's own outline must not count
    ed = edge_strength(pl.o1, pl.o3, pl.rlat, pl.rlon, c["lat"], c["lon_east"])
    return ew, ns, sc, ed


# ------------------------------------------------------------------ main
def main():
    pl = Pipeline()
    rng = np.random.default_rng(SEED)
    res0 = pl.residual()
    cands0, _ = pl.candidates(res0)
    cands0.sort(key=lambda c: (not c["trustworthy"], -c["peak_sigma"]))   # same order as Step 4e
    for i, c in enumerate(cands0, 1):
        c["rank"] = i
    real = [c for c in cands0 if c["trustworthy"]]
    print(f"Real data: {len(cands0)} outlier patches, {len(real)} on trustworthy ground (as in Step 4e)")

    # Background distribution for the shape score: random trustworthy spots
    bg_idx = rng.choice(np.flatnonzero(pl.trust), 400, replace=False)
    bg = np.array([shape_corr(pl.o1, pl.o3, pl.rlat, pl.rlon, pl.lat.flat[k], pl.lon.flat[k]) for k in bg_idx])
    bg = bg[np.isfinite(bg)]
    pct = lambda v: float((bg < v).mean() * 100) if np.isfinite(v) else np.nan
    bge = np.array([edge_strength(pl.o1, pl.o3, pl.rlat, pl.rlon, pl.lat.flat[k], pl.lon.flat[k]) for k in bg_idx])
    bge = bge[np.isfinite(bge)]
    pcte = lambda v: float((bge < v).mean() * 100) if np.isfinite(v) else np.nan
    print(f"Shape-match background (C1 vs C3 fine structure, random trustworthy spots): "
          f"median r = {np.median(bg):.2f}")

    for c in real:
        c["dip_ew"], c["dip_ns"], c["shape_r"], c["edge"] = score(pl, res0, c, pl.o3)
        c["shape_pct"], c["edge_pct"] = pct(c["shape_r"]), pcte(c["edge"])

    # ---- synthetic flows
    print(f"\nPlanting {len(AMPLITUDES) * PER_BATCH * BATCHES} synthetic flows "
          f"({AREA_KM2[0]}–{AREA_KM2[1]} km²) ...")
    fakes = []
    for amp in AMPLITUDES:
        for _ in range(BATCHES):
            avoid = [(c["lat"], c["lon_east"], 15) for c in cands0]
            o3f, flows = plant_flows(pl, rng, PER_BATCH, amp, avoid)
            resf = pl.residual(o3f)
            candsf, labels = pl.candidates(resf)
            for f in flows:
                sgn = 1 if amp > 0 else -1
                hit = None
                for c in candsf:
                    if c["sgn"] != sgn:
                        continue
                    patch = np.flatnonzero(labels[sgn] == c["label_id"])
                    if np.intersect1d(patch, f["dem_idx"]).size:
                        hit = c
                        break
                f["detected"] = hit is not None
                f["trust_ok"] = bool(hit["trustworthy"]) if hit else False
                if hit:
                    f["dip_ew"], f["dip_ns"], f["shape_r"], f["edge"] = score(pl, resf, hit, o3f)
                    f["shape_pct"], f["edge_pct"] = pct(f["shape_r"]), pcte(f["edge"])
                    f["peak_db"] = hit["peak_db"]
                fakes.append(f)
    for amp in AMPLITUDES:
        fa = [f for f in fakes if f["amp"] == amp]
        print(f"  {amp:+.1f} dB: detected {np.mean([f['detected'] for f in fa]):.0%} of {len(fa)} "
              f"(median planted area {np.median([f['area_km2'] for f in fa]):.0f} km²)")

    # ---- thresholds from half the detected fakes, survival checked on the other half
    det = [f for f in fakes if f["detected"] and np.isfinite(f.get("dip_ew", np.nan))
           and np.isfinite(f.get("shape_pct", np.nan)) and np.isfinite(f.get("edge_pct", np.nan))]
    idx = rng.permutation(len(det))
    tune = [det[i] for i in idx[: len(det) // 2]]
    check = [det[i] for i in idx[len(det) // 2:]]
    T_DIP = float(np.percentile([f["dip_ew"] for f in tune], 98))
    T_SHAPE = float(np.percentile([f["shape_pct"] for f in tune], 98))
    T_EDGE = float(np.percentile([f["edge_pct"] for f in tune], 98))
    gt = lambda v, t: np.isfinite(v) and v > t
    is_topo = lambda c: ((gt(c["dip_ew"], T_DIP) and c["dip_ew"] > c["dip_ns"])
                         or gt(c["shape_pct"], T_SHAPE) or gt(c["edge_pct"], T_EDGE))
    surv = np.mean([not is_topo(f) for f in check])
    print(f"\nThresholds (set on {len(tune)} fakes): topographic if east-west dipole > {T_DIP:.2f} "
          f"(and stronger than north-south), or shape-match percentile > {T_SHAPE:.0f}, "
          f"or edge percentile > {T_EDGE:.0f}")
    print(f"  Held-out check: {surv:.0%} of {len(check)} detected fake flows survive the filter")

    # ---- apply to the real candidates
    print(f"\nReal candidates on trustworthy ground:")
    print("    #  sign            area  peak dB   lat     lon°E   E-W dipole  N-S dipole  shape %ile  edge %ile  verdict")
    for c in real:
        if is_topo(c):
            c["verdict"] = "topography"
        elif not (np.isfinite(c["shape_pct"]) and np.isfinite(c["edge_pct"])):
            c["verdict"] = "can't judge"            # window runs into a C3 gap: scores undefined
        else:
            c["verdict"] = "SURVIVES"
        print(f"   {c['rank']:2d}  {c['sign']:15s} {c['area_km2']:5.1f}  {c['peak_db']:+5.2f}  {c['lat']:6.2f}  "
              f"{c['lon_east']:6.2f}     {c['dip_ew']:5.2f}       {c['dip_ns']:5.2f}       "
              f"{c['shape_pct']:5.0f}      {c['edge_pct']:5.0f}    {c['verdict']}")
    survivors = [c for c in real if c["verdict"] == "SURVIVES"]
    n_topo = sum(c["verdict"] == "topography" for c in real)
    print(f"\n  {n_topo} of {len(real)} flagged as small topography; "
          f"{len(real) - n_topo - len(survivors)} can't be judged (data gap); {len(survivors)} survive.")

    out_csv = os.path.join(HERE, "output", "screener4f_candidates.csv")
    keys = ["rank", "sign", "area_km2", "peak_db", "peak_sigma", "lat", "lon_east", "dist_km", "slope_deg",
            "cls", "dip_ew", "dip_ns", "shape_r", "shape_pct", "edge", "edge_pct", "verdict"]
    with open(out_csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys, extrasaction="ignore")
        w.writeheader()
        w.writerows(real)

    # ------------------------------------------------------------ figure
    fig, ax = plt.subplots(2, 2, figsize=(16, 13))
    ax = ax.ravel()
    a = ax[0]
    colors = {4.0: "#00441b", 3.0: "#1b9e77", 2.0: "#66c2a5", -2.0: "#9e9ac8", -3.0: "#54278f"}
    for amp in AMPLITUDES:
        fa = [f for f in det if f["amp"] == amp]
        a.scatter([f["edge_pct"] for f in fa], [f["shape_pct"] for f in fa], s=25, alpha=0.7,
                  color=colors[amp], label=f"fake flow {amp:+.1f} dB")
    for c in real:
        mk = {"SURVIVES": "o", "topography": "X"}.get(c["verdict"], "s")
        a.scatter(c["edge_pct"], c["shape_pct"], s=110, marker=mk, color="#d95f02", edgecolor="k", zorder=5)
        a.annotate(str(c["rank"]), (c["edge_pct"], c["shape_pct"]), xytext=(6, 4),
                   textcoords="offset points", fontsize=9, fontweight="bold")
    a.axvline(T_EDGE, color="k", ls="--", lw=1)
    a.axhline(T_SHAPE, color="k", ls=":", lw=1)
    a.set_xlabel("sits on a sharp edge (percentile of random spots)")
    a.set_ylabel("C1/C3 shape match (percentile of random spots)")
    a.set_title("Real candidates (orange; X = flagged as topography) vs planted fake flows")
    a.legend(fontsize=8, loc="lower right")

    a = ax[1]
    for amp in AMPLITUDES:
        fa = [f for f in fakes if f["amp"] == amp]
        ar = np.array([f["area_km2"] for f in fa])
        dt = np.array([f["detected"] for f in fa])
        bins = np.array([10, 20, 30, 45])
        rate = [dt[(ar >= lo) & (ar < hi)].mean() if ((ar >= lo) & (ar < hi)).any() else np.nan
                for lo, hi in zip(bins[:-1], bins[1:])]
        a.plot((bins[:-1] + bins[1:]) / 2, np.array(rate) * 100, "o-", color=colors[amp],
               label=f"{amp:+.1f} dB")
    a.set_ylim(0, 105)
    a.set_xlabel("planted flow area (km²)")
    a.set_ylabel("detected (%)")
    a.set_title("How often would a real new flow of this size be found?")
    a.legend()

    # profiles: one flagged real candidate vs one detected fake
    a = ax[2]
    rs0 = s4c.smooth(res0, pl.use, 3)
    flagged = [c for c in real if c["verdict"] != "SURVIVES"]
    if flagged:
        c = max(flagged, key=lambda c: c["dip_ew"])
        P = PROFILE_PX
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            prof = np.nanmean(rs0[c["row"] - 2:c["row"] + 3, c["col"] - P:c["col"] + P + 1], axis=0)
        a.plot(np.arange(-P, P + 1) * 0.6, prof, "o-", color="#d95f02",
               label=f"real #{c['rank']} (flagged: {c['dip_ew']:.2f} dipole)")
    a.axhline(0, color="k", lw=0.5)
    a.set_xlabel("distance east of the outlier peak (km)   (radar is to the west)")
    a.set_ylabel("corrected C3 − C1 (dB, 1.8 km smoothing)")
    a.set_title("East-west profile: topography leaves a bright/dark pair")
    a.legend(fontsize=8)

    a = ax[3]
    c3img, rlat, rlon = s4a.load_radar("StereoLook")
    extent = [rlon[0], rlon[-1], rlat[-1], rlat[0]]
    disp = s4a.dem_to_display(s4c.smooth(res0, pl.use, s4e.K_CAND).astype(np.float32), pl.tf, pl.cm, rlat, rlon)
    a.imshow(disp, extent=extent, aspect=1 / np.cos(np.radians(s4a.LAT0)), cmap="RdBu_r", vmin=-1.2,
             vmax=1.2, interpolation="nearest")
    for c in real:
        if c["verdict"] == "SURVIVES":
            a.plot(c["lon_east"], c["lat"], "o", mfc="none", mec="k", ms=14, mew=2)
        elif c["verdict"] == "can't judge":
            a.plot(c["lon_east"], c["lat"], "s", mfc="none", mec="#666", ms=11, mew=1.5)
        else:
            a.plot(c["lon_east"], c["lat"], "x", color="k", ms=9, mew=1.5)
        a.annotate(str(c["rank"]), (c["lon_east"], c["lat"]), xytext=(7, 7), textcoords="offset points",
                   fontsize=9, fontweight="bold")
    zx, zy = s4a.circle(s4a.ZONE_KM)
    a.plot(zx, zy, "k--", lw=1)
    a.set_xlim(s4a.LON0 - 1.9, s4a.LON0 + 1.9)
    a.set_ylim(s4a.LAT0 - 1.5, s4a.LAT0 + 1.5)
    a.set_title("Corrected C3 − C1 (3 km): circles survive, x = small topography, □ = can't judge")
    a.set_xlabel("Longitude (°E)")
    a.set_ylabel("Latitude (°)")

    fig.suptitle(f"{s4a.NAME} — small-topography filter, calibrated with planted fake flows", fontsize=14)
    fig.tight_layout()
    png = os.path.join(HERE, "output", "screener4f_topo_filter.png")
    fig.savefig(png, dpi=120, bbox_inches="tight")

    if survivors:
        s4e.candidate_chips(survivors, png=os.path.join(HERE, "output", "screener4f_survivors.png"),
                            title="candidates that survive the small-topography filter")
    print(f"\nSaved {png}\n      {out_csv}" + ("\n      output/screener4f_survivors.png" if survivors else ""))


if __name__ == "__main__":
    main()
