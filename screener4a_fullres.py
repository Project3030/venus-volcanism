"""
Screener Step 4a — Full-resolution slope check around one target volcano.
(Written for Kunapipi Mons; the target now comes from targets/<name>.toml.)

WHY: Step 3 ranked Kunapipi Mons #1 among large volcanoes, but it judged
flatness from 0.1° cells (~10 km). A cell's *median* slope can hide steep
bits inside it — and volcano flanks are exactly where steep bits live.
Here we re-check at the DEM's native 600 m pixels, so we can see WHICH
ground around Kunapipi is flat enough for a trustworthy C1-vs-C3 comparison.

We also look at the east-west tilt on its own. Magellan flew a near-polar
orbit and looked sideways, so its radar beam ran roughly east-west.
Tilting the ground toward or away from the radar changes the angle the
beam hits it at (the "local incidence angle"), and that changes
brightness. A north-south tilt barely changes that angle.

HOW:
  1. Cut a ~440 km box around the summit out of the Herrick DEM swath named
     in the target file (sinusoidal projection, 600 m pixels).
  1b. Mask stereo-DEM artefact bands (see dem_seam_mask): narrow N-S bands, tied to
     the orbit-strip geometry, where the heights jitter ~10x more than the
     surrounding plains. First found at Sif Mons (notes/session_2026-11-05_sif.md).
  2. Slope exactly as in Step 2b: mask junk → 3x3 smoothing → gradient →
     sinusoidal shear correction. Also keep the east-west tilt.
  3. Stream the matching patch of the USGS Left-Look (Cycle 1) and
     Stereo-Look (Cycle 3) radar mosaics at 300 m, for context and to
     know which DEM pixels Cycle 3 actually imaged. Cached after first run.
  4. Statistics inside the study zone (same zone as Step 3):
     area shares, slope vs distance from the summit, and the largest
     connected flat patches = candidate study sites.

Outputs (<target> = the target's slug, e.g. kunapipi):
  output/<target>/screener4a_fullres.png
  output/<target>/screener4a_patches.csv
  data/<target>/radar_c1.npz, radar_c3.npz   (cached radar crops)

Run: python3 screener4a_fullres.py --target kunapipi   (~2 min first time, ~5 s after)
"""
import csv
import os
import threading
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import rasterio
from rasterio.windows import Window, from_bounds
from scipy import ndimage
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from target import T

HERE = os.path.dirname(os.path.abspath(__file__))
DEM = T.dem
CACHE = T.cache
MOSAIC = ("/vsicurl/https://asc-pds-services.s3.us-west-2.amazonaws.com/mosaic/"
          "Venus_Magellan_{}_mosaic_global_75m.tif")
# The mosaics run from -180 to +180°E; targets use 0-360°E. A box east of 180°E is read at
# lon - 360 and its longitudes are shifted back afterwards.
MOSAIC_LON_SHIFT = 360.0 if T.lon_east > 180 else 0.0

R = 6051000.0
Z_MIN, Z_MAX = 7000, 23500
NAME = T.name
LAT0, LON0 = T.lat, T.lon_east     # study-zone centre (catalogue point; see target file)
ZONE_KM = T.zone_km                # Step 3 study-zone radius
BOX_KM = T.box_km                  # half-width of the box we cut out (zone + context)
RADAR_STEP = 4                     # keep every 4th 75 m pixel -> 300 m
STEP3 = T.step3                    # Step 3 scores for this target (from screener3_targets.csv)


def box_bounds():
    dlat = np.degrees(BOX_KM * 1000 / R)
    dlon = dlat / np.cos(np.radians(LAT0))
    lo, hi = LON0 - dlon, LON0 + dlon
    if not (0 <= lo and hi <= 180 or 180 <= lo and hi <= 360):
        raise SystemExit(f"{NAME}: box crosses 0°E or 180°E, which the mosaic reader can't split yet")
    return LAT0 - dlat, LAT0 + dlat, LON0 - dlon, LON0 + dlon


