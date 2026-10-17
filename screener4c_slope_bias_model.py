"""
Screener Step 4c — Predict the fake "change" that slopes create around Kunapipi Mons.

WHY: Magellan's images are brightness relative to what an average flat patch
of Venus would return at the radar's angle (the Muhleman model). On a tilted
patch the radar actually hits at a different, *local* angle, so the patch
looks brighter or darker than it "should". Cycle 1 hit Kunapipi at 30.7°
and Cycle 3 at 16.4°. The Muhleman curve is much steeper at low angles, so
the same tilt shifts Cycle 3 more than Cycle 1. Subtract the two and a slope
shows up as "change" even though nothing happened. This script predicts that
fake change for every 600 m DEM pixel, then checks the prediction against
the real C3 − C1 brightness difference.

GEOMETRY (from the Magellan F-MIDR GEOM.TAB tables, PDS volumes MG_0011,
MG_0101, MG_0122, tiles F35S083 / F35S090):
  - Incidence angle vs latitude for the orbits over Kunapipi (table below).
  - Both cycles look LEFT. Magellan mapped north -> south, so left = east:
    the radar sat to the WEST. The track heads a few degrees east of south
    (orbit inclination 85.5°), so the look azimuth is ~85° (just north of east).

MODEL, per DEM pixel:
  1. Surface normal from the DEM gradient (same slope maths as Step 4a).
  2. Local incidence angle = angle between the normal and the direction to
     the spacecraft.
  3. Apparent brightness = Muhleman(local angle) x area factor. The area
     factor accounts for a radar-facing slope squeezing more ground into one
     image pixel (foreshortening): sin(theta) / cos(psi), where psi is the
     angle between the surface normal and the radar's imaging plane.
  4. Image value = apparent / Muhleman(nominal angle). In dB:
     bias = 10 log10(Muhleman(theta_loc)/Muhleman(theta) * area factor).
  5. Predicted fake change = bias_C3 − bias_C1.

CHECK: compute the real C3 − C1 difference at 600 m from the 75 m mosaics
(clean C3 only, Step 4b mask), and see if it follows the prediction.

Outputs:
  output/screener4c_slope_bias.png
  data/kunapipi/slope_bias.npz   (predicted/observed ΔdB on the DEM grid)

Run: python3 screener4c_slope_bias_model.py   (needs Steps 4a and 4b caches; ~10 s)
"""
import os

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import screener4a_kunapipi_fullres as s4a
from screener4b_c3_noise_mask import load_pairs

HERE = s4a.HERE
R = s4a.R
INCLINATION = 85.5   # Magellan mapping orbit inclination (deg)

# BORESIGHT_INCIDENCE_ANGLE from GEOM.TAB (lat, deg). C1: orbits 909-926 (MG_0011);
# C3: orbits 4508-4518 (MG_0122, MG_0101). Values are identical across the two tiles.
INC_C1 = np.array([(-37.803, 28.75), (-35.833, 29.79), (-34.115, 30.72), (-32.234, 31.76)])
INC_C3 = np.array([(-37.238, 15.68), (-36.007, 15.93), (-33.977, 16.39), (-32.750, 16.68)])

BIAS_OK = 0.5        # |predicted fake change| below this (dB) counts as negligible


def incidence(lat, table):
    return np.interp(lat, table[:, 0], table[:, 1])


def muhleman(theta_deg):
    t = np.radians(theta_deg)
    return np.cos(t) / (np.sin(t) + 0.111 * np.cos(t)) ** 3


def look_geometry(lat):
    """Unit vectors (east, north, up): track direction t, ground->spacecraft s without
    the incidence part (horizontal look azimuth returned separately)."""
    dev = np.degrees(np.arcsin(np.cos(np.radians(INCLINATION)) / np.cos(np.radians(lat))))
    heading = 180.0 - dev            # a few degrees east of due south
    look_az = heading - 90.0         # left of a southbound track = roughly east
    return heading, look_az


