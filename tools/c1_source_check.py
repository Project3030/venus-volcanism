"""
Is our "Cycle 1" image really Cycle 1?

WHY: Steps 4a-4g take the 1990-91 image from the USGS Left-Look global mosaic. Its labels don't say
which Magellan cycle each pixel came from. If a patch had been filled with later left-looking data,
"C3 - C1" there would compare 1992 with 1992 and hide any change.

HOW: radar images are covered in speckle, a random grain that is different in every acquisition but
identical in every copy of the same acquisition. So speckle is a fingerprint. For every ~5 km tile of
the box we compare the mosaic's fine grain with each original Cycle 1 orbit strip (F-BIDR, from NASA
PDS) that crosses it:
  * same acquisition  -> the grain matches (correlation well above zero)
  * other acquisition -> no match (correlation ~0, like the "null": the same strip shifted ~1 km)
The orbit labels give the cycle and date of each matching strip.

Run: python3 tools/c1_source_check.py --target niobe [--orbits 960 1010]
     (without --orbits the range is a rough guess that fails far from the equator; Kunapipi needs 899 937)
     (needs the Step 4b cache radar_c1_pairs.npz; downloads ~5 MB of line tables + ~2 MB of image per orbit)
Writes output/<target>/c1_source_check.png and prints a summary.
"""
import os
import re
import subprocess
import sys

import numpy as np
from scipy import ndimage

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import screener4a_fullres as s4a                      # noqa: E402  (reads --target)
from screener4b_c3_noise_mask import load_pairs       # noqa: E402

FBIDR = "https://pds-geosciences.wustl.edu/mgn/urn-nasa-pds-magellan_fbidr/data"
R_FB = 6051800.0
DIR = os.path.join(s4a.CACHE, "c1src")
TILE_R, TILE_C = 16, 64          # 16 row pairs x 300 m = 4.8 km; 64 columns x 75 m
HP = 9                           # high-pass: remove the 9-column running mean (keeps only the grain)
SEARCH = 10                      # +-10 pixels when registering a strip to the mosaic
NULL_SHIFT = 14                  # pixels; far beyond the speckle size, so only terrain texture is left
LOCAL = 2                        # extra +-2 pixels allowed tile by tile
MIN_PIX = 600                    # tile pixels needed for a correlation


def curl(url, *args, binary=False):
    r = subprocess.run(["curl", "-s", "-f", "--retry", "3", *args, url], capture_output=True)
    return r.stdout if binary else r.stdout.decode(errors="replace")


