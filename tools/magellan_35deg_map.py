"""Where did Magellan already view the ground at about the angle a new radar will use?

Input:  data/magellan_geom/geom_points.csv, orbit_labels.csv  (from tools/magellan_geometry_crawl.py)
        data/magellan_geom/usgs_venus_names.csv                (USGS Gazetteer of Planetary Nomenclature, Venus)
Output: output/magellan_35deg_map.png, output/magellan_35deg_targets.csv, output/magellan_coverage_by_cycle.csv
Run:    python3 tools/magellan_35deg_map.py [--angle 35] [--tol 3]

How: every geometry point says "orbit N, in cycle C, looking left/right, saw (lat, lon) at incidence i".
On a 1-degree grid, each cell takes, for each (cycle, look side), the incidence of the nearest point within
1.5 deg. Cells with no point nearby were not imaged in that cycle/side (as far as the MIDR tiles show).
Caveat: GEOM.TAB values are the mission's PREDICTED geometry (see its label), at boresight (swath centre)."""
import csv, math, os, re, sys
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm
from scipy.spatial import cKDTree

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.path.join(ROOT, "data", "magellan_geom")
ANGLE = float(sys.argv[sys.argv.index("--angle") + 1]) if "--angle" in sys.argv else 35.0
TOL = float(sys.argv[sys.argv.index("--tol") + 1]) if "--tol" in sys.argv else 3.0

VSAR_TARGETS = ["Maxwell Montes", "Alpha Regio", "Eistla Regio", "Sif Mons", "Gula Mons", "Manatum Tessera",
    "Ovda Regio", "Aphrodite Terra", "Artemis Corona", "Lada Terra", "Guinevere Planitia", "Bell Regio",
    "Tellus Tessera", "Niobe Planitia", "Dione Regio", "Beta Regio", "Thetis Regio", "Tepev Mons", "Stuart",
    "Adivar", "Comnena", "Barton", "Ushas Mons", "Fatua Corona", "Bathsheba", "Pavlova Corona",
    "Xi Wang-mu Tessera", "Aramaiti Corona", "Tilli-Hanum Planitia", "Haasttse-baad Tessera", "Maria Celeste",
    "Baltis Vallis", "Bereghinya Planitia", "Thouris Corona", "Navka Planitia"]   # VEXAG Nov 2025, slide 6

def cycle_of(orbit, phase):
    m = re.search(r"Cycle (\d)", phase or "")
    if m: return int(m.group(1))
    return 1 if orbit < 2209 else 2 if orbit < 4032 else 3 if orbit < 5747 else 4   # fallback by orbit number

def load():
    """Cycle and look side per geometry point.
    - Old (1991) tables store the orbit number in 3 characters, so orbits >= 1000 lose their thousands digit.
      Any orbit written with <= 3 digits is therefore from Cycle 1 or the very start of Cycle 2 (orbits up to
      2210), which were all left-looking (checked against the labels). Those points get cycle 1, look left.
    - 4-digit orbits: from the orbit's own F-BIDR label; if it has none, from the nearest labelled orbit within
      15 orbits (look direction changes in blocks of tens to hundreds of orbits); otherwise dropped."""
    lab = {int(r["orbit"]): r for r in csv.DictReader(open(os.path.join(G, "orbit_labels.csv"))) if r["look"]}
    known = np.array(sorted(lab))
    pts, dropped = [], 0
    for r in csv.DictReader(open(os.path.join(G, "geom_points.csv"))):
        o = int(r["orbit"])
        if o < 1000:
            c, look = 1, "l"
        else:
            L = lab.get(o)
            if L is None:
                j = known[np.argmin(np.abs(known - o))]
                L = lab[j] if abs(j - o) <= 15 else None
            if L is None: dropped += 1; continue
            c, look = cycle_of(o, L["phase"]), L["look"].strip().lower()[:1]
        pts.append((o, c, look, float(r["lat"]), float(r["lon_east"]) % 360, float(r["incidence"]), float(r["range_res_m"])))
    print(f"  points dropped (no label within 15 orbits): {dropped}")
    return pts

def xyz(lat, lon):
    la, lo = np.radians(lat), np.radians(lon)
    return np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], -1)

