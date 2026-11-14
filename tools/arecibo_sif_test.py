"""Arecibo before/after test at Sif Mons. Rules: notes/session_2026-11-14_arecibo_sif_test.md
Input: data/arecibo/sif_window.npz (Arecibo OCP windows), data/sif/ortho_c1_c3.npz (Magellan).
Run: python3 tools/arecibo_sif_test.py"""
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
T, S = 30, 14                                # tile size and search radius (px = km)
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
from scipy.interpolate import RBFInterpolator
def robust_fit(t):                           # smoothed thin-plate spline through the tile shifts (Run 2)
    keep = np.ones(len(t), bool); f = None
    for _ in range(4):
        f = RBFInterpolator(t[keep][:, :2], t[keep][:, 2:4], kernel="thin_plate_spline", smoothing=30.0*keep.sum()/100)
        res = np.hypot(*(t[:, 2:4]-f(t[:, :2])).T); keep = res < max(2.0, 2.5*np.median(res[keep]))
    return f
def predict(co, r, c):
    v = co(np.stack([np.asarray(r, float), np.asarray(c, float)], -1)); return v[:, 0], v[:, 1]
def align(ref, mov, name, valid=None):
    t = tile_shifts(ref, mov, valid); t = t[t[:, 4] > 0.15]
    idx = rng.permutation(len(t)); a, b = t[idx[::2]], t[idx[1::2]]
    co = robust_fit(a); pr, pc = predict(co, b[:, 0], b[:, 1])
    res = np.hypot(b[:, 2]-pr, b[:, 3]-pc)
    stats = dict(name=name, tiles=len(t), med_shift=float(np.median(np.hypot(t[:, 2], t[:, 3]))),
                 within1=float((res <= 1).mean()), within2=float((res <= 2).mean()), med_r=float(np.median(t[:, 4])))
    print(f"  {name}: {len(t)} tiles, median shift {stats['med_shift']:.1f} km, median match r {stats['med_r']:.2f}, "
          f"held-out within 1 km {100*stats['within1']:.0f}%, within 2 km {100*stats['within2']:.0f}%")
    return robust_fit(t), stats
def warp(img, co):
    pr, pc = predict(co, rr.ravel(), cc.ravel())
    return ndi.map_coordinates(img, [rr.ravel()+pr, cc.ravel()+pc], order=1, mode="nearest").reshape(N, N)

print("Alignment (rule: >= 90% of held-out tiles within 2 km for 1988, 2015 and 2017-to-Magellan)")
AL, stats = {2017: P[2017]}, []
for y in YEARS:
    if y == 2017: continue
    co, st = align(P[2017], P[y], f"{y} -> 2017"); AL[y] = warp(P[y], co); stats.append(st)
co_m, st_m = align(MAG, P[2017], "2017 -> Magellan C1", valid=np.isfinite(MAG)); stats.append(st_m)
AL = {y: warp(AL[y], co_m) for y in YEARS}   # everything now on the Magellan-tied grid
need = [s for s in stats if s["name"].startswith(("1988", "2015", "2017"))]
OKY = {int(s["name"][:4]): s["within2"] >= 0.90 for s in stats if not s["name"].startswith("2017")}
VALID = all(s["within2"] >= 0.90 for s in need)
print("  => alignment", "VALID" if VALID else "NOT VALID by the pre-set rule")

# ---------- statistic ----------
BL = {y: ndi.gaussian_filter(AL[y], 1.0) for y in YEARS}
def masks(r, c, rad, W):
    r0, c0 = int(round(r))-W, int(round(c))-W
    y, x = np.mgrid[r0:r0+2*W+1, c0:c0+2*W+1]; dist = np.hypot(y-r, x-c)
    return (slice(r0, r0+2*W+1), slice(c0, c0+2*W+1)), dist <= rad, (dist >= rad+2) & (dist <= rad+8)
