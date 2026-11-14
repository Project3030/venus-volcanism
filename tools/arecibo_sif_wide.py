"""Arecibo before/after test at Sif Mons, wide-disk version. Rules: notes/session_2026-11-14_arecibo_sif_wide.md
Input: data/arecibo/sif_window.npz (Arecibo OCP windows), data/sif/ortho_c1_c3.npz (Magellan).
Run: python3 tools/arecibo_sif_wide.py"""
import numpy as np, math, csv, os
from scipy import ndimage as ndi
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = 6051.0
YEARS = [1988, 2012, 2015, 2017, 2020]
PATCH = {"P1": (21.759, 351.269, 14.4, 2.8), "P2": (21.679, 351.257, 27.0, 2.35)}
CEN = (21.72, 351.263); HALF = 230          # box half-size, km (= pixels)
rng = np.random.default_rng(0)

d = np.load(f"{ROOT}/data/arecibo/sif_window.npz")
ROW0, COL0 = int(d["row0"]), int(d["col0"])
def rc(lat, lon):                            # Arecibo map row/col (float) in the window
    dl = ((lon - 335 + 180) % 360) - 180
    return ((9359753.174 - R*1000*math.radians(lat))/1000 - ROW0,
            (R*1000*math.radians(dl)*math.cos(math.radians(lat)) + 1e7)/1000 - COL0)
r_c, c_c = (int(round(v)) for v in rc(*CEN))
sl = (slice(r_c-HALF, r_c+HALF), slice(c_c-HALF, c_c+HALF))
P = {y: d[f"ocp_{y}"][sl].astype(float) for y in YEARS}
N = 2*HALF
def box_rc(lat, lon):
    r, c = rc(lat, lon); return r-(r_c-HALF), c-(c_c-HALF)
def latlon(r, c):                            # box pixel -> lat, lon
    lat = math.degrees((9359753.174 - (r + r_c-HALF + ROW0)*1000)/(R*1000))
    lon = 335 + math.degrees(((c + c_c-HALF + COL0)*1000 - 1e7)/(R*1000*math.cos(math.radians(lat))))
    return lat, lon

# ---------- Magellan C1 on the Arecibo grid ----------
m = np.load(f"{ROOT}/data/sif/ortho_c1_c3.npz")
c1 = m["c1"].astype(np.float32); bad = ~np.isfinite(c1) | (c1 <= 0)
pw = np.where(bad, 0, 10**(((c1-1)/5-20)/10)); wt = (~bad).astype(np.float32)
k = (3, 13)                                  # ~1 km box: rows 300 m, cols 75 m
pw = ndi.uniform_filter(pw, k); wt = ndi.uniform_filter(wt, k)
mlat, mlon = m["lat"], m["lon"]
rr, cc = np.mgrid[0:N, 0:N]
LAT = np.degrees((9359753.174 - (rr + r_c-HALF + ROW0)*1000)/(R*1000))
LON = 335 + np.degrees(((cc + c_c-HALF + COL0)*1000 - 1e7)/(R*1000*np.cos(np.radians(LAT))))
fi = np.interp(LAT, mlat[::-1], np.arange(len(mlat))[::-1]) if mlat[0] > mlat[-1] else np.interp(LAT, mlat, np.arange(len(mlat)))
fj = np.interp(LON % 360, mlon % 360, np.arange(len(mlon)))
inside = (LAT >= mlat.min()) & (LAT <= mlat.max()) & (LON % 360 >= (mlon % 360).min()) & (LON % 360 <= (mlon % 360).max())
MAG = ndi.map_coordinates(pw, [fi, fj], order=1); MW = ndi.map_coordinates(wt, [fi, fj], order=1)
MAG = np.where(inside & (MW > 0.8), MAG/np.maximum(MW, 1e-6), np.nan)

# ---------- alignment ----------
def hp(img):                                 # high-passed dB image for matching
    db = 10*np.log10(np.maximum(ndi.gaussian_filter(np.nan_to_num(img, nan=np.nanmedian(img)), 1.5), 1e-6))
    return db - ndi.gaussian_filter(db, 30)
