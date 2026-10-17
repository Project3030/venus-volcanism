"""
Screener Step 4e — Correct for surface type, then measure the true change-detection noise floor.

WHY: Step 4c (re-run on aligned images) showed that the C3 − C1 difference depends on the
kind of ground: bright, rough terrain (fractures, rough lava) looks ~0.6 dB DARKER in Cycle 3,
smooth dark plains a little brighter. That's not change — it's because rough and smooth
surfaces respond differently to the radar's angle (30.7° vs 16.4°), while both images were
normalised with one "average Venus" curve. Each terrain type therefore has its own typical
C3 − C1 offset. Learn those offsets, subtract them (plus the slope effect), and whatever is
left over is the honest noise floor — and anything that sticks out beyond it is a candidate.

HOW:
  1. Per 600 m DEM pixel, mean C1 and C3 brightness from the Step 4d aligned images
     (clean C3 only). D = C3 − C1, with each orbit strip's level removed (19 km median).
  2. Describe each pixel's SURROUNDINGS, not the pixel itself: the average of both cycles
     ((C1+C3)/2, relative to a 19 km background) over its 8 neighbours, and the spread of
     those 8 values (roughness at ~1–2 km scale). Using neighbours means the pixel's own
     speckle can't leak into its class — the regression-to-the-mean trap from 4c.
  3. Classes = 5 brightness levels x 3 roughness levels (quantiles over the zone).
  4. Fit  D = offset[class] + b x predicted_slope_bias  on TRAINING squares (30 km
     checkerboard) and judge everything on the TEST squares.
  5. Noise floor = spread of the residual on test squares, at 0.6–9 km averaging.
  6. Candidates: 3 km-averaged residual beyond ±3 robust sigmas; compare how many we
     find with how many pure chance would give, and whether bright and dark outliers
     are balanced (chance) or lopsided (worth a look).

Outputs:
  output/screener4e_surface_types.png
  output/screener4e_candidates.csv
  data/kunapipi/surface_types.npz

Run: python3 screener4e_surface_types.py   (needs Steps 4a–4d caches; ~40 s)
"""
import csv
import os

import numpy as np
from scipy import ndimage, stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import screener4a_kunapipi_fullres as s4a
import screener4c_slope_bias_model as s4c

HERE = s4a.HERE
N_BRIGHT, N_ROUGH = 5, 3
BLOCK = 50            # checkerboard square: 50 DEM pixels = 30 km
SCALES = (1, 3, 5, 9, 15)
K_CAND = 5            # candidates judged at 5 px = 3 km
Z_CAND = 3.0
TRUST_BIAS, TRUST_SLOPE = 0.5, 2.0   # "trustworthy ground": |predicted slope bias| < 0.5 dB, slope < 2°


def ring_stats(a, valid):
    """Mean and std of the 8 neighbours (centre excluded), using valid pixels only."""
    w = np.ones((3, 3))
    w[1, 1] = 0
    v = valid.astype(float)
    a0 = np.where(valid, a, 0.0)
    n = ndimage.convolve(v, w, mode="constant")
    s1 = ndimage.convolve(a0, w, mode="constant")
    s2 = ndimage.convolve(a0 ** 2, w, mode="constant")
    with np.errstate(invalid="ignore", divide="ignore"):
        mean = s1 / n
        std = np.sqrt(np.maximum(s2 / n - mean ** 2, 0))
    ok = n >= 6
    return np.where(ok, mean, np.nan), np.where(ok, std, np.nan)


def robust_sigma(x):
    return 1.4826 * np.median(np.abs(x - np.median(x)))