def S_stat(img, w, disk, ring): return 10*np.log10(img[w][disk].mean()/img[w][ring].mean())
db17 = 10*np.log10(np.maximum(BL[2017], 1e-6))
bg17 = ndi.zoom(ndi.median_filter(db17[::4, ::4], 25), 4, order=1)[:N, :N]
AFTER = [2012, 2015, 2017, 2020]
rows, results = [], {}
fig, ax = plt.subplots(2, 2, figsize=(13, 9.5))
for pi, (pn, (plat, plon, area, amp)) in enumerate(PATCH.items()):
    rad = math.sqrt(area/math.pi); W = int(rad+10)
    pr, pc = box_rc(plat, plon)
    def measure(r, c, fake=None):
        w, disk, ring = masks(r, c, rad, W)
        s = {y: S_stat(BL[y], w, disk, ring) for y in YEARS}
        ringdb = 10*np.log10(BL[2017][w][ring].mean()) - bg17[int(round(r)), int(round(c))]
        extra = None
        if fake is not None:                 # blur(P*(1+(g-1)M)) = blur(P) + (g-1)*blur(P*M)
            extra = {y: ndi.gaussian_filter(AL[y][w]*disk, 1.0) for y in (2015, 2017)}
        return s, ringdb, (w, disk, ring, extra)
    sp, ring_p, _ = measure(pr, pc)
    ctr = []
    for r in range(W+2, N-W-2, 6):
        for c in range(W+2, N-W-2, 6):
            if math.hypot(r-HALF, c-HALF) > 150: continue
            if min(math.hypot(r-box_rc(a, b)[0], c-box_rc(a, b)[1]) for a, b, _, _ in PATCH.values()) < 15: continue
            ctr.append((r, c))
    C = [measure(r, c, fake=True) for r, c in ctr]
    ringc = np.array([x[1] for x in C]); matched = np.abs(ringc-ring_p) <= 2
    use = matched if matched.sum() >= 200 else np.ones(len(C), bool)
    dS = lambda s, ys: np.mean([s[y] for y in ys]) - s[1988]
    null = np.array([dS(x[0], (2015, 2017)) for x in C])[use]
    thr = np.percentile(null, 99); sig = 1.4826*np.median(np.abs(null-np.median(null)))
    val = dS(sp, (2015, 2017))
    print(f"\n{pn}: disk radius {rad:.2f} km; controls {len(C)}, matched {int(matched.sum())}, used {int(use.sum())}")
    print(f"  control dS (2015+2017 vs 1988): median {np.median(null):+.2f} dB, robust sigma {sig:.2f} dB, 99th pct {thr:+.2f} dB")
    print(f"  patch S by year (disk minus ring, dB): " + ", ".join(f"{y}: {sp[y]:+.2f}" for y in YEARS))
    print(f"  patch dS primary = {val:+.2f} dB  (threshold {thr:+.2f}) -> {'ABOVE' if val > thr else 'below'} threshold; "
          f"percentile among controls {100*(null < val).mean():.0f}")
    sec = {}
    for y in AFTER:
        ny = np.array([dS(x[0], (y,)) for x in C])[use]; sec[y] = (dS(sp, (y,)), np.percentile(ny, 99), 100*(ny < dS(sp, (y,))).mean())
        if not OKY.get(y, True) and y in (2012, 2020): print(f"  secondary {y}: alignment failed the rule, value not used"); 
        print(f"  secondary {y} vs 1988: patch {sec[y][0]:+.2f} dB, threshold {sec[y][1]:+.2f}, percentile {sec[y][2]:.0f}")
    amps = sorted({1, 1.5, 2, 3, 4, amp, amp/2}); det = {}
    for A in amps:
        g = 10**(A/10); f = []
        for (s, _, (w, disk, ring, extra)), u in zip(C, use):
            if not u: continue
            sa = [10*np.log10((BL[y][w]+(g-1)*extra[y])[disk].mean()/(BL[y][w]+(g-1)*extra[y])[ring].mean()) for y in (2015, 2017)]
            f.append(np.mean(sa)-s[1988])
        det[A] = float((np.array(f) > thr).mean())
    print("  fakes detected: " + ", ".join(f"{A:g} dB: {100*v:.0f}%" for A, v in det.items()))
    sens = det[amp] >= 0.80
    verdict = ("Arecibo cannot say (not sensitive)" if not sens else
               "consistent with a lasting brightening" if val > thr else "no lasting brightening of Magellan size")
    if not VALID: verdict = "INVALID (alignment rule failed); would read: " + verdict
    print(f"  sensitive at Magellan peak ({amp} dB)? {'yes' if sens else 'no'} ({100*det[amp]:.0f}%)  => {verdict}")
    results[pn] = dict(val=val, thr=thr, sig=sig, det=det, verdict=verdict)
    for A, v in det.items(): rows.append([pn, "fake", A, f"{v:.3f}", "", ""])
    rows.append([pn, "patch_primary", "", "", f"{val:.3f}", f"{thr:.3f}"])
    for y in AFTER: rows.append([pn, f"patch_{y}", "", "", f"{sec[y][0]:.3f}", f"{sec[y][1]:.3f}"])
    a0 = ax[0, pi]; a0.hist(null, bins=40, color="#9aa5b1")
    a0.axvline(thr, color="#444", ls="--", lw=1.5); a0.text(thr, a0.get_ylim()[1]*0.95, " 99% of controls", va="top", fontsize=9)
    a0.axvline(val, color="#d95f02", lw=2.5); a0.text(val, a0.get_ylim()[1]*0.8, f" {pn}: {val:+.2f} dB", color="#333", va="top", fontsize=10)
    a0.set_title(f"{pn} ({area} km²): change in patch contrast, 1988 → 2015/2017", fontsize=11)
    a0.set_xlabel("contrast change (dB); positive = brighter after"); a0.set_ylabel("number of control disks")
    a1 = ax[1, pi]; xs = list(det); a1.plot(xs, [100*det[x] for x in xs], "-o", color="#1b6ca8", lw=2, ms=6)
    a1.axhline(80, color="#444", ls="--", lw=1); a1.text(xs[0], 82, "80% rule", fontsize=9)
    a1.axvline(amp, color="#d95f02", lw=1.5); a1.text(amp, 5, f" Magellan peak {amp} dB", fontsize=9)
    a1.set_ylim(0, 100); a1.set_xlabel("brightening of the fake patch (dB)"); a1.set_ylabel("fakes found (%)")
    a1.set_title(f"{pn}: how big a change could Arecibo see?", fontsize=11)
    for a_ in (a0, a1): a_.spines[["top", "right"]].set_visible(False)