T, S = 40, 14                                # tile size and search radius (px = km)
def tile_shifts(ref, mov, valid=None):
    """For each tile of ref, the (dr, dc) such that mov[r+dr, c+dc] best matches ref[r, c]."""
    a, b = hp(ref), hp(mov); out = []
    for r0 in range(S, N-T-S, T):
        for c0 in range(S, N-T-S, T):
            if valid is not None and valid[r0:r0+T, c0:c0+T].mean() < 0.9: continue
            ta = a[r0:r0+T, c0:c0+T]; ta = ta - ta.mean()
            best = np.full((2*S+1, 2*S+1), -2.0)
            for dr in range(-S, S+1):
                for dc in range(-S, S+1):
                    tb = b[r0+dr:r0+dr+T, c0+dc:c0+dc+T]; tb = tb - tb.mean()
                    best[dr+S, dc+S] = (ta*tb).sum()/math.sqrt((ta*ta).sum()*(tb*tb).sum() + 1e-12)
            i, j = np.unravel_index(best.argmax(), best.shape)
            def sub(v, k_):                    # parabolic sub-pixel peak
                if 0 < k_ < 2*S:
                    den = v[k_-1] - 2*v[k_] + v[k_+1]
                    return 0.5*(v[k_-1]-v[k_+1])/den if den < 0 else 0.0
                return 0.0
            out.append((r0+T/2, c0+T/2, i-S+sub(best[:, j], i), j-S+sub(best[i, :], j), best[i, j]))
    return np.array(out)
def design(r, c):                            # second-order polynomial in position
    x, y = (c-HALF)/HALF, (r-HALF)/HALF
    return np.stack([np.ones_like(x), x, y, x*x, x*y, y*y], -1)
def robust_fit(t):
    A = design(t[:, 0], t[:, 1]); w = np.ones(len(t)); co = None
    for _ in range(6):
        co = [np.linalg.lstsq(A*w[:, None], t[:, k_]*w, rcond=None)[0] for k_ in (2, 3)]
        res = np.hypot(t[:, 2]-A@co[0], t[:, 3]-A@co[1]); w = (res < max(2.0, 2.5*np.median(res))).astype(float)
    return co
def predict(co, r, c):
    A = design(np.asarray(r, float), np.asarray(c, float)); return A@co[0], A@co[1]
def align(ref, mov, name, valid=None):
    t = tile_shifts(ref, mov, valid); t = t[t[:, 4] > 0.15]
    idx = rng.permutation(len(t)); a, b = t[idx[::2]], t[idx[1::2]]
    co = robust_fit(a); pr, pc = predict(co, b[:, 0], b[:, 1])
    res = np.hypot(b[:, 2]-pr, b[:, 3]-pc)
    stats = dict(name=name, tiles=len(t), resvec=np.stack([b[:, 2]-pr, b[:, 3]-pc], 1), med_res=float(np.median(res)), med_shift=float(np.median(np.hypot(t[:, 2], t[:, 3]))),
                 within1=float((res <= 1).mean()), within2=float((res <= 2).mean()), med_r=float(np.median(t[:, 4])))
    print(f"  {name}: {len(t)} tiles, median shift {stats['med_shift']:.1f} km, median match r {stats['med_r']:.2f}, "
          f"held-out within 1 km {100*stats['within1']:.0f}%, within 2 km {100*stats['within2']:.0f}%")
    return robust_fit(t), stats
def warp(img, co):
    pr, pc = predict(co, rr.ravel(), cc.ravel())
    return ndi.map_coordinates(img, [rr.ravel()+pr, cc.ravel()+pc], order=1, mode="nearest").reshape(N, N)

print("Alignment (sanity floor: median held-out residual <= 3 km for 1988, 2015 and 2017-to-Magellan)")
AL, stats = {2017: P[2017]}, []
for y in YEARS:
    if y == 2017: continue
    co, st = align(P[2017], P[y], f"{y} -> 2017"); AL[y] = warp(P[y], co); stats.append(st)
co_m, st_m = align(MAG, P[2017], "2017 -> Magellan C1", valid=np.isfinite(MAG)); stats.append(st_m)
AL = {y: warp(AL[y], co_m) for y in YEARS}   # everything now on the Magellan-tied grid
need = [s for s in stats if s["name"].startswith(("1988", "2015", "2017"))]
for s in need: print(f"  {s['name']}: median held-out residual {s['med_res']:.2f} km")
VALID = all(s["med_res"] <= 3.0 for s in need)
print("  => alignment", "passes the sanity floor" if VALID else "FAILS the sanity floor: test invalid")
RES_TIE = [s for s in stats if s["name"].startswith("2017")][0]["resvec"]
RES_15 = [s for s in stats if s["name"].startswith("2015")][0]["resvec"]