def mosaic_cols(tf, lon_min, lon_max):
    """First/last mosaic column for a 0-360°E longitude range."""
    return (int((R * np.radians(lon_min - MOSAIC_LON_SHIFT) - tf.c) / tf.a),
            int((R * np.radians(lon_max - MOSAIC_LON_SHIFT) - tf.c) / tf.a))


def mosaic_lons(tf, cols):
    """0-360°E longitude of mosaic column centres."""
    return np.degrees((tf.c + (cols + 0.5) * tf.a) / R) + MOSAIC_LON_SHIFT


def gc_km(lat, lon):
    """Great-circle distance (km) from the summit."""
    la, lo = np.radians(lat), np.radians(lon)
    la0, lo0 = np.radians(LAT0), np.radians(LON0)
    c = np.sin(la) * np.sin(la0) + np.cos(la) * np.cos(la0) * np.cos(lo - lo0)
    return R / 1000 * np.arccos(np.clip(c, -1, 1))


def circle(radius_km):
    """lon/lat points of a circle radius_km around the summit (for plotting)."""
    d = radius_km * 1000 / R
    b = np.radians(np.linspace(0, 360, 361))
    la0, lo0 = np.radians(LAT0), np.radians(LON0)
    la = np.arcsin(np.sin(la0) * np.cos(d) + np.cos(la0) * np.sin(d) * np.cos(b))
    lo = lo0 + np.arctan2(np.sin(b) * np.sin(d) * np.cos(la0), np.cos(d) - np.sin(la0) * np.sin(la))
    return np.degrees(lo), np.degrees(la)


# ---------------------------------------------------------------- DEM + slope
def load_dem():
    lat_min, lat_max, lon_min, lon_max = box_bounds()
    with rasterio.open(DEM) as src:
        wkt = src.crs.to_wkt()
        cm = float(wkt.split('longitude_of_center",')[1].split("]")[0])
        lats = np.radians(np.linspace(lat_min, lat_max, 50))
        xs = [R * np.radians(lo - cm) * np.cos(lats) for lo in (lon_min, lon_max)]
        win = from_bounds(min(x.min() for x in xs), R * np.radians(lat_min),
                          max(x.max() for x in xs), R * np.radians(lat_max), src.transform)
        win = win.round_offsets().round_lengths()
        z = src.read(1, window=win)
        tf = src.window_transform(win)
    bad = dem_seam_mask(z, tf, cm)
    z = np.where(bad, 0, z)            # 0 is below Z_MIN, so every step treats it as "no topography"
    return z, tf, cm


SEAM_SLAB_DEG = 0.5      # latitude slab in which a band must be rough along its whole length
SEAM_BIN_DEG = 0.02      # longitude bin width
SEAM_FACTOR = 4.0        # a bin is a band if its roughness is > this x the slab's typical bin ...
SEAM_MIN_M = 5.0         # ... and > this many metres (~0.5° of slope error over 600 m; smaller is harmless)
SEAM_PAD_DEG = 0.04      # extra width masked either side of a flagged bin
SEAM_LINK_BINS = 3       # a flag needs a flagged bin within this many bins in a neighbouring slab


