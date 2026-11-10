"""
What does ordinary "brighter in C3" ground do in Cycle 2?  (secondary test in
notes/session_2026-11-10_cycle2_control.md)

For 3 km blocks with C1, C2 and C3 data: D31 = C3 - C1 and D21 = C2 - C1 (dB, each minus its zone median).
Blocks where D31 is more than 2 robust sigma above zero are "bright in C3". For them we report the median of
f = D21 / D31 (0 = C2 looks like C1, 1 = C2 looks like C3), and for all blocks the slope of D21 against D31.

Run: python3 tools/cycle2_blocks.py <slug> [--exclude lat,lon,km ...]
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
BLOCK_ROWS, R_KM = 10, 6051.8          # 10 rows x 300 m = 3 km


def run(slug, excl=()):
    d = np.load(os.path.join(HERE, "data", slug, "ortho_c1_c3.npz"))
    c2 = np.load(os.path.join(HERE, "data", slug, "c2", "c2_alignment_v3.npz"))["c2db"].astype(np.float32)
    lat, lon = d["lat"], d["lon"]
    db = lambda dn: np.where((dn > 0) & (dn < 252), (dn - 1) / 5 - 20, np.nan)
    c1, c3 = db(d["c1"].astype(np.float32)), db(d["c3"].astype(np.float32))
    bc = int(round(3000 / (75 * np.cos(np.radians(np.mean(lat))))))      # columns per 3 km
    nr, nc = c1.shape[0] // BLOCK_ROWS, c1.shape[1] // bc

    def blocks(a):
        p = 10 ** (a[:nr * BLOCK_ROWS, :nc * bc] / 10)
        p = p.reshape(nr, BLOCK_ROWS, nc, bc)
        n = np.isfinite(p).sum((1, 3))
        with np.errstate(invalid="ignore"):
            m = np.nanmean(p, (1, 3))
        return np.where(n >= 0.8 * BLOCK_ROWS * bc, 10 * np.log10(m), np.nan)
    B1, B2, B3 = blocks(c1), blocks(c2), blocks(c3)
    blat = lat[:nr * BLOCK_ROWS].reshape(nr, -1).mean(1)
    blon = lon[:nc * bc].reshape(nc, -1).mean(1)
    LA, LO = np.meshgrid(blat, blon, indexing="ij")
    ok = np.isfinite(B1) & np.isfinite(B2) & np.isfinite(B3)
    for la, lo, km in excl:
        dist = R_KM * np.hypot(np.radians(LA - la), np.radians(LO - lo) * np.cos(np.radians(la)))
        ok &= dist > km
    D31 = (B3 - B1)[ok]; D31 -= np.median(D31)
    D21 = (B2 - B1)[ok]; D21 -= np.median(D21)
    s = 1.4826 * np.median(np.abs(D31))
    bright = D31 > 2 * s
    f = D21[bright] / D31[bright]
    slope = np.polyfit(D31, D21, 1)[0]
    q = np.percentile(f, [25, 50, 75])
    print(f"{slug}: {ok.sum()} blocks, sigma(C3-C1) {s:.2f} dB; {bright.sum()} bright-in-C3 blocks: "
          f"median f = {q[1]:.2f} (middle half {q[0]:.2f} to {q[2]:.2f}); "
          f"share with f < 0.3: {np.mean(f < 0.3):.0%}; slope D21 on D31 (all blocks) {slope:.2f}")
    return f


if __name__ == "__main__":
    a = sys.argv[1:]
    slug, ex = a[0], []
    if "--exclude" in a:
        for t in a[a.index("--exclude") + 1:]:
            ex.append(tuple(float(v) for v in t.split(",")))
    run(slug, ex)