# ---------- statistic ----------
BL = {y: ndi.gaussian_filter(AL[y], 1.0) for y in (1988, 2015, 2017)}
RAD, W = 6.0, 24
DC = (21.721, 351.264)                       # published mask centroid
r_d, c_d = box_rc(*DC)
SUB = [(box_rc(la, lo)[0]-r_d, box_rc(la, lo)[1]-c_d, math.sqrt(ar/math.pi), amp) for la, lo, ar, amp in PATCH.values()]
def window(r, c):
    r0, c0 = int(round(r))-W, int(round(c))-W
    y, x = np.mgrid[r0:r0+2*W+1, c0:c0+2*W+1]; dist = np.hypot(y-r, x-c)
    return (slice(r0, r0+2*W+1), slice(c0, c0+2*W+1)), y, x, dist <= RAD, (dist >= RAD+2) & (dist <= RAD+8)
def S_of(img, disk, ring): return 10*np.log10(img[disk].mean()/img[ring].mean())
db17 = 10*np.log10(np.maximum(BL[2017], 1e-6))
bg17 = ndi.zoom(ndi.median_filter(db17[::4, ::4], 25), 4, order=1)[:N, :N]
def measure(r, c):
    w, y, x, disk, ring = window(r, c)
    s = {yr: S_of(BL[yr][w], disk, ring) for yr in BL}
    return s, 10*np.log10(BL[2017][w][ring].mean()) - bg17[int(round(r)), int(round(c))]
dS = lambda s: 0.5*(s[2015]+s[2017]) - s[1988]
sp, ring_p = measure(r_d, c_d); val = dS(sp)
ctr = [(r, c) for r in range(W+8, N-W-8, 12) for c in range(W+8, N-W-8, 12)
       if math.hypot(r-HALF, c-HALF) <= 150 and math.hypot(r-r_d, c-c_d) >= 25]
C = [measure(r, c) for r, c in ctr]
ringc = np.array([x[1] for x in C]); matched = np.abs(ringc-ring_p) <= 2
use = matched if matched.sum() >= 200 else np.ones(len(C), bool)
null = np.array([dS(x[0]) for x in C])[use]
thr = np.percentile(null, 99); sig = 1.4826*np.median(np.abs(null-np.median(null)))
print(f"\nWide disk (radius {RAD:g} km at {DC[0]}N, {DC[1]}E)")
print(f"  controls {len(C)}, matched {int(matched.sum())}, used {int(use.sum())} ({'matched' if matched.sum() >= 200 else 'all'})")
print(f"  control dS: median {np.median(null):+.2f} dB, robust sigma {sig:.2f} dB, 99th percentile {thr:+.2f} dB")
print("  test disk S by year (dB): " + ", ".join(f"{y}: {sp[y]:+.2f}" for y in sp))
print(f"  test disk dS = {val:+.2f} dB (threshold {thr:+.2f}) -> {'ABOVE' if val > thr else 'below'}; percentile among controls {100*(null < val).mean():.0f}")

KS = [0.5, 0.75, 1.0, 1.5]; fk = {k: [] for k in KS}; fk0 = {k: [] for k in KS}
for (r, c), (s, _), u in zip(ctr, C, use):
    if not u: continue
    w, y, x, disk, ring = window(r, c)
    for draw in range(6):                    # draw 0 = perfectly placed (for comparison only), 1-5 = with placement error
        vt = RES_TIE[rng.integers(len(RES_TIE))] if draw else np.zeros(2)
        v15 = RES_15[rng.integers(len(RES_15))] if draw else np.zeros(2)
        for k in KS:
            sa = []
            for yr, v in ((2015, vt+v15), (2017, vt)):
                gain = np.ones(disk.shape)
                for dr, dc, rad, amp in SUB:
                    gain[np.hypot(y-(r+dr+v[0]), x-(c+dc+v[1])) <= rad] = 10**(k*amp/10)
                sa.append(S_of(ndi.gaussian_filter(AL[yr][w]*gain, 1.0), disk, ring))
            (fk if draw else fk0)[k].append(np.mean(sa) - s[1988])