def dem_seam_mask(z, tf, cm, verbose=[True]):
    """True where the stereo DEM has artefact bands.

    Roughness = |second difference| of height along rows (m), the jitter of noisy stereo matching.
    In each 0.5° latitude slab, take the median roughness in every 0.02° longitude bin. Real terrain
    (a scarp, a summit) is rough in a few places along a bin; an artefact band is rough all the way
    along it. Bins above SEAM_FACTOR x the slab's median bin and above SEAM_MIN_M are masked, padded by
    SEAM_PAD_DEG. A flag must continue into a neighbouring slab (an artefact band runs for hundreds of km;
    a caldera or scarp does not). Slab by slab, so the mask follows bands that drift with the orbit tracks."""
    zf = np.where((z >= Z_MIN) & (z <= Z_MAX), z.astype(np.float32), np.nan)
    rough = np.full(z.shape, np.nan, np.float32)
    rough[:, 1:-1] = np.abs(zf[:, 2:] - 2 * zf[:, 1:-1] + zf[:, :-2])
    rows, cols = np.indices(z.shape)
    lat = np.degrees((tf.f + (rows + 0.5) * tf.e) / R)
    lon = cm + np.degrees((tf.c + (cols + 0.5) * tf.a) / (R * np.cos(np.radians(lat))))
    b = np.floor(lon / SEAM_BIN_DEG).astype(int)
    slabs = np.arange(lat.min(), lat.max(), SEAM_SLAB_DEG)
    flagged = set()                                    # (slab index, longitude bin)
    for j, l0 in enumerate(slabs):
        in_slab = (lat >= l0) & (lat < l0 + SEAM_SLAB_DEG)
        med = {}
        for k in np.unique(b[in_slab]):
            v = rough[in_slab & (b == k)]
            v = v[np.isfinite(v)]
            if v.size >= 20:
                med[k] = np.median(v)
        if len(med) < 10:
            continue
        typical = np.median(list(med.values()))
        flagged |= {(j, k) for k, m in med.items() if m > max(SEAM_FACTOR * typical, SEAM_MIN_M)}
    # A band runs on: keep a flag only if the slab above or below is flagged within SEAM_LINK_BINS.
    # This drops single-slab hits such as a caldera rim (Kunapipi) that are real terrain.
    keep = {(j, k) for j, k in flagged
            if any((j + dj, k + dk) in flagged for dj in (-1, 1) for dk in range(-SEAM_LINK_BINS, SEAM_LINK_BINS + 1))}
    bad = np.zeros(z.shape, bool)
    for j, k in keep:
        l0 = slabs[j]
        lo_, hi_ = k * SEAM_BIN_DEG - SEAM_PAD_DEG, (k + 1) * SEAM_BIN_DEG + SEAM_PAD_DEG
        bad |= (lat >= l0) & (lat < l0 + SEAM_SLAB_DEG) & (lon >= lo_) & (lon < hi_)
    bands = [round((k + 0.5) * SEAM_BIN_DEG, 1) for _, k in keep]
    if verbose[0]:
        valid = np.isfinite(zf)
        print(f"  DEM artefact bands: {(bad & valid).sum() / max(valid.sum(), 1):.1%} of valid DEM pixels masked"
              + (f", around {', '.join(f'{x:.1f}' for x in sorted(set(bands)))}°E" if bands else ""))
        verbose[0] = False
    return bad


def slope_maps(z, tf, cm):
    valid = (z >= Z_MIN) & (z <= Z_MAX)
    zf = np.where(valid, z, 0).astype(np.float32)
    num = ndimage.uniform_filter(zf, 3)
    den = ndimage.uniform_filter(valid.astype(np.float32), 3)
    zs = num / np.maximum(den, 1e-6)

    gy, gx = np.gradient(zs, -tf.e, tf.a)
    gy = -gy
    rows, cols = np.indices(z.shape)
    x = tf.c + (cols + 0.5) * tf.a
    y = tf.f + (rows + 0.5) * tf.e
    lat = y / R
    dlon = x / (R * np.cos(lat))
    g_north = gy - dlon * np.sin(lat) * gx

    good = ndimage.binary_erosion(valid, np.ones((3, 3), bool))
    slope = np.where(good, np.degrees(np.arctan(np.hypot(gx, g_north))), np.nan)
    ew_tilt = np.where(good, np.degrees(np.arctan(np.abs(gx))), np.nan)
    zs = np.where(valid, zs, np.nan)
    return slope, ew_tilt, zs, np.degrees(lat), cm + np.degrees(dlon)