def grid(step=1.0):
    """Incidence (deg) and range resolution (m) on a regular grid for each (cycle, look side)."""
    pts = load()
    combos = sorted({(c, l) for _, c, l, *_ in pts if c in (1, 2, 3) and l in ("l", "r")})
    lat = np.arange(-90 + step / 2, 90, step); lon = np.arange(step / 2, 360, step)
    LA, LO = np.meshgrid(lat, lon, indexing="ij"); cell = xyz(LA.ravel(), LO.ravel())
    maxd = 2 * math.sin(math.radians(1.5) / 2)
    inc, res = {}, {}
    for cl in combos:
        P = [p for p in pts if (p[1], p[2]) == cl]
        tree = cKDTree(xyz(np.array([p[3] for p in P]), np.array([p[4] for p in P])))
        d, i = tree.query(cell, distance_upper_bound=maxd)
        ok = np.isfinite(d)
        a = np.full(len(cell), np.nan); a[ok] = np.array([p[5] for p in P])[i[ok]]; inc[cl] = a.reshape(LA.shape)
        b = np.full(len(cell), np.nan); b[ok] = np.array([p[6] for p in P])[i[ok]]; res[cl] = b.reshape(LA.shape)
    return pts, combos, lat, lon, LA, LO, inc, res


def main():
    pts, combos, lat, lon, LA, LO, inc, res = grid()
    w = np.cos(np.radians(LA))                                             # area weight
    name = lambda cl: f"Cycle {cl[0]} {'left' if cl[1] == 'l' else 'right'}-look"
    print(f"Geometry points {len(pts)}; cycle/look combinations: {', '.join(name(c) for c in combos)}")
    with open(os.path.join(ROOT, "output", "magellan_coverage_by_cycle.csv"), "w", newline="") as f:
        wr = csv.writer(f); wr.writerow(["cycle_look", "area_pct", f"area_pct_within_{TOL:g}deg_of_{ANGLE:g}", "inc_p10", "inc_p50", "inc_p90"])
        for cl in combos:
            a = inc[cl]; ok = np.isfinite(a); near = ok & (np.abs(a - ANGLE) <= TOL)
            row = [name(cl), 100 * w[ok].sum() / w.sum(), 100 * w[near].sum() / w.sum(), *np.nanpercentile(a, [10, 50, 90])]
            wr.writerow([row[0]] + [f"{x:.1f}" for x in row[1:]])
            print(f"  {row[0]:22s} covers {row[1]:5.1f}% of Venus; within ±{TOL:g}° of {ANGLE:g}°: {row[2]:5.1f}%; "
                  f"incidence 10/50/90%: {row[3]:.1f}/{row[4]:.1f}/{row[5]:.1f}°")
    stack = np.stack([np.abs(inc[c] - ANGLE) for c in combos]); stack = np.where(np.isfinite(stack), stack, 99)
    best = stack.min(0); which = stack.argmin(0)
    anyc = best < 99
    for t in (2, 3, 5):
        print(f"  some Magellan cycle within ±{t}° of {ANGLE:g}°: {100 * w[best <= t].sum() / w.sum():.1f}% of Venus")
    print(f"  imaged at all (any cycle/look): {100 * w[anyc].sum() / w.sum():.1f}%")

    # ---- targets
    names = {r["clean_name"].lower(): r for r in csv.DictReader(open(os.path.join(G, "usgs_venus_names.csv"), encoding="utf-8"))}
    names.update({r["name"].lower(): r for r in csv.DictReader(open(os.path.join(G, "usgs_venus_names.csv"), encoding="utf-8"))})
    targets = []
    for t in VSAR_TARGETS:
        r = names.get(t.lower())
        if r: targets.append((t, "VSAR target", float(r["center_lat"]), float(r["center_lon"]) % 360, float(r["diameter"] or 0)))
        else: targets.append((t, "VSAR target", None, None, None))
    for f_ in sorted(os.listdir(os.path.join(ROOT, "targets"))):
        txt = open(os.path.join(ROOT, "targets", f_)).read()
        la = float(re.search(r"^lat\s*=\s*([-\d.]+)", txt, re.M).group(1)); lo = float(re.search(r"^lon_east\s*=\s*([-\d.]+)", txt, re.M).group(1))
        targets.append((f_[:-5], "our site" if not f_.startswith("ctrl") else "our control", la, lo % 360, None))
    out = os.path.join(ROOT, "output", "magellan_35deg_targets.csv")
    with open(out, "w", newline="") as f:
        wr = csv.writer(f)
        wr.writerow(["name", "kind", "lat", "lon_east", "diameter_km"] + [f"{name(c)} incidence" for c in combos] +
                    ["closest_to_angle", "closest_diff_deg", f"pct_of_feature_within_{TOL:g}deg"])
        print(f"\n  {'target':24s} {'lat':>6s} {'lon':>6s}  " + "  ".join(f"{name(c)[:8]+name(c)[9]:>7s}" for c in combos) + "  best")
        for t, kind, la, lo, size in targets:
            if la is None:
                wr.writerow([t, kind, "", "", ""] + [""] * len(combos) + ["name not found", "", ""]); print(f"  {t:24s} (name not found)"); continue
            i, j = int(np.clip(np.floor(la + 90), 0, 179)), int(np.floor(lo)) % 360
            vals = [inc[c][i, j] for c in combos]; d = [abs(v - ANGLE) if np.isfinite(v) else 99 for v in vals]
            k = int(np.argmin(d)); bestname = name(combos[k]) if d[k] < 99 else "none"
            rad = max((size or 0) / 2, 60.0)                                  # km; at least the ~1 deg cell
            dist = 6051.8 * np.arccos(np.clip(np.sin(np.radians(la)) * np.sin(np.radians(LA)) +
                   np.cos(np.radians(la)) * np.cos(np.radians(LA)) * np.cos(np.radians(LO - lo)), -1, 1))
            foot = dist <= rad; fp = 100 * (w[foot & (best <= TOL)].sum() / w[foot].sum())
            wr.writerow([t, kind, f"{la:.2f}", f"{lo:.2f}", f"{size:.0f}" if size else ""] +
                        [f"{v:.1f}" if np.isfinite(v) else "" for v in vals] + [bestname, f"{d[k]:.1f}" if d[k] < 99 else "", f"{fp:.0f}"])
            print(f"  {t:24s} {la:6.1f} {lo:6.1f}  " + "  ".join(f"{v:7.1f}" if np.isfinite(v) else "      -" for v in vals) +
                  (f"  {bestname} ({d[k]:.1f}°)" if d[k] < 99 else "  none") + f"  feature within ±{TOL:g}°: {fp:.0f}%")

    # ---- figure
    fig = plt.figure(figsize=(15, 11))
    ax0 = fig.add_axes([0.05, 0.53, 0.82, 0.42])
    bounds = [0, 2, 3, 5, 10, 98, 100]; cols = ["#08519c", "#3182bd", "#9ecae1", "#e6e6e6", "#bdbdbd", "#ffffff"]
    im = ax0.imshow(np.where(anyc, best, 99), origin="lower", extent=[0, 360, -90, 90], cmap=ListedColormap(cols),
                    norm=BoundaryNorm(bounds, len(cols)), interpolation="nearest", aspect="auto")
    cb = fig.colorbar(im, ax=ax0, ticks=[1, 2.5, 4, 7.5, 54, 99], fraction=0.03, pad=0.01)
    cb.ax.set_yticklabels(["≤2°", "2–3°", "3–5°", "5–10°", ">10°", "not imaged"])
    cb.set_label(f"closest Magellan incidence to {ANGLE:g}°, any cycle")
    for t, kind, la, lo, size in targets:
        if la is None: continue
        mk = dict(marker="o", ms=5, mfc="none", mec="#222", mew=1.0) if kind == "VSAR target" else dict(marker="*", ms=11, mfc="#d95f02", mec="#222", mew=0.6)
        if kind == "our control": mk = dict(marker="*", ms=9, mfc="#ffffff", mec="#222", mew=0.6)
        ax0.plot(lo, la, ls="none", **mk)
        if kind == "VSAR target" and size and size > 0: pass
    ax0.plot([], [], "o", mfc="none", mec="#222", label="VSAR targets of interest (VEXAG 2025)")
    ax0.plot([], [], "*", ms=11, mfc="#d95f02", mec="#222", label="our study sites")
    ax0.plot([], [], "*", ms=9, mfc="#ffffff", mec="#222", label="our control sites")
    ax0.legend(loc="lower left", fontsize=9, framealpha=0.9)
    ax0.set_xlim(0, 360); ax0.set_ylim(-90, 90); ax0.set_xlabel("longitude (°E)"); ax0.set_ylabel("latitude (°)")
    ax0.set_title(f"Where Magellan already viewed Venus at about {ANGLE:g}° (VSAR's proposed angle)", fontsize=13, loc="left")
    show = [c for c in combos if c in ((1, "l"), (2, "r"), (3, "l"))] or combos[:3]
    for k, cl in enumerate(show):
        ax = fig.add_axes([0.05 + k * 0.295, 0.06, 0.26, 0.36])
        m = ax.imshow(inc[cl], origin="lower", extent=[0, 360, -90, 90], cmap="viridis", vmin=10, vmax=50, interpolation="nearest", aspect="auto")
        ax.contour(lon, lat, inc[cl], levels=[ANGLE], colors="white", linewidths=1.0)
        ax.set_title(f"{name(cl)}: incidence (white line = {ANGLE:g}°)", fontsize=10, loc="left")
        ax.set_xlabel("longitude (°E)"); ax.set_xticks([0, 90, 180, 270, 360])
        if k == 0: ax.set_ylabel("latitude (°)")
        ax.set_facecolor("#f2f2f2")
    fig.colorbar(m, ax=fig.axes[-3:], fraction=0.015, pad=0.01, label="incidence (°)")
    fig.savefig(os.path.join(ROOT, "output", "magellan_35deg_map.png"), dpi=110)
    print("\nSaved output/magellan_35deg_map.png, output/magellan_35deg_targets.csv, output/magellan_coverage_by_cycle.csv")

if __name__ == "__main__":
    main()