det = {k: float((np.array(fk[k]) > thr).mean()) for k in KS}; det0 = {k: float((np.array(fk0[k]) > thr).mean()) for k in KS}
gainm = {k: float(np.median(np.array(fk[k]) - np.repeat(null, 5))) for k in KS}
print("  fakes found (with placement error): " + ", ".join(f"k={k:g}: {100*det[k]:.0f}%" for k in KS))
print("  fakes found (perfect placement):    " + ", ".join(f"k={k:g}: {100*det0[k]:.0f}%" for k in KS))
print("  median contrast added by a fake:    " + ", ".join(f"k={k:g}: {gainm[k]:+.2f} dB" for k in KS))
sens = det[1.0] >= 0.80
verdict = ("Arecibo cannot say (not sensitive)" if not sens else
           "consistent with a lasting brightening" if val > thr else "no lasting brightening of the Magellan size")
if not VALID: verdict = "INVALID (alignment sanity floor failed); would read: " + verdict
print(f"  sensitive (k=1 >= 80%)? {'yes' if sens else 'no'} ({100*det[1.0]:.0f}%); k=0.5 rate {100*det[0.5]:.0f}%")
print(f"  => VERDICT: {verdict}")

fig, ax = plt.subplots(1, 2, figsize=(13, 4.8))
a0 = ax[0]; a0.hist(null, bins=30, color="#9aa5b1")
top = a0.get_ylim()[1]
a0.axvline(thr, color="#444", ls="--", lw=1.5); a0.text(thr, top*0.97, " 99% of controls", va="top", fontsize=9)
a0.axvline(val, color="#d95f02", lw=2.5); a0.text(val, top*0.80, f" Sif site: {val:+.2f} dB", va="top", fontsize=10, color="#333")
a0.axvline(np.median(null)+gainm[1.0], color="#1b6ca8", lw=1.5, ls=":"); a0.text(np.median(null)+gainm[1.0], top*0.62, " typical full-size fake", va="top", fontsize=9, color="#333")
a0.set_xlabel("contrast change 1988 → 2015/2017 (dB); positive = brighter after"); a0.set_ylabel("number of control disks")
a0.set_title("6 km disk at the published Sif change vs control ground", fontsize=11)
a1 = ax[1]
a1.plot(KS, [100*det[k] for k in KS], "-o", color="#1b6ca8", lw=2, ms=6, label="with placement error")
a1.plot(KS, [100*det0[k] for k in KS], "--o", color="#7b8794", lw=1.5, ms=5, label="perfect placement")
a1.axhline(80, color="#444", ls="--", lw=1); a1.text(KS[0], 82, "80% rule", fontsize=9)
a1.set_ylim(0, 100); a1.set_xlabel("fake size (1 = the change as Magellan measured it)"); a1.set_ylabel("fakes found (%)")
a1.set_title("How often would Arecibo find it?", fontsize=11); a1.legend(frameon=False, loc="lower right")
for a_ in ax: a_.spines[["top", "right"]].set_visible(False)
fig.suptitle("Arecibo wide-disk test at Sif Mons" + ("" if VALID else "  [alignment floor FAILED]"), fontsize=13)
fig.tight_layout(); fig.savefig(f"{ROOT}/output/sif/arecibo_wide.png", dpi=110)
with open(f"{ROOT}/output/sif/arecibo_wide.csv", "w", newline="") as f:
    w_ = csv.writer(f); w_.writerow(["item", "value"])
    for a_, b_ in [("disk_dS_db", val), ("threshold_db", thr), ("control_sigma_db", sig), ("controls_used", int(use.sum())),
                   ("percentile", 100*(null < val).mean())] + [(f"detect_k{k:g}", det[k]) for k in KS] + \
                  [(f"detect_perfect_k{k:g}", det0[k]) for k in KS] + [(f"align_medres_{s['name']}", s["med_res"]) for s in stats]:
        w_.writerow([a_, f"{b_:.3f}" if isinstance(b_, float) else b_])
print("\nSaved output/sif/arecibo_wide.png and arecibo_wide.csv")