# ---------------------------------------------------------------- radar crops
def load_radar(look):
    path = os.path.join(CACHE, f"radar_{'c1' if look == 'LeftLook' else 'c3'}.npz")
    if os.path.exists(path):
        d = np.load(path)
        return d["img"], d["lat"], d["lon"]

    lat_min, lat_max, lon_min, lon_max = box_bounds()
    url = MOSAIC.format(look)
    with rasterio.open(url) as src:
        tf = src.transform
    r0 = int((tf.f - R * np.radians(lat_max)) / -tf.e)
    r1 = int((tf.f - R * np.radians(lat_min)) / -tf.e)
    c0, c1 = mosaic_cols(tf, lon_min, lon_max)
    rows = list(range(r0, r1, RADAR_STEP))

    local = threading.local()

    def read_row(r):
        if not hasattr(local, "src"):
            local.src = rasterio.open(url)
        return local.src.read(1, window=Window(c0, r, c1 - c0, 1))[0, ::RADAR_STEP]

    print(f"  streaming {look} mosaic: {len(rows)} rows ...", flush=True)
    with ThreadPoolExecutor(16) as ex:
        img = np.stack(list(ex.map(read_row, rows)))
    lat = np.degrees((tf.f + (np.array(rows) + 0.5) * tf.e) / R)
    lon = mosaic_lons(tf, np.arange(c0, c1, RADAR_STEP))
    os.makedirs(CACHE, exist_ok=True)
    np.savez_compressed(path, img=img, lat=lat, lon=lon)
    return img, lat, lon


def sample_radar(img, rlat, rlon, lat, lon):
    """Nearest radar pixel for each (lat, lon); 0 where outside the crop."""
    r = np.round((lat - rlat[0]) / (rlat[1] - rlat[0])).astype(int)
    c = np.round((lon - rlon[0]) / (rlon[1] - rlon[0])).astype(int)
    ok = (r >= 0) & (r < img.shape[0]) & (c >= 0) & (c < img.shape[1])
    out = np.zeros(lat.shape, img.dtype)
    out[ok] = img[r[ok], c[ok]]
    return out


def dem_to_display(arr, tf, cm, rlat, rlon):
    """Resample a DEM-grid array onto the radar lat/lon grid (nearest)."""
    la, lo = np.meshgrid(np.radians(rlat), np.radians(rlon - cm), indexing="ij")
    col = ((R * lo * np.cos(la) - tf.c) / tf.a).astype(int)
    row = ((R * la - tf.f) / tf.e).astype(int)
    ok = (row >= 0) & (row < arr.shape[0]) & (col >= 0) & (col < arr.shape[1])
    out = np.full(la.shape, np.nan, np.float32)
    out[ok] = arr[row[ok], col[ok]]
    return out