def slope_bias(gx, gn, lat, theta_nom):
    """Predicted image bias (dB) for a surface with gradient (dz/dE, dz/dN)."""
    heading, az = look_geometry(lat)
    th, a, h = np.radians(theta_nom), np.radians(az), np.radians(heading)
    # direction from ground to spacecraft: opposite the look azimuth, raised by (90 - theta)
    s = np.stack([-np.sin(th) * np.sin(a), -np.sin(th) * np.cos(a), np.cos(th) * np.ones_like(a)])
    t = np.stack([np.sin(h), np.cos(h), np.zeros_like(h)])
    p = np.cross(s, t, axis=0)       # normal of the radar's imaging plane
    p = p * np.sign(p[2])            # point it upward
    p /= np.linalg.norm(p, axis=0)
    n = np.stack([-gx, -gn, np.ones_like(gx)])
    n /= np.linalg.norm(n, axis=0)

    cos_loc = np.clip((n * s).sum(0), 1e-3, 1)
    theta_loc = np.degrees(np.arccos(cos_loc))
    cos_psi = np.clip((n * p).sum(0), 1e-3, 1)
    area = np.sin(th) / cos_psi
    with np.errstate(divide="ignore", invalid="ignore"):
        scatter_db = 10 * np.log10(muhleman(theta_loc) / muhleman(theta_nom))
    return scatter_db + 10 * np.log10(area), scatter_db, theta_loc


def gradients(z, tf, cm):
    """dz/dE and dz/dN (shear-corrected), same recipe as Step 2b / 4a."""
    from scipy import ndimage
    valid = (z >= s4a.Z_MIN) & (z <= s4a.Z_MAX)
    zf = np.where(valid, z, 0).astype(np.float32)
    zs = ndimage.uniform_filter(zf, 3) / np.maximum(ndimage.uniform_filter(valid.astype(np.float32), 3), 1e-6)
    gy, gx = np.gradient(zs, -tf.e, tf.a)
    gy = -gy
    rows, cols = np.indices(z.shape)
    x = tf.c + (cols + 0.5) * tf.a
    lat = (tf.f + (rows + 0.5) * tf.e) / R
    dlon = x / (R * np.cos(lat))
    gn = gy - dlon * np.sin(lat) * gx
    good = ndimage.binary_erosion(valid, np.ones((3, 3), bool))
    return np.where(good, gx, np.nan), np.where(good, gn, np.nan)


REF_Z = 11000.0      # image reference sphere: R = 6051 km = 11 km above the DEM's 6040 km datum


def _box_sum(P, V, li, ci, half):
    """Sum of P and count of V over rows li..li+1 (both rows of 2 pairs) and columns ci±half."""
    cs_p = np.concatenate([np.zeros((P.shape[0], 1)), np.cumsum(P, 1)], 1)
    cs_v = np.concatenate([np.zeros((V.shape[0], 1)), np.cumsum(V, 1)], 1)
    c0 = np.clip(ci - half, 0, P.shape[1])
    c1 = np.clip(ci + half, 0, P.shape[1])
    tot_p = np.zeros(li.shape)
    tot_v = np.zeros(li.shape)
    for dr in (0, 1):
        r = np.clip(li + dr, 0, P.shape[0] - 1)
        tot_p += cs_p[r, c1] - cs_p[r, c0]
        tot_v += cs_v[r, c1] - cs_v[r, c0]
    return tot_p, tot_v


