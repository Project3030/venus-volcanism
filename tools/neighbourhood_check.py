"""Strip score and neighbourhood score for every Step 4f candidate at one site, plus a null sample.
Rules: notes/session_2026-11-14_false_alarm_cluster.md
Run per site:  python3 tools/neighbourhood_check.py --target <slug>     (writes output/<slug>/neighbourhood.csv and _null.npy)
Then:          python3 tools/neighbourhood_check.py --summary"""
import csv, os, sys
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
SLUGS = ["sif", "niobe", "kunapipi", "toci", "ctrl_sif", "ctrl_niobe", "ctrl_kunapipi", "ctrl_toci"]
PUBLISHED = {("sif", 1), ("sif", 2), ("niobe", 3), ("niobe", 4)}
in_cluster = lambda la, lo: 77.2 <= lo <= 77.8 and -34.3 <= la <= -33.7

def site():
    import screener4a_fullres as s4a
    slug = sys.argv[sys.argv.index("--target")+1]
    z, tf, cm = s4a.load_dem(); slope, ew, zs, lat, lon = s4a.slope_maps(z, tf, cm)
    st = np.load(os.path.join(s4a.CACHE, "surface_types.npz"))
    res, use, sig = st["residual"].astype(float), st["use"], float(st["sigma_3km"])
    px = tf.a/1000.0; H, W = res.shape
    val = np.where(use, res, np.nan)
    yy, xx = np.mgrid[-int(15/px)-1:int(15/px)+2, -int(15/px)-1:int(15/px)+2]; dist = np.hypot(yy, xx)*px
    ring = (dist >= 6) & (dist <= 15); ry, rx = yy[ring], xx[ring]
    def nb(r, c):                            # ring mean / sigma, or nan
        y, x = r+ry, c+rx; ok = (y >= 0) & (y < H) & (x >= 0) & (x < W)
        v = val[y[ok], x[ok]]; good = np.isfinite(v)
        return np.nan if good.sum() < 0.3*ring.sum() else v[good].mean()/sig
    hw = max(1, int(round(1.5/px)))
    def strip(r, c):                         # median in a 3 km column, 10-60 km N or S, in dB
        rows = np.r_[max(0, r-int(60/px)):max(0, r-int(10/px)), min(H, r+int(10/px)):min(H, r+int(60/px))]
        v = val[rows][:, max(0, c-hw):c+hw+1]; v = v[np.isfinite(v)]
        return np.nan if v.size < 50 else float(np.median(v))
    step = max(1, int(round(3/px)))
    null = np.array([(nb(r, c), strip(r, c)) for r in range(0, H, step) for c in range(0, W, step) if use[r, c]])
    np.save(s4a.T.out("neighbourhood_null.npy"), null)
    rows = []
    for c_ in csv.DictReader(open(s4a.T.out("screener4f_candidates.csv"))):
        la, lo = float(c_["lat"]), float(c_["lon_east"]); s = 1 if c_["sign"].startswith("bright") else -1
        j = np.nanargmin((lat-la)**2 + ((lon-lo)*np.cos(np.radians(la)))**2); r, c = np.unravel_index(j, lat.shape)
        rows.append(dict(site=slug, rank=c_["rank"], sign=s, lat=la, lon_east=lo, peak_sigma=c_["peak_sigma"], verdict=c_["verdict"],
                         N=round(s*nb(r, c), 3), strip_db=round(s*strip(r, c), 3)))
    with open(s4a.T.out("neighbourhood.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print(f"{slug}: pixel {px*1000:.0f} m, sigma {sig:.2f} dB, {len(rows)} candidates, {len(null)} null points")

def summary():
    cands, nullN, nullS = [], [], []
    for s in SLUGS:
        cands += list(csv.DictReader(open(f"{ROOT}/output/{s}/neighbourhood.csv")))
        n = np.load(f"{ROOT}/output/{s}/neighbourhood_null.npy"); nullN.append(n[:, 0]); nullS.append(n[:, 1])
    nullN = np.concatenate(nullN); nullN = nullN[np.isfinite(nullN)]; nullN = np.r_[nullN, -nullN]
    T = np.percentile(nullN, 95)
    for c in cands:
        c["N"] = float(c["N"]); c["strip_db"] = float(c["strip_db"]); c["ctrl"] = c["site"].startswith("ctrl")
        c["surv"] = c["verdict"] == "SURVIVES"; c["cluster"] = c["site"] == "ctrl_kunapipi" and in_cluster(float(c["lat"]), float(c["lon_east"]))
    cs = [c for c in cands if c["ctrl"] and c["surv"]]
    print(f"Control survivors: {len(cs)}; in the cluster: {sum(c['cluster'] for c in cs)}; outside ctrl_kunapipi: {sum(c['site'] != 'ctrl_kunapipi' for c in cs)}")
    print("\nTEST A - strip hunch")
    sK = np.load(f"{ROOT}/output/ctrl_kunapipi/neighbourhood_null.npy")[:, 1]; sK = sK[np.isfinite(sK)]; sK = np.r_[sK, -sK]
    tA = np.percentile(sK, 95); cl = [c for c in cs if c["cluster"]]
    nA = sum(np.isfinite(c["strip_db"]) and c["strip_db"] > tA for c in cl)
    print(f"  null 95th percentile at ctrl_kunapipi: {tA:+.2f} dB; cluster strip scores: " + ", ".join(f"{c['strip_db']:+.2f}" for c in cl))
    print(f"  {nA} of {len(cl)} cluster survivors exceed it (rule: >= 6) -> hunch {'SUPPORTED' if nA >= 6 else 'REJECTED'}")
    print("\nTEST B - neighbourhood")
    v = np.array([c["N"] for c in cs]); ok = np.isfinite(v)
    sub = np.random.default_rng(0).choice(nullN, 20000)
    auc = float(np.mean([(sub < x).mean() + 0.5*(sub == x).mean() for x in v[ok]]))
    flagged = [c for c in cs if np.isfinite(c["N"]) and c["N"] > T]
    out_k = [c for c in cs if c["site"] != "ctrl_kunapipi"]; fl_out = [c for c in flagged if c["site"] != "ctrl_kunapipi"]
    print(f"  threshold T = {T:.2f} sigma (flags {100*(nullN > T).mean():.0f}% of random placements); null points {len(nullN)//2}")
    print(f"  1. AUC control survivors vs null: {auc:.2f} (rule >= 0.75); can't judge: {int((~ok).sum())}")
    print(f"  2. flags {len(flagged)} of {len(cs)} control survivors (rule >= 11)")
    print(f"  3. flags {len(fl_out)} of {len(out_k)} outside ctrl_kunapipi (rule >= 2)")
    passed = auc >= 0.75 and len(flagged) >= 11 and len(fl_out) >= 2
    print(f"  => Test B {'PASSES' if passed else 'FAILS'}")
    print("  control survivors, N (sigma): " + ", ".join(f"{c['site'][5:]}#{c['rank']}:{c['N']:+.1f}" for c in cs))
    print("  published patches: " + ", ".join(f"{c['site']}#{c['rank']}: N {c['N']:+.2f} ({'flagged' if c['N'] > T else 'kept'}), strip {c['strip_db']:+.2f} dB"
                                               for c in cands if (c["site"], int(c["rank"])) in PUBLISHED))
    ss = [c for c in cands if not c["ctrl"] and c["surv"]]
    print(f"  study-site survivors flagged: {sum(np.isfinite(c['N']) and c['N'] > T for c in ss)} of {len(ss)}")

    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(10, 4.6))
    ax.hist(nullN, bins=80, density=True, color="#c9d1d9", label="random placements (what a fake would score)")
    grp = [("control survivors in the cluster", [c for c in cs if c["cluster"]], "#1b6ca8", 0.30),
           ("other control survivors", [c for c in cs if not c["cluster"]], "#5aa9e6", 0.22),
           ("published patches (Sif, Niobe)", [c for c in cands if (c["site"], int(c["rank"])) in PUBLISHED], "#d95f02", 0.14)]
    top = ax.get_ylim()[1]
    for lab, g, col, h in grp:
        ax.plot([c["N"] for c in g if np.isfinite(c["N"])], [top*h]*sum(np.isfinite(c["N"]) for c in g), "o", color=col, ms=8, mec="white", mew=1, label=lab)
    ax.axvline(T, color="#444", ls="--", lw=1.2); ax.text(T, top*0.95, " flag threshold", fontsize=9, va="top")
    ax.set_xlabel("neighbourhood score N: same-sign brightness change 6–15 km around the patch (in noise units)")
    ax.set_ylabel("share of random placements"); ax.set_yticks([]); ax.spines[["top", "right", "left"]].set_visible(False)
    ax.legend(frameon=False, fontsize=9, loc="upper left"); ax.set_title("Do false alarms sit inside larger same-sign regions?", fontsize=11)
    fig.tight_layout(); fig.savefig(f"{ROOT}/output/neighbourhood_check.png", dpi=110)
    print("\nSaved output/neighbourhood_check.png")

if __name__ == "__main__":
    summary() if "--summary" in sys.argv else site()