# ---------------------------------------------------------------- main
def main():
    z, tf, cm = load_dem()
    slope, ew, zs, lat, lon = slope_maps(z, tf, cm)
    dist = gc_km(lat, lon)
    c1, rlat, rlon = load_radar("LeftLook")
    c3, rlat3, rlon3 = load_radar("StereoLook")

    # Every DEM pixel is 600 m x 600 m (sinusoidal = equal area), so counts = area.
    px_km2 = (tf.a / 1000) ** 2
    zone = dist <= ZONE_KM
    imaged = sample_radar(c3, rlat3, rlon3, lat, lon) > 0
    topo = ~np.isnan(slope)
    flat = imaged & topo & (slope < 1)
    n = zone.sum()

    print(f"\n{NAME} — {ZONE_KM} km study zone, {n * px_km2:,.0f} km² ({n:,} DEM pixels of 600 m)")
    print(f"                         Step 3 (0.1° cells)   Step 4a (600 m pixels)")
    print(f"  imaged by Cycle 3      {STEP3['c3_frac']:6.1%}               {imaged[zone].mean():6.1%}")
    print(f"  has stereo topography  {STEP3['topo_frac']:6.1%}               {topo[zone].mean():6.1%}")
    print(f"  C3 + topo + slope < 1° {STEP3['flat_frac']:6.1%}               {flat[zone].mean():6.1%}")
    print(f"  median slope           {STEP3['median_slope']:5.2f}°               "
          f"{np.nanmedian(slope[zone & imaged]):5.2f}°")

    judged = zone & imaged & topo
    print(f"\n  Of the zone ground we CAN judge ({judged.mean() / zone.mean():.0%} of the zone):")
    for t in (0.5, 1, 2, 3, 5):
        print(f"    slope < {t:<3}°: {(slope[judged] < t).mean():6.1%}"
              f"     east-west tilt < {t:<3}°: {(ew[judged] < t).mean():6.1%}")

    # Slope vs distance from the summit
    edges = np.arange(0, BOX_KM + 1, 10)
    prof = []
    for a, b in zip(edges[:-1], edges[1:]):
        m = (dist >= a) & (dist < b) & imaged & topo
        prof.append((a + 5, np.median(slope[m]) if m.any() else np.nan,
                     (slope[m] < 1).mean() if m.any() else np.nan,
                     m.sum() / max(((dist >= a) & (dist < b)).sum(), 1)))
    prof = np.array(prof)
    print("\n  distance (km)  median slope  share < 1°  judgeable share")
    for d, med, f1, cov in prof[::2]:
        print(f"    {d:5.0f}          {med:5.2f}°      {f1:6.1%}      {cov:6.1%}")

    # Largest connected flat patches (opening removes speckle smaller than ~1.8 km)
    clean = ndimage.binary_opening(flat & zone, np.ones((3, 3), bool))
    labels, nlab = ndimage.label(clean)
    sizes = ndimage.sum(clean, labels, range(1, nlab + 1))
    order = np.argsort(sizes)[::-1][:8]
    patches = []
    for rank, i in enumerate(order, 1):
        m = labels == i + 1
        patches.append(dict(rank=rank, area_km2=round(sizes[i] * px_km2),
                            lat=round(float(lat[m].mean()), 3), lon_east=round(float(lon[m].mean()), 3),
                            dist_km=round(float(dist[m].mean())),
                            median_slope=round(float(np.median(slope[m])), 2),
                            median_ew_tilt=round(float(np.median(ew[m])), 2)))
    print(f"\n  {nlab} separate flat patches ≥ ~2 km wide. Largest:")
    print("    #  area km²     lat     lon°E  dist km  slope  E-W tilt")
    for p in patches:
        print(f"   {p['rank']:2d}  {p['area_km2']:7,}  {p['lat']:7.2f}  {p['lon_east']:7.2f}  "
              f"{p['dist_km']:6d}   {p['median_slope']:4.2f}°  {p['median_ew_tilt']:4.2f}°")
    share = sizes[order[:3]].sum() / clean.sum()
    print(f"  The top 3 patches hold {share:.0%} of all the flat zone ground.")

    out_csv = T.out("screener4a_patches.csv")
    with open(out_csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(patches[0]))
        w.writeheader()
        w.writerows(patches)

    # ------------------------------------------------------------ figure
    extent = [rlon[0], rlon[-1], rlat[-1], rlat[0]]
    aspect = 1 / np.cos(np.radians(LAT0))
    zx, zy = circle(ZONE_KM)
    disp_slope = dem_to_display(slope, tf, cm, rlat, rlon)
    disp_ew = dem_to_display(ew, tf, cm, rlat, rlon)
    disp_z = dem_to_display(zs, tf, cm, rlat, rlon)
    disp_lab = dem_to_display(np.where(labels > 0, labels, 0).astype(np.float32), tf, cm, rlat, rlon)

    fig, axes = plt.subplots(2, 3, figsize=(19, 13))
    ax = axes.ravel()

    def radar(a, img, title):
        a.imshow(np.where(img > 0, img, np.nan), extent=extent, cmap="gray",
                 vmin=np.percentile(img[img > 0], 1), vmax=np.percentile(img[img > 0], 99),
                 aspect=aspect, interpolation="nearest")
        a.set_title(title)

    radar(ax[0], c1, "Cycle 1 radar (Left-Look mosaic)")
    c3_disp = sample_radar(c3, rlat3, rlon3, *np.meshgrid(rlat, rlon, indexing="ij"))
    radar(ax[1], c3_disp, "Cycle 3 radar (Stereo-Look mosaic)\nblank = Cycle 3 never imaged")

    im = ax[2].imshow((disp_z - 11900) / 1000, extent=extent, cmap="terrain", aspect=aspect,
                      interpolation="nearest")
    ax[2].set_title("Stereo elevation (km above mean surface)\nblank = no stereo topography")
    fig.colorbar(im, ax=ax[2], shrink=0.7)

    cls = np.full(disp_slope.shape, np.nan)
    has = ~np.isnan(disp_slope)
    cls[(c3_disp > 0) & ~has] = 0
    cls[has] = 1
    cls[has & (disp_slope < 3)] = 2
    cls[has & (disp_slope < 1)] = 3
    cmap = matplotlib.colors.ListedColormap(["#bbbbbb", "#d95f02", "#fdd835", "#1b9e77"])
    ax[3].imshow(cls, extent=extent, cmap=cmap, vmin=-0.5, vmax=3.5, aspect=aspect,
                 interpolation="nearest")
    ax[3].set_title("Slope at 600 m — where is change detection trustworthy?")
    ax[3].legend(handles=[matplotlib.patches.Patch(color=c, label=l) for c, l in zip(
        cmap.colors, ["C3 imaged, no stereo topo", "steep ≥ 3°", "moderate 1–3°", "flat < 1°"])],
        loc="lower left", fontsize=8)
    for p in patches[:5]:
        ax[3].annotate(str(p["rank"]), (p["lon_east"], p["lat"]), color="white", fontsize=12,
                       fontweight="bold", ha="center", va="center",
                       bbox=dict(boxstyle="circle", fc="black", alpha=0.6))

    im = ax[4].imshow(disp_ew, extent=extent, cmap="magma_r", vmin=0, vmax=3, aspect=aspect,
                      interpolation="nearest")
    ax[4].set_title("East-west tilt only (toward/away from the radar)")
    fig.colorbar(im, ax=ax[4], shrink=0.7, label="degrees")

    for a in ax[:5]:
        a.plot(zx, zy, "c--", lw=1.2)
        a.plot(LON0, LAT0, "c+", ms=12, mew=2)
        a.set_xlim(extent[0], extent[1])
        a.set_ylim(extent[2], extent[3])
        a.set_xlabel("Longitude (°E)")
        a.set_ylabel("Latitude (°)")

    a = ax[5]
    a.plot(prof[:, 0], prof[:, 1], "k-o", ms=3, label="median slope (°)")
    a.set_xlabel("Distance from summit (km)")
    a.set_ylabel("median slope (°)")
    a.axvline(ZONE_KM, color="c", ls="--")
    a.axhline(1, color="#1b9e77", ls=":")
    a2 = a.twinx()
    a2.plot(prof[:, 0], prof[:, 2] * 100, "-s", color="#1b9e77", ms=3, label="share < 1° (%)")
    a2.plot(prof[:, 0], prof[:, 3] * 100, "-^", color="#888888", ms=3, label="judgeable (%)")
    a2.set_ylim(0, 100)
    a2.set_ylabel("%")
    a.legend(loc="upper center", fontsize=8)
    a2.legend(loc="center right", fontsize=8)
    a.set_title("Steepness vs distance from the summit")

    fig.suptitle(f"{NAME} ({T.where}) — full-resolution slope check. "
                 f"Dashed circle = {ZONE_KM} km study zone", fontsize=14)
    fig.tight_layout()
    png = T.out("screener4a_fullres.png")
    fig.savefig(png, dpi=130, bbox_inches="tight")
    print(f"\nSaved {png}\n      {out_csv}")


if __name__ == "__main__":
    main()