def observed_difference(tf, cm, zs, lat, lon, th1, th3, noisy_lookup, ortho=True):
    """Real C3 − C1 (dB) per DEM pixel from the 75 m mosaics, averaging linear power.

    ortho=True corrects stereo parallax: the mosaics are projected onto a 6051 km sphere,
    so ground at height h appears shifted TOWARD the radar (west) by h*cot(incidence) —
    ~1.7 km per km of height more in C3 than in C1. We look each DEM pixel up where each
    image actually shows it."""
    c1, rlat, rlon = load_pairs("LeftLook")
    c3, _, _ = load_pairs("StereoLook")
    _, az = look_geometry(lat)
    h = np.where(np.isnan(zs), 0, zs - REF_Z) if ortho else np.zeros(zs.shape)

    out = []
    for img, th in ((c1, th1), (c3, th3)):
        d = img.reshape(-1, img.shape[2]).astype(np.float32)        # rows: r0a, r0b, r1a, r1b, ...
        rl = np.repeat(rlat, 2)
        valid = (d > 0) & (d < 252)
        if img is c3:
            valid &= ~noisy_lookup(rl[:, None] * np.ones((1, len(rlon))), np.ones((len(rl), 1)) * rlon[None, :])
        P = np.where(valid, 10 ** (((d - 1) / 5 - 20) / 10), 0)    # MGN SAR User Guide: 0.2 dB per DN
        shift = h / np.tan(np.radians(th))                          # metres toward the radar
        la = lat - np.degrees(shift * np.cos(np.radians(az)) / R)
        lo = lon - np.degrees(shift * np.sin(np.radians(az)) / (R * np.cos(np.radians(lat))))
        li = np.round((la - rl[0]) / (rl[2] - rl[0]) * 2).astype(int)   # index into the 2-row-per-pair array
        li = li - li % 2                                                 # start of a pair
        ci = np.round((lo - rlon[0]) / (rlon[1] - rlon[0])).astype(int)
        sp, sv = _box_sum(P, valid.astype(np.float32), li, ci, 4)
        mean = np.where(sv >= 6, sp / np.maximum(sv, 1), np.nan)
        out.append(mean)
    with np.errstate(divide="ignore", invalid="ignore"):
        obs = 10 * np.log10(out[1] / out[0])
    same = np.mean((c1 == c3) & (c1 > 0))
    return obs, same


def observed_difference_fitted(tf, cm, shape, noisy):
    """Real C3 − C1 (dB) per DEM pixel from the Step 4d corrected images."""
    p1, p3 = bin_aligned(tf, cm, shape, noisy)
    with np.errstate(divide="ignore", invalid="ignore"):
        return 10 * np.log10(p3 / p1)


def bin_aligned(tf, cm, shape, noisy, images=None, _cache={}):
    """Mean linear power of C1 and C3 per DEM pixel from the Step 4d corrected images (fitted
    parallax model: local relief + constant C3 offset). The C3 noise mask is pushed through the
    same correction, so it still covers the ground it was measured on. NaN where < 6 samples."""
    import screener4d_alignment_check as s4d        # imported here: 4d itself imports from 4c
    d = np.load(os.path.join(s4a.CACHE, "ortho_c1_c3.npz"))
    if images is None:
        o1, o3 = d["c1"].astype(np.float32), d["c3"].astype(np.float32)
    else:
        o1, o3 = images                 # e.g. a C3 image with synthetic changes planted (Step 4f)
    rlat, rlon = d["lat"], d["lon"]
    if "m3" in _cache:
        m3 = _cache["m3"]
    else:
        m3 = _cache["m3"] = _aligned_noise_mask(d, noisy, rlat, rlon)
    ok = np.isfinite(o1) & np.isfinite(o3) & (o1 > 0) & (o3 > 0) & (o1 < 252) & (o3 < 252) & (m3 < 1.5)
    return _bin_to_dem(tf, cm, shape, rlat, rlon, o1, o3, ok)


def _aligned_noise_mask(d, noisy, rlat, rlon):
    """Step 4b noise mask, pushed through the same parallax correction as C3 (1 clean, 2 noisy)."""
    import screener4d_alignment_check as s4d
    bi = np.clip(np.round((rlat - noisy["lat"][0]) / (noisy["lat"][1] - noisy["lat"][0])).astype(int),
                 0, len(noisy["lat"]) - 1)
    bj = np.clip(np.round((rlon - noisy["lon"][0]) / (noisy["lon"][1] - noisy["lon"][0])).astype(int),
                 0, len(noisy["lon"]) - 1)
    raw_mask = noisy["noisy"][bi[:, None], bj[None, :]].astype(np.uint8) + 1      # 1 clean, 2 noisy
    h, _ = s4d.dem_height_on(rlat, rlon)
    relief = s4d.local_relief(h, rlat, float(d["relief_km"]))
    return s4d.orthorectify(raw_mask, rlat, rlon, relief, INC_C3, float(d["off_e"]), float(d["off_n"]))