def orbit_bases(first, last):
    out = {}
    for start in sorted({o // 100 * 100 for o in range(first, last + 1)}):
        rng = f"orbits_{start:04d}_to_{start + 99:04d}"
        for o, v in sorted(set(re.findall(r"fbidr_(\d+)_v(\d)", curl(f"{FBIDR}/{rng}/")))):
            if first <= int(o) <= last:
                out[int(o)] = f"{FBIDR}/{rng}/fbidr_{o}_v{v}/fbidr_{o}_v{v}"    # highest version wins
    return out


def label(o, base):
    path = os.path.join(DIR, f"label_{o}.xml")
    if not os.path.exists(path):
        open(path, "w").write(curl(base + "_eq.xml"))
    x = open(path).read()
    g = lambda pat: re.search(pat, x).group(1)
    return dict(lon0=float(g(r"projection_origin_lon>([-\d.]+)<")), phase=g(r"mission_phase_name>([^<]+)<"),
                look=g(r"radar_look_direction>([^<]+)<"), date=g(r"start_date_time>([\d-]+)T"))


def linemeta(o, base):
    path = os.path.join(DIR, f"lm_{o}.npy")
    if not os.path.exists(path):
        txt = curl(base + "_eq_linemeta.csv")
        np.save(path, np.loadtxt(txt.splitlines()[1:], delimiter=",", dtype=np.int64))
    return np.load(path)


def lines(o, base, l0, l1):
    path = os.path.join(DIR, f"img_{o}_{l0}_{l1}.npy")
    if not os.path.exists(path):
        raw = curl(base + "_eq_data.img", "-r", f"{l0 * 512}-{l1 * 512 - 1}", binary=True)
        np.save(path, np.frombuffer(raw, np.uint8).reshape(-1, 512))
    return np.load(path)


def highpass(a):
    """Remove the running mean along each row; NaN stays NaN."""
    ok = np.isfinite(a)
    num = ndimage.uniform_filter1d(np.where(ok, a, 0.0), HP, axis=-1)
    den = ndimage.uniform_filter1d(ok.astype(float), HP, axis=-1)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(ok & (den > 0.7), a - num / den, np.nan)


def corr(a, b):
    ok = np.isfinite(a) & np.isfinite(b)
    if ok.sum() < MIN_PIX:
        return np.nan
    x, y = a[ok] - a[ok].mean(), b[ok] - b[ok].mean()
    d = np.sqrt((x * x).sum() * (y * y).sum())
    return float((x * y).sum() / d) if d > 0 else np.nan


class Strip:
    """One F-BIDR orbit, sampled (nearest pixel) at the mosaic's pixel centres."""

    def __init__(self, o, base, lon0, lat2, lon):
        lm = linemeta(o, base)
        fy, fx = lm[:, 4], lm[:, 5]
        want = R_FB * np.radians(lat2) / 75.0                       # (rows, 2) line offsets wanted
        order = np.argsort(fy)
        pos = np.clip(np.searchsorted(fy[order], np.round(want)), 0, fy.size - 1)
        line = order[pos]                                           # nearest F-BIDR line per mosaic row
        self.inside = np.abs(fy[line] - want) < 1.0
        if not self.inside.any():
            self.img = None
            return
        self.l0 = max(int(line[self.inside].min()) - 40, 0)
        self.l1 = min(int(line[self.inside].max()) + 41, fy.size)
        self.img = lines(o, base, self.l0, self.l1).astype(np.float32)
        self.img[(self.img == 0) | (self.img >= 252)] = np.nan
        self.line = line - self.l0
        self.fxl = fx[line]
        self.coslat = np.cos(np.radians(lat2))
        self.dlon = np.radians(lon - lon0)

    def sample(self, dy=0, dx=0, rs=slice(None), cs=slice(None)):
        """Strip values at the mosaic pixels of rows rs, columns cs, shifted by (dy lines, dx columns)."""
        col = R_FB * self.coslat[rs, :, None] * self.dlon[None, None, cs] / 75.0 - self.fxl[rs, :, None]
        c = np.round(col).astype(int) + dx
        r = np.broadcast_to((self.line[rs] + dy)[:, :, None], c.shape)
        ok = self.inside[rs, :, None] & (c >= 0) & (c < 512) & (r >= 0) & (r < self.img.shape[0])
        out = np.full(c.shape, np.nan, np.float32)
        out[ok] = self.img[r[ok], c[ok]]
        return out


def main():
    os.makedirs(DIR, exist_ok=True)
    c1, rlat, rlon = load_pairs("LeftLook")                          # (rows, 2, cols) raw mosaic DN
    mos = c1.astype(np.float32)
    mos[(c1 == 0) | (c1 >= 252)] = np.nan
    mos_hp = highpass(mos)
    lat2 = np.stack([rlat, rlat - np.degrees(75.0 / s4a.R)], 1)      # the pair = this row and the one below

    if "--orbits" in sys.argv:
        i = sys.argv.index("--orbits")
        first, last = int(sys.argv[i + 1]), int(sys.argv[i + 2])
    else:                       # Cycle 1 ground track moves ~0.201 deg east per orbit (project notes)
        mid = 1266 + (s4a.LON0 - 150.8) / 0.201
        mid = mid - 1789 if mid > 1789 + 370 else mid
        first, last = int(mid) - 45, int(mid) + 45
    bases = orbit_bases(max(first, 376), last)
    print(f"{s4a.NAME}: checking F-BIDR orbits {first}-{last} ({len(bases)} on PDS)")

    nr, nc = mos.shape[0] // TILE_R, mos.shape[2] // TILE_C
    best = np.full((nr, nc), np.nan)
    best_o = np.zeros((nr, nc), int)
    null = np.full((nr, nc), np.nan)
    has = np.array([[np.isfinite(t).sum() >= MIN_PIX for j in range(nc)
                     for t in [mos_hp[i * TILE_R:(i + 1) * TILE_R, :, j * TILE_C:(j + 1) * TILE_C]]]
                    for i in range(nr)])
    info = {}
    dlon_box = np.degrees(s4a.BOX_KM * 1000 / s4a.R) / np.cos(np.radians(s4a.LAT0))
    for o, base in bases.items():
        lb = label(o, base)
        if abs((lb["lon0"] - s4a.LON0 + 180) % 360 - 180) > dlon_box + 12:       # the strip can sit several degrees from its projection origin
            continue
        st = Strip(o, base, lb["lon0"], lat2, rlon)
        if st.img is None:
            continue
        s0 = st.sample()
        cover = np.isfinite(s0) & np.isfinite(mos_hp)
        if cover.sum() < 5000:
            continue
        # register: best whole-pixel shift on a subsample of covered rows
        rows = np.flatnonzero(cover.any((1, 2)))[::4]
        sub = lambda a: a[rows]
        scores = {(dy, dx): corr(sub(mos_hp), highpass(sub(st.sample(dy, dx))))
                  for dy in range(-SEARCH, SEARCH + 1) for dx in range(-SEARCH, SEARCH + 1)}
        (dy, dx), r_all = max(scores.items(), key=lambda kv: -1 if np.isnan(kv[1]) else kv[1])
        info[o] = dict(lb, shift=(dy, dx), r=r_all, tiles=0)
        # per tile: the mosaic was built tile by tile, so allow a further +-LOCAL pixels locally.
        # The null gets the same freedom (best of the same shifts, displaced by NULL_SHIFT).
        ti, tj = np.nonzero(cover[:nr * TILE_R, :, :nc * TILE_C].reshape(nr, TILE_R, 2, nc, TILE_C)
                            .sum((1, 2, 4)) >= MIN_PIX)
        for i, j in zip(ti, tj):
            rs, cs = slice(i * TILE_R, (i + 1) * TILE_R), slice(j * TILE_C - HP, (j + 1) * TILE_C + HP)
            cs = slice(max(cs.start, 0), cs.stop)
            m = mos_hp[rs, :, cs]
            for off, store, who in ((0, best, best_o), (NULL_SHIFT, null, None)):
                r = np.nanmax([corr(m, highpass(st.sample(dy + a + off, dx + b + off, rs, cs)))
                               for a in range(-LOCAL, LOCAL + 1) for b in range(-LOCAL, LOCAL + 1)] + [-1.0])
                if r > -1 and not r <= store[i, j]:
                    store[i, j] = r
                    if who is not None:
                        who[i, j] = o
        print(f"  orbit {o}: {lb['phase']}, {lb['look']}-look, {lb['date']}, shift (lines, cols) = {dy:+d}, {dx:+d}, "
              f"whole-strip grain match r = {r_all:.2f}", flush=True)

    nv = null[np.isfinite(null)]
    thr = max(float(np.percentile(nv, 99.9)) * 2, 0.15) if nv.size else 0.15
    tested = has & np.isfinite(best)
    match = tested & (best > thr)
    for o in info:
        info[o]["tiles"] = int((match & (best_o == o)).sum())
    print(f"\nNull (same strips displaced {NULL_SHIFT} px, same search): median r = {np.median(nv):.3f}, 99.9th percentile "
          f"{np.percentile(nv, 99.9):.3f}. Match threshold r > {thr:.2f}.")
    print(f"Tiles with mosaic data: {has.sum()}; covered by a checked orbit: {tested.sum()}; "
          f"grain matches a checked orbit: {match.sum()} ({match.sum() / max(has.sum(), 1):.1%} of tiles with data)")
    print(f"Matched tiles: median r = {np.median(best[match]):.2f}")
    phases = sorted({(v["phase"], v["look"]) for v in info.values() if v["tiles"]})
    used = [o for o, v in info.items() if v["tiles"]]
    print(f"Matching orbits: {min(used)}-{max(used)}, {info[min(used)]['date']} to {info[max(used)]['date']}; "
          f"phase/look: {phases}")
    miss = has & ~match
    print(f"Unmatched tiles with data: {miss.sum()} "
          f"({(miss & ~tested).sum()} not covered by any checked orbit, {(miss & tested).sum()} covered but no match)")
    zone = np.array([[s4a.gc_km(rlat[min(i * TILE_R + TILE_R // 2, rlat.size - 1)],
                                rlon[j * TILE_C + TILE_C // 2]) <= s4a.ZONE_KM for j in range(nc)] for i in range(nr)])
    print(f"Inside the {s4a.ZONE_KM} km study zone: {(has & zone).sum()} tiles with data, "
          f"{(match & zone).sum()} matched, {(miss & zone).sum()} unmatched")
    np.savez_compressed(os.path.join(DIR, "result.npz"), best=best, best_o=best_o, null=null, has=has, thr=thr)

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ext = [rlon[0], rlon[nc * TILE_C - 1], rlat[nr * TILE_R - 1], rlat[0]]
    asp = 1 / np.cos(np.radians(s4a.LAT0))
    zx, zy = s4a.circle(s4a.ZONE_KM)
    fig, ax = plt.subplots(1, 3, figsize=(18, 6.2), layout="constrained")
    im = ax[0].imshow(np.where(has, best, np.nan), extent=ext, aspect=asp, cmap="viridis", vmin=0, vmax=1,
                      interpolation="nearest")
    fig.colorbar(im, ax=ax[0], shrink=0.8, label="grain match r")
    ax[0].set_title("Does the mosaic's speckle match a Cycle 1 orbit strip?\n(per 4.8 km tile; white = no mosaic data)")
    bo = np.where(match, best_o, np.nan).astype(float)
    im = ax[1].imshow(bo, extent=ext, aspect=asp, cmap="turbo", interpolation="nearest")
    fig.colorbar(im, ax=ax[1], shrink=0.8, label="orbit number")
    yy, xx = np.nonzero(miss)
    if yy.size:
        ax[1].plot(rlon[xx * TILE_C + TILE_C // 2], rlat[np.minimum(yy * TILE_R + TILE_R // 2, rlat.size - 1)],
                   "s", color="k", ms=2.5, label="has data, no match")
        ax[1].legend(loc="lower right", fontsize=8)
    ax[1].set_title("Which orbit each tile came from\n(black = mosaic data that matched no checked orbit)")
    for a in ax[:2]:
        a.plot(zx, zy, "w--", lw=1)
        a.set_xlim(ext[0], ext[1])
        a.set_ylim(ext[2], ext[3])
        a.set_xlabel("Longitude (°E)")
        a.set_ylabel("Latitude (°)")
    bins = np.linspace(-0.2, 1, 121)
    ax[2].hist(nv, bins, color="#999", label=f"null: strip shifted {NULL_SHIFT} px")
    ax[2].hist(best[tested], bins, color="#1b9e77", alpha=0.8, label="best orbit per tile")
    ax[2].axvline(thr, color="k", ls=":", lw=1)
    ax[2].set_yscale("log")
    ax[2].set_xlabel("grain match r")
    ax[2].set_ylabel("tiles (log)")
    ax[2].legend(fontsize=9)
    ax[2].set_title(f"{match.sum()} of {has.sum()} tiles with data\nmatch a "
                    f"{' / '.join(p for p, _ in phases)} strip", fontsize=10)
    fig.suptitle(f"{s4a.NAME} — source of the Left-Look mosaic (our 'Cycle 1' image): orbits {min(used)}–{max(used)}, "
                 f"{info[min(used)]['date']} to {info[max(used)]['date']}", fontsize=13)
    png = s4a.T.out("c1_source_check.png")
    fig.savefig(png, dpi=110)
    print("Saved", png)


if __name__ == "__main__":
    main()