def spread_at(res, mask, k):
    """Robust spread of k x k block means (one sample per block, so they're independent)."""
    m = s4c.smooth(res, mask, k)
    sub = np.zeros(mask.shape, bool)
    sub[k // 2::k, k // 2::k] = True
    v = m[sub & mask & np.isfinite(m)]
    return robust_sigma(v), v.size


def candidate_chips(cands, half_km=10, png=None, title="outlier patches on trustworthy ground"):
    """Side-by-side aligned C1 / C3 radar chips around each candidate (for eyeballing)."""
    d = np.load(os.path.join(s4a.CACHE, "ortho_c1_c3.npz"))
    o1, o3, rlat, rlon = d["c1"].astype(np.float32), d["c3"].astype(np.float32), d["lat"], d["lon"]
    png = png or os.path.join(HERE, "output", "screener4e_candidate_chips.png")
    if not cands:
        return png
    fig, ax = plt.subplots(len(cands), 2, figsize=(9, 4.2 * len(cands)), squeeze=False)
    for row, c in enumerate(cands):
        dlat = np.degrees(half_km * 1000 / s4a.R)
        dlon = dlat / np.cos(np.radians(c["lat"]))
        rr = (rlat <= c["lat"] + dlat) & (rlat >= c["lat"] - dlat)
        cc = (rlon >= c["lon_east"] - dlon) & (rlon <= c["lon_east"] + dlon)
        ext = [rlon[cc][0], rlon[cc][-1], rlat[rr][-1], rlat[rr][0]]
        for col, (img, nm) in enumerate(((o1, "Cycle 1 (1990–91)"), (o3, "Cycle 3 (1992)"))):
            chip = img[np.ix_(rr, cc)]
            v = chip[np.isfinite(chip) & (chip > 0)]
            a = ax[row, col]
            if v.size:
                a.imshow(np.where(chip > 0, chip, np.nan), extent=ext, cmap="gray",
                         vmin=np.percentile(v, 2), vmax=np.percentile(v, 98),
                         aspect=1 / np.cos(np.radians(c["lat"])), interpolation="nearest")
            a.plot(c["lon_east"], c["lat"], "+", color="#d95f02", ms=14, mew=1.5)
            a.set_title(f"#{c['rank']} {nm}" + (f"\n{c['sign']}, {c['peak_db']:+.1f} dB "
                        f"({c['peak_sigma']:.1f}σ), {c['area_km2']:.0f} km²" if col == 0 else
                        f"\n{c['lat']:.2f}°, {c['lon_east']:.2f}°E, slope {c['slope_deg']:.1f}°"),
                        fontsize=9)
            a.tick_params(labelsize=7)
    fig.suptitle(f"{s4a.NAME} — {title} (aligned images, 20 km chips)",
                 fontsize=11)
    fig.tight_layout()
    fig.savefig(png, dpi=110, bbox_inches="tight")
    return png


def find_candidates(zmap, r3, use, trust, lat, lon, slope, cls, names, tf):
    """Connected patches of the 3 km residual beyond ±Z_CAND sigma, at least 9 km²."""
    cands = []
    for sign, label in ((1, "brighter in C3"), (-1, "darker in C3")):
        lab, nl = ndimage.label(use & (sign * zmap > Z_CAND))
        for i in range(1, nl + 1):
            m = lab == i
            area = m.sum() * (tf.a / 1000) ** 2
            if area < 9:                                     # at least one 3 km block
                continue
            j = np.nanargmax(np.where(m, sign * zmap, -np.inf))
            cands.append(dict(sign=label, area_km2=round(area, 1),
                              peak_sigma=round(float(sign * zmap.flat[j]), 1),
                              peak_db=round(float(r3.flat[j]), 2),
                              lat=round(float(lat.flat[j]), 3), lon_east=round(float(lon.flat[j]), 3),
                              dist_km=round(float(s4a.gc_km(lat.flat[j], lon.flat[j]))),
                              slope_deg=round(float(np.nanmedian(slope[m])), 2),
                              trustworthy=bool(trust[m].mean() >= 0.8),
                              cls=names[int(np.median(cls[m]))], row=int(j // lat.shape[1]),
                              col=int(j % lat.shape[1]), label_id=i, sgn=sign))
    return cands


def main():
    z, tf, cm = s4a.load_dem()
    slope, ew, zs, lat, lon = s4a.slope_maps(z, tf, cm)
    zone = s4a.gc_km(lat, lon) <= s4a.ZONE_KM
    pred = np.load(os.path.join(s4a.CACHE, "slope_bias.npz"))["pred"]
    noisy = np.load(os.path.join(s4a.CACHE, "c3_noise_mask.npz"))

    p1, p3 = s4c.bin_aligned(tf, cm, z.shape, noisy)
    with np.errstate(divide="ignore", invalid="ignore"):
        b1, b3 = 10 * np.log10(p1), 10 * np.log10(p3)
    D = s4c.local_offset_removed(b3 - b1)                    # strip levels removed
    A = s4c.local_offset_removed((b1 + b3) / 2)              # brightness vs 19 km background
    base = zone & np.isfinite(D) & np.isfinite(A) & np.isfinite(pred) & np.isfinite(slope)
    nb_mean, nb_std = ring_stats(A, base)
    use = base & np.isfinite(nb_mean) & np.isfinite(nb_std)
    print(f"{s4a.NAME}: {use.sum():,} usable 600 m pixels in the {s4a.ZONE_KM} km zone "
          f"(aligned, clean C3, stereo topo)")

    # ---- classes from the neighbours
    qb = np.quantile(nb_mean[use], np.linspace(0, 1, N_BRIGHT + 1)[1:-1])
    qr = np.quantile(nb_std[use], np.linspace(0, 1, N_ROUGH + 1)[1:-1])
    cb = np.digitize(nb_mean, qb)
    cr = np.digitize(nb_std, qr)
    cls = np.where(use, cb * N_ROUGH + cr, -1)
    ncls = N_BRIGHT * N_ROUGH

    # ---- honest fit: train on half the 30 km squares, test on the other half
    rows, cols = np.indices(z.shape)
    train = ((rows // BLOCK + cols // BLOCK) % 2 == 0)
    tr, te = use & train, use & ~train

    def design(mask):
        X = np.zeros((mask.sum(), ncls + 1))
        X[np.arange(mask.sum()), cls[mask]] = 1
        X[:, -1] = pred[mask]
        return X

    coef, *_ = np.linalg.lstsq(design(tr), D[tr], rcond=None)
    offsets, b = coef[:-1], coef[-1]
    model = np.full(z.shape, np.nan)
    model[use] = design(use) @ coef
    res = D - model
    # Slope-only and type-only fits for comparison (same training data)
    b_only = np.polyfit(pred[tr], D[tr], 1)
    res_slope_only = D - np.polyval(b_only, pred)

    print(f"\nFitted on {tr.sum():,} training pixels: slope-bias response b = {b:.2f} "
          f"(1.0 = Muhleman prediction)")
    print("  class (brightness level x roughness)   pixels   mean (C1+C3)/2   roughness   C3−C1 offset")
    names = []
    for ib in range(N_BRIGHT):
        for ir in range(N_ROUGH):
            c = ib * N_ROUGH + ir
            k = use & (cls == c)
            nm = f"B{ib + 1}/R{ir + 1}"
            names.append(nm)
            print(f"    {nm:6s} {['darkest', 'dark', 'middle', 'bright', 'brightest'][ib]:9s} "
                  f"{['smooth', 'medium', 'rough'][ir]:6s}   {k.sum():7,}   {np.median(nb_mean[k]):+6.2f} dB"
                  f"        {np.median(nb_std[k]):4.2f} dB    {offsets[c]:+6.2f} dB")

    # ---- noise floor on the TEST squares
    print("\n  Noise floor on held-out TEST squares (robust spread of block means):")
    print("    block    blocks   raw C3−C1   slope-corrected   slope + surface-type corrected")
    floor = {}
    for k in SCALES:
        s_raw, n = spread_at(D, te, k)
        s_slp, _ = spread_at(res_slope_only, te, k)
        s_all, _ = spread_at(res, te, k)
        floor[k] = (s_raw, s_slp, s_all, n)
        print(f"    {k * 0.6:4.1f} km  {n:7,}    {s_raw:5.2f} dB        {s_slp:5.2f} dB              "
              f"{s_all:5.2f} dB   ({(1 - s_all / s_raw):.0%} lower)")

    # ---- candidates at 3 km
    sig = floor[K_CAND][2]
    r3 = s4c.smooth(res, use, K_CAND)
    zmap = r3 / sig
    sub = np.zeros(z.shape, bool)
    sub[K_CAND // 2::K_CAND, K_CAND // 2::K_CAND] = True
    zs_ind = zmap[sub & use & np.isfinite(zmap)]
    n_ind = zs_ind.size
    exp_one = n_ind * stats.norm.sf(Z_CAND)
    n_pos, n_neg = (zs_ind > Z_CAND).sum(), (zs_ind < -Z_CAND).sum()
    print(f"\n  3 km blocks beyond ±{Z_CAND:.0f}σ (σ = {sig:.2f} dB), {n_ind:,} independent blocks:")
    print(f"    brighter in C3: {n_pos:4d}   darker in C3: {n_neg:4d}   "
          f"pure chance (Gaussian) would give ~{exp_one:.0f} each")
    print(f"    (Real data have heavier tails than a Gaussian, so the chance count is a lower bound;"
          f" the bright/dark balance is the more useful test.)")

    trust = use & (np.abs(pred) < TRUST_BIAS) & (slope < TRUST_SLOPE)
    cands = find_candidates(zmap, r3, use, trust, lat, lon, slope, cls, names, tf)
    cands.sort(key=lambda c: (not c["trustworthy"], -c["peak_sigma"]))
    n_tr = sum(c["trustworthy"] for c in cands)
    tr_pos = sum(c["trustworthy"] and c["sign"].startswith("bright") for c in cands)
    print(f"\n  On trustworthy ground (|slope bias| < {TRUST_BIAS} dB, slope < {TRUST_SLOPE}°): {n_tr} of "
          f"{len(cands)} patches ({tr_pos} brighter, {n_tr - tr_pos} darker in C3)")
    print(f"  {len(cands)} connected outlier patches ≥ 9 km² (trustworthy ground first):")
    print("    #  sign            area km²  peak σ  peak dB    lat     lon°E  dist km  slope  trust  class")
    for i, c in enumerate(cands[:14], 1):
        c["rank"] = i
        print(f"   {i:2d}  {c['sign']:15s} {c['area_km2']:7.1f}   {c['peak_sigma']:5.1f}  {c['peak_db']:+6.2f}  "
              f"{c['lat']:7.2f}  {c['lon_east']:7.2f}  {c['dist_km']:6d}   {c['slope_deg']:4.2f}°  "
              f"{'yes' if c['trustworthy'] else 'no ':5s}  {c['cls']}")
    for i, c in enumerate(cands, 1):
        c["rank"] = i
    out_csv = os.path.join(HERE, "output", "screener4e_candidates.csv")
    with open(out_csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(cands[0]) if cands else ["sign"])
        w.writeheader()
        w.writerows(cands)

    np.savez_compressed(os.path.join(s4a.CACHE, "surface_types.npz"), D=D.astype(np.float32),
                        residual=res.astype(np.float32), cls=cls.astype(np.int8),
                        offsets=offsets, b=b, sigma_3km=sig, use=use)

    # ------------------------------------------------------------ figure
    c3img, rlat, rlon = s4a.load_radar("StereoLook")
    extent = [rlon[0], rlon[-1], rlat[-1], rlat[0]]
    aspect = 1 / np.cos(np.radians(s4a.LAT0))
    zx, zy = s4a.circle(s4a.ZONE_KM)
    disp = lambda a: s4a.dem_to_display(a.astype(np.float32), tf, cm, rlat, rlon)
    zoom = [s4a.LON0 - 1.9, s4a.LON0 + 1.9, s4a.LAT0 - 1.5, s4a.LAT0 + 1.5]

    fig, ax = plt.subplots(2, 3, figsize=(19, 13))
    ax = ax.ravel()

    # class map: brightness level as colour, roughness as lightness
    base_cols = plt.cm.viridis(np.linspace(0.05, 0.95, N_BRIGHT))
    pal = []
    for ib in range(N_BRIGHT):
        for ir in range(N_ROUGH):
            f = [0.55, 0.8, 1.0][ir]
            pal.append(tuple(base_cols[ib][:3] * f))
    cmap = matplotlib.colors.ListedColormap(pal)
    ax[0].imshow(disp(np.where(cls >= 0, cls, np.nan)), extent=extent, aspect=aspect, cmap=cmap,
                 vmin=-0.5, vmax=ncls - 0.5, interpolation="nearest")
    ax[0].set_title("Terrain types from the surroundings\ncolour = brightness (dark→bright), "
                    "shade = roughness (dim = smooth)")

    a = ax[1]
    xs = np.arange(ncls)
    a.bar(xs, offsets, color=pal, edgecolor="k", lw=0.4)
    a.axhline(0, color="k", lw=0.6)
    a.set_xticks(xs)
    a.set_xticklabels(names, rotation=90, fontsize=8)
    a.set_ylabel("typical C3 − C1 offset (dB)")
    a.set_title(f"Each terrain type's own C3 − C1 offset (no change involved)\n"
                f"plus slope response b = {b:.2f} × predicted")

    kw = dict(extent=extent, aspect=aspect, interpolation="nearest", cmap="RdBu_r", vmin=-1.2, vmax=1.2)
    im = ax[2].imshow(disp(s4c.smooth(D, use, K_CAND)), **kw)
    ax[2].set_title("BEFORE: C3 − C1, 3 km average (dB)")
    fig.colorbar(im, ax=ax[2], shrink=0.7)
    im = ax[3].imshow(disp(r3), **kw)
    for c in cands:
        if c["trustworthy"]:
            ax[3].plot(c["lon_east"], c["lat"], "o", mfc="none", mec="k", ms=13, mew=1.6)
            ax[3].annotate(str(c["rank"]), (c["lon_east"], c["lat"]), xytext=(7, 7),
                           textcoords="offset points", fontsize=9, fontweight="bold")
        else:
            ax[3].plot(c["lon_east"], c["lat"], "x", color="#666", ms=8, mew=1.2)
    ax[3].set_title(f"AFTER slope + terrain-type correction, 3 km (dB)\n"
                    f"circles = outliers > {Z_CAND:.0f}σ on trustworthy ground; x = on steep/untrustworthy ground")
    fig.colorbar(im, ax=ax[3], shrink=0.7)
    for a in (ax[0], ax[2], ax[3]):
        a.plot(zx, zy, "k--", lw=1)
        a.set_xlim(zoom[0], zoom[1])
        a.set_ylim(zoom[2], zoom[3])
        a.set_xlabel("Longitude (°E)")
        a.set_ylabel("Latitude (°)")

    a = ax[4]
    km = [k * 0.6 for k in SCALES]
    a.plot(km, [floor[k][0] for k in SCALES], "o-", color="#999", label="raw C3 − C1")
    a.plot(km, [floor[k][1] for k in SCALES], "s-", color="#7570b3", label="slope corrected")
    a.plot(km, [floor[k][2] for k in SCALES], "^-", color="#1b9e77", lw=2,
           label="slope + terrain-type corrected")
    a.set_xscale("log")
    a.set_xticks(km)
    a.set_xticklabels([f"{x:g}" for x in km])
    a.set_xlabel("averaging block size (km)")
    a.set_ylabel("noise floor: robust spread (dB)")
    a.set_title("Change-detection noise floor (held-out test squares)")
    a.grid(alpha=0.3)
    a.legend()

    a = ax[5]
    bins = np.linspace(-6, 6, 97)
    a.hist(zs_ind, bins, color="#555", label="3 km blocks")
    xx = np.linspace(-6, 6, 400)
    a.plot(xx, n_ind * (bins[1] - bins[0]) * stats.norm.pdf(xx), "r--", lw=1, label="pure chance (Gaussian)")
    a.axvline(Z_CAND, color="#d95f02", ls=":")
    a.axvline(-Z_CAND, color="#d95f02", ls=":")
    a.set_yscale("log")
    a.set_ylim(0.5, None)
    a.set_xlabel("corrected C3 − C1 at 3 km (in units of σ)")
    a.set_ylabel("blocks (log)")
    a.set_title(f"Outliers: {n_pos} brighter vs {n_neg} darker in C3 beyond ±{Z_CAND:.0f}σ\n"
                f"(chance ≈ {exp_one:.0f} each if Gaussian)")
    a.legend(fontsize=8)

    fig.suptitle(f"{s4a.NAME} — terrain-type correction and true change-detection noise floor",
                 fontsize=14)
    fig.tight_layout()
    png = os.path.join(HERE, "output", "screener4e_surface_types.png")
    fig.savefig(png, dpi=130, bbox_inches="tight")
    chips = candidate_chips([c for c in cands if c["trustworthy"]][:6])
    print(f"\nSaved {png}\n      {chips}\n      {out_csv}")


if __name__ == "__main__":
    main()