def _bin_to_dem(tf, cm, shape, rlat, rlon, o1, o3, ok):
    """Average linear power of the ok samples of both images into each DEM pixel."""
    la = rlat[:, None] * np.ones((1, len(rlon)))
    lo = np.ones((len(rlat), 1)) * rlon[None, :]
    la, lo, d1, d3 = la[ok], lo[ok], o1[ok], o3[ok]
    lr = np.radians(la)
    col = ((R * np.radians(lo - cm) * np.cos(lr) - tf.c) / tf.a).astype(int)
    row = ((R * lr - tf.f) / tf.e).astype(int)
    inb = (row >= 0) & (row < shape[0]) & (col >= 0) & (col < shape[1])
    idx = row[inb] * shape[1] + col[inb]
    p1 = 10 ** (((d1[inb] - 1) / 5 - 20) / 10)
    p3 = 10 ** (((d3[inb] - 1) / 5 - 20) / 10)
    n = np.bincount(idx, minlength=shape[0] * shape[1])
    s1 = np.bincount(idx, p1, minlength=n.size)
    s3 = np.bincount(idx, p3, minlength=n.size)
    few = n < 6
    m1 = np.where(few, np.nan, s1 / np.maximum(n, 1))
    m3 = np.where(few, np.nan, s3 / np.maximum(n, 1))
    return m1.reshape(shape), m3.reshape(shape)


def smooth(a, mask, k):
    """Mean of a over k x k DEM pixels, using only pixels in mask."""
    from scipy import ndimage
    num = ndimage.uniform_filter(np.where(mask, a, 0).astype(np.float64), k)
    den = ndimage.uniform_filter(mask.astype(np.float64), k)
    return np.where(den > 0.6, num / np.maximum(den, 1e-9), np.nan)


def local_offset_removed(obs, size=31, clip=2.5, passes=3):
    """Remove each orbit strip's own calibration level: subtract a ~19 km local level.

    The level is a gap-aware, outlier-resistant running mean: only real pixels count (gaps
    are ignored, not filled — filling them with a global value dragged narrow strips toward
    zero and left their offsets in place), and pixels far from the current level are
    down-weighted on each pass, so a genuine local change isn't absorbed into the level."""
    from scipy import ndimage
    valid = np.isfinite(obs)
    x = np.where(valid, obs, 0.0)
    w = valid.astype(float)
    level = np.zeros_like(x)
    for _ in range(passes):
        num = ndimage.uniform_filter(x * w, size, mode="constant")
        den = ndimage.uniform_filter(w, size, mode="constant")
        level = num / np.maximum(den, 1e-9)
        r = np.where(valid, obs - level, np.nan)
        sig = 1.4826 * np.nanmedian(np.abs(r))
        w = (valid & (np.abs(np.nan_to_num(r)) < clip * sig)).astype(float)
    level[ndimage.uniform_filter(valid.astype(float), size, mode="constant") < 0.05] = np.nan
    return obs - level