fig.suptitle("Arecibo before/after test at Sif Mons" + ("" if VALID else "  [alignment rule FAILED]"), fontsize=13)
fig.tight_layout(); os.makedirs(f"{ROOT}/output/sif", exist_ok=True); fig.savefig(f"{ROOT}/output/sif/arecibo_test.png", dpi=110)
with open(f"{ROOT}/output/sif/arecibo_test.csv", "w", newline="") as f:
    w_ = csv.writer(f); w_.writerow(["patch", "kind", "fake_amp_db", "detect_rate", "dS_db", "threshold_db"]); w_.writerows(rows)
    for s in stats: w_.writerow(["align", s["name"], "", f"{s['within2']:.3f}", f"{s['med_shift']:.2f}", s["tiles"]])

# chips: every year at the patches, on the aligned grid
fig, ax = plt.subplots(1, 6, figsize=(21, 4))
r, c = (int(round(v)) for v in box_rc(21.72, 351.263)); h = 30
imgs = [("Magellan C1 1990 (1 km)", MAG)] + [(f"Arecibo {y}", BL[y]) for y in YEARS]
for a_, (ttl, im) in zip(ax, imgs):
    ch = 10*np.log10(np.maximum(im[r-h:r+h, c-h:c+h], 1e-6)); a_.imshow(ch, cmap="gray", vmin=np.nanpercentile(ch, 2), vmax=np.nanpercentile(ch, 98), extent=[-h, h, -h, h])
    for pn, (plat, plon, area, _) in PATCH.items():
        qr, qc = box_rc(plat, plon); a_.add_patch(plt.Circle((qc-c, r-qr), math.sqrt(area/math.pi), fill=False, color="#d95f02", lw=1.3))
    a_.set_title(ttl, fontsize=11); a_.set_xlabel("km east")
ax[0].set_ylabel("km north")
fig.suptitle("Sif Mons published patches (orange circles: P1 north, P2 south) in every year, after alignment", fontsize=12)
fig.tight_layout(); fig.savefig(f"{ROOT}/output/sif/arecibo_test_chips.png", dpi=110)
print("\nSaved output/sif/arecibo_test.png, arecibo_test_chips.png, arecibo_test.csv")