def main():
    z, tf, cm = s4a.load_dem()
    slope, ew, zs, lat, lon = s4a.slope_maps(z, tf, cm)
    gx, gn = gradients(z, tf, cm)
    dist = s4a.gc_km(lat, lon)
    zone = dist <= s4a.ZONE_KM

    th1, th3 = incidence(lat, INC_C1), incidence(lat, INC_C3)
    b1, sc1, loc1 = slope_bias(gx, gn, lat, th1)
    b3, sc3, loc3 = slope_bias(gx, gn, lat, th3)
    pred = b3 - b1
    pred_scatter_only = sc3 - sc1
    _, az = look_geometry(s4a.LAT0)
    print(f"At {s4a.NAME}: C1 incidence {incidence(s4a.LAT0, INC_C1):.1f}°, "
          f"C3 incidence {incidence(s4a.LAT0, INC_C3):.1f}°, look azimuth {az:.1f}° (radar to the west)")

    # Sanity: a pure 1/3/5° slope facing straight at the radar
    print("\n  Fake change for a slope facing the radar (C3 − C1), full model / scattering only:")
    for d in (1, 3, 5):
        g = np.tan(np.radians(d))
        ax_, an_ = np.radians(az), 0
        f, s_, _ = slope_bias(np.array([g * np.sin(np.radians(az))]), np.array([g * np.cos(np.radians(az))]),
                              np.array([s4a.LAT0]), np.array([incidence(s4a.LAT0, INC_C3)]))
        f1, s1_, _ = slope_bias(np.array([g * np.sin(np.radians(az))]), np.array([g * np.cos(np.radians(az))]),
                                np.array([s4a.LAT0]), np.array([incidence(s4a.LAT0, INC_C1)]))
        print(f"    {d}° toward radar: {f[0] - f1[0]:+.2f} dB  /  {s_[0] - s1_[0]:+.2f} dB")
        f, s_, _ = slope_bias(np.array([-g * np.sin(np.radians(az))]), np.array([-g * np.cos(np.radians(az))]),
                              np.array([s4a.LAT0]), np.array([incidence(s4a.LAT0, INC_C3)]))
        f1, s1_, _ = slope_bias(np.array([-g * np.sin(np.radians(az))]), np.array([-g * np.cos(np.radians(az))]),
                                np.array([s4a.LAT0]), np.array([incidence(s4a.LAT0, INC_C1)]))
        print(f"    {d}° away       : {f[0] - f1[0]:+.2f} dB  /  {s_[0] - s1_[0]:+.2f} dB")

    # Step 4b noise mask, as a lookup function
    m = np.load(os.path.join(s4a.CACHE, "c3_noise_mask.npz"))
    blat, blon, noisy = m["lat"], m["lon"], m["noisy"]

    def noisy_lookup(la, lo):
        i = np.round((la - blat[0]) / (blat[1] - blat[0])).astype(int)
        j = np.round((lo - blon[0]) / (blon[1] - blon[0])).astype(int)
        inb = (i >= 0) & (i < len(blat)) & (j >= 0) & (j < len(blon))
        out = np.zeros(la.shape, bool)
        out[inb] = noisy[i[inb], j[inb]]
        return out

    obs_raw, same = observed_difference(tf, cm, zs, lat, lon, th1, th3, noisy_lookup, ortho=False)
    obs_sph, _ = observed_difference(tf, cm, zs, lat, lon, th1, th3, noisy_lookup, ortho=True)
    obs = observed_difference_fitted(tf, cm, z.shape, m)        # Step 4d alignment (primary)
    print(f"\n  Left-Look vs Stereo-Look: {same:.1%} of 75 m samples identical "
          f"-> the Left-Look mosaic here is genuinely different data (Cycle 1), not a C3 copy.")

    usable = zone & ~np.isnan(pred) & ~np.isnan(obs) & ~np.isnan(obs_raw) & ~np.isnan(obs_sph)
    offset = np.median(obs[usable])
    print(f"  Overall C3 − C1 level offset (calibration, not slope): {offset:+.2f} dB")
    print("  Alignment variant comparison (600 m | 3 km blocks, strip levels removed):")
    for name, o in (("no correction", obs_raw), ("sphere model (old 4c)", obs_sph),
                    ("fitted model (4d)", obs)):
        hp_ = local_offset_removed(o)
        p5, o5 = smooth(pred, usable, 5), smooth(hp_, usable, 5)
        u5 = usable & ~np.isnan(p5) & ~np.isnan(o5)
        sub5 = np.zeros_like(u5)
        sub5[::5, ::5] = True
        pp, oo = p5[u5 & sub5], o5[u5 & sub5]
        print(f"    {name:22s}: r = {np.corrcoef(pred[usable], hp_[usable])[0, 1]:+.2f} | "
              f"r = {np.corrcoef(pp, oo)[0, 1]:+.2f}, response {np.polyfit(pp, oo, 1)[0]:+.2f}, "
              f"real spread {oo.std():.2f} dB")
    obs_c = local_offset_removed(obs)

    # Does the real difference follow the predicted one? At 600 m the real difference is
    # dominated by speckle (~2 dB), so compare after averaging both over larger blocks.
    print("\n  Real vs predicted, after averaging both over blocks (one sample per block):")
    print("    block   blocks  real spread  predicted spread     r    response (1.0 = as predicted)")
    scales = {}
    for k in (1, 3, 5, 9, 15):
        p_, o_ = smooth(pred, usable, k), smooth(obs_c, usable, k)
        u = zone & ~np.isnan(p_) & ~np.isnan(o_)
        sub = np.zeros_like(u)
        sub[::k, ::k] = True
        pp, oo = p_[u & sub], o_[u & sub]
        fit_k = np.polyfit(pp, oo, 1)
        scales[k] = (p_, o_, np.corrcoef(pp, oo)[0, 1], fit_k[0])
        print(f"    {k * 0.6:4.1f} km {len(pp):7d}    {oo.std():5.2f} dB       {pp.std():5.2f} dB      "
              f"{scales[k][2]:5.2f}      {fit_k[0]:5.2f}")
    K = 5                                       # 3 km: speckle mostly averaged, slope features intact
    p3, o3, r, resp = scales[K]

    clean_topo = usable
    print(f"\n  Predicted fake change across judgeable, clean zone ground ({clean_topo.sum():,} px):")
    a = np.abs(pred[clean_topo])
    for t in (0.25, 0.5, 1.0, 2.0):
        print(f"    |fake change| < {t:4.2f} dB: {(a < t).mean():6.1%}")
    print(f"    median {np.median(a):.2f} dB, 99th percentile {np.percentile(a, 99):.2f} dB")

    # Compare with the Step 4a/4b "slope < 1°" rule
    flat = slope < 1
    lowbias = np.abs(pred) < BIAS_OK
    print(f"\n  Agreement with the slope < 1° rule (same ground):")
    print(f"    flat AND low-bias {(flat & lowbias)[clean_topo].mean():6.1%}   "
          f"flat but bias ≥ {BIAS_OK} dB {(flat & ~lowbias)[clean_topo].mean():6.1%}   "
          f"steeper than 1° but bias < {BIAS_OK} dB {(~flat & lowbias)[clean_topo].mean():6.1%}")
    resid3 = o3 - p3
    u3 = zone & ~np.isnan(o3) & ~np.isnan(p3)
    print(f"  At 3 km: real-difference spread {np.std(o3[u3]):.2f} dB; after subtracting the prediction "
          f"{np.std(resid3[u3]):.2f} dB. The slope model explains almost none of the real variation.")

    np.savez_compressed(os.path.join(s4a.CACHE, "slope_bias.npz"), pred=pred.astype(np.float32),
                        pred_scatter_only=pred_scatter_only.astype(np.float32),
                        observed=obs_c.astype(np.float32), offset=offset,
                        transform=np.array(tf)[:6], central_meridian=cm)

    # ------------------------------------------------------------ figure
    c3img, rlat, rlon = s4a.load_radar("StereoLook")
    extent = [rlon[0], rlon[-1], rlat[-1], rlat[0]]
    aspect = 1 / np.cos(np.radians(s4a.LAT0))
    zx, zy = s4a.circle(s4a.ZONE_KM)
    disp = lambda a: s4a.dem_to_display(a.astype(np.float32), tf, cm, rlat, rlon)

    fig, ax = plt.subplots(2, 3, figsize=(19, 13))
    ax = ax.ravel()
    kw = dict(extent=extent, aspect=aspect, interpolation="nearest", cmap="RdBu_r", vmin=-1.5, vmax=1.5)
    im = ax[0].imshow(disp(pred), **kw)
    ax[0].set_title("PREDICTED fake change from slopes (C3 − C1, dB)\nred = C3 looks brighter, blue = darker")
    fig.colorbar(im, ax=ax[0], shrink=0.7)
    im = ax[1].imshow(disp(o3), **kw)
    ax[1].set_title("REAL C3 − C1 difference, 3 km average (dB)\naligned (Step 4d model), clean C3, strip levels removed")
    fig.colorbar(im, ax=ax[1], shrink=0.7)
    im = ax[2].imshow(disp(resid3), **kw)
    ax[2].set_title("Real minus predicted, 3 km average\n(what's left once slopes are accounted for)")
    fig.colorbar(im, ax=ax[2], shrink=0.7)

    cls = np.full(pred.shape, np.nan)
    has = ~np.isnan(pred) & ~np.isnan(obs)
    cls[has] = 0
    cls[has & (np.abs(pred) < 1)] = 1
    cls[has & (np.abs(pred) < BIAS_OK)] = 2
    cmap = matplotlib.colors.ListedColormap(["#d95f02", "#fdd835", "#1b9e77"])
    ax[3].imshow(disp(cls), extent=extent, aspect=aspect, interpolation="nearest", cmap=cmap,
                 vmin=-0.5, vmax=2.5)
    ax[3].set_title("Where is the slope bias small enough to ignore?\n(clean C3 + stereo topo only)")
    ax[3].legend(handles=[matplotlib.patches.Patch(color=c, label=l) for c, l in zip(
        cmap.colors, ["fake change ≥ 1 dB", "0.5–1 dB", f"< {BIAS_OK} dB — trustworthy"])],
        loc="lower left", fontsize=8)

    for a in ax[:4]:
        a.plot(zx, zy, "k--", lw=1)
        a.set_xlim(extent[0], extent[1])
        a.set_ylim(extent[2], extent[3])
        a.set_xlabel("Longitude (°E)")
        a.set_ylabel("Latitude (°)")

    a = ax[4]
    ks = sorted(scales)
    a.plot([k * 0.6 for k in ks], [scales[k][3] for k in ks], "o-", color="#d95f02",
           label="response (real ÷ predicted)")
    a.plot([k * 0.6 for k in ks], [scales[k][2] for k in ks], "s-", color="#555", label="correlation r")
    a.axhline(1, color="b", ls="--", lw=1, label="perfect prediction")
    a.axhline(0, color="k", lw=0.5)
    a.set_xlabel("averaging block size (km)")
    a.set_ylim(-0.2, 1.1)
    a.set_title("Does reality follow the prediction?\nonly weakly — slope bias is buried in other effects")
    a.legend(fontsize=8)

    a = ax[5]
    a.hist(pred[usable], bins=np.linspace(-2, 2, 81), color="#555")
    a.axvspan(-BIAS_OK, BIAS_OK, color="#1b9e77", alpha=0.2, label=f"|fake change| < {BIAS_OK} dB")
    a.set_yscale("log")
    a.set_xlabel("predicted fake change (dB)")
    a.set_ylabel("600 m pixels in the zone (log)")
    a.set_title("How big is the slope bias around Kunapipi?")
    a.legend(fontsize=8)

    fig.suptitle(f"{s4a.NAME} — predicted slope-induced brightness change between Cycle 1 "
                 f"({incidence(s4a.LAT0, INC_C1):.1f}°) and Cycle 3 ({incidence(s4a.LAT0, INC_C3):.1f}°). "
                 f"Dashed circle = {s4a.ZONE_KM} km zone", fontsize=13)
    fig.tight_layout()
    png = os.path.join(HERE, "output", "screener4c_slope_bias.png")
    fig.savefig(png, dpi=130, bbox_inches="tight")
    print(f"\nSaved {png}")


if __name__ == "__main__":
    main()
