"""Fix, before any VSAR data exist, which places will be tested and which places serve as controls.

Rules: notes/vsar_prereg_rules.md (read that first). This script only applies them. It uses Magellan geometry
(tools/magellan_35deg_map.py), the volcano catalogue (output/screener3_targets.csv), USGS feature names and our
target files. It never looks at a radar image.

Output (committed to git, so the date and content are on record):
  output/vsar_prereg/tier1_sites.csv       claimed-change and no-change study sites, with the patches under test
  output/vsar_prereg/controls_ranked.csv   for each tier-1 site and Magellan cycle: 20 candidate controls in fixed rank order
  output/vsar_prereg/screening_zones.csv   24 zones in the belts where Magellan already viewed the ground at ~35 deg
  output/vsar_prereg/vsar_named_targets.csv VSAR's own targets of interest (exploratory tier)
  output/vsar_prereg/prereg_map.png
Run: python3 tools/vsar_prereg_targets.py"""
import csv, math, os, sys, tomllib
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(ROOT, "tools"))
import magellan_35deg_map as mm

R = 6051.8
OUT = os.path.join(ROOT, "output", "vsar_prereg"); os.makedirs(OUT, exist_ok=True)
CTRL_KM, KEEP, INC_TOL = 100.0, 20, 1.5
VOLC_KINDS = ("volcano 20-100 km", "volcano >100 km")
VOLC_TYPES = ("Mons, montes", "Corona, coronae", "Patera, paterae", "Tholus, tholi", "Fluctus, fluctūs")
PUBLISHED = [  # patches under test; from output/<site>/screener4f_candidates.csv and the authors' masks (2026-11-08)
    ("sif", "P1 (our #1)", 21.759, 351.269, 14.4), ("sif", "P2 (our #2)", 21.679, 351.257, 27.0),
    ("sif", "mask centroid", 21.721, 351.264, 29.0),
    ("niobe", "P3 (our #3)", 21.283, 91.502, 23.0), ("niobe", "P4 (our #4)", 21.209, 91.581, 38.0),
    ("niobe", "mask centroid", 21.301, 91.512, 45.7)]

def gc(la1, lo1, la2, lo2):
    a = np.radians
    return R * np.arccos(np.clip(np.sin(a(la1)) * np.sin(a(la2)) + np.cos(a(la1)) * np.cos(a(la2)) * np.cos(a(np.asarray(lo1) - lo2)), -1, 1))

def main():
    pts, combos, lat, lon, LA, LO, inc, res = mm.grid(step=0.5)
    cname = lambda cl: f"C{cl[0]}{'L' if cl[1] == 'l' else 'R'}"
    def inc_at(cl, la, lo):
        i = int(np.clip(np.floor((la + 90) / 0.5), 0, len(lat) - 1)); j = int(np.floor((lo % 360) / 0.5)) % len(lon)
        return float(inc[cl][i, j])

    volc = np.array([(float(v["lat"]), float(v["lon_east"])) for v in csv.DictReader(open(os.path.join(ROOT, "output", "screener3_targets.csv")))
                     if v["kind"] in VOLC_KINDS])
    names = list(csv.DictReader(open(os.path.join(ROOT, "data", "magellan_geom", "usgs_venus_names.csv"), encoding="utf-8")))
    vfeat = np.array([(float(n["center_lat"]), float(n["center_lon"]) % 360) for n in names if n["type"] in VOLC_TYPES])

    sites, existing = [], []
    for f in sorted(os.listdir(os.path.join(ROOT, "targets"))):
        t = tomllib.load(open(os.path.join(ROOT, "targets", f), "rb"))
        (existing if t["slug"].startswith("ctrl_") else sites).append(t)
    taken = [(t["lat"], t["lon_east"] % 360, t["zone_km"]) for t in sites + existing]

    # ---- tier 1
    with open(os.path.join(OUT, "tier1_sites.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["site", "item", "lat", "lon_east", "radius_or_area", "status"] + [f"magellan_inc_{cname(c)}" for c in combos])
        for t in sites:
            st = "published change (Sulcanese et al. 2024)" if t["slug"] in ("sif", "niobe") else "no convincing change in our screen"
            w.writerow([t["slug"], "zone", t["lat"], t["lon_east"], f"{t['zone_km']} km", st] +
                       [f"{inc_at(c, t['lat'], t['lon_east']):.1f}" for c in combos])
            for s_, item, la, lo, a in PUBLISHED:
                if s_ == t["slug"]:
                    w.writerow([s_, item, la, lo, f"{a} km2", "patch under test"] + [f"{inc_at(c, la, lo):.1f}" for c in combos])
        for t in existing:
            w.writerow([t["slug"], "zone", t["lat"], t["lon_east"], f"{t['zone_km']} km", "Magellan-era control (2026-11-09)"] +
                       [f"{inc_at(c, t['lat'], t['lon_east']):.1f}" for c in combos])

    # ---- ranked controls
    rows = []
    for t in sites:
        la0, lo0 = t["lat"], t["lon_east"] % 360
        for cl in combos:
            i0 = inc_at(cl, la0, lo0)
            if not np.isfinite(i0): continue
            got = 0
            for dl in (0, 1, -1, 2, -2, 3, -3):              # same latitude first; step out only if too few
                la = la0 + dl
                for lo in sorted(np.arange(0, 360, 0.25), key=lambda x: abs((x - lo0 + 180) % 360 - 180)):
                    if got >= KEEP: break
                    ic = inc_at(cl, la, lo)
                    if not np.isfinite(ic) or abs(ic - i0) > INC_TOL: continue
                    if any(gc(la, lo, a, b) < CTRL_KM + r for a, b, r in taken): continue
                    if (gc(la, lo, volc[:, 0], volc[:, 1]) < CTRL_KM).any(): continue
                    if (gc(la, lo, vfeat[:, 0], vfeat[:, 1]) < CTRL_KM).any(): continue
                    got += 1; taken.append((la, lo, CTRL_KM))
                    rows.append([t["slug"], cname(cl), got, round(float(la), 4), round(float(lo), 2),
                                 round(float((lo - lo0 + 180) % 360 - 180), 2), f"{i0:.1f}", f"{ic:.1f}"])
                if got >= KEEP: break
            print(f"  {t['slug']:9s} {cname(cl)} (site incidence {i0:.1f}°): {got} ranked controls")
    with open(os.path.join(OUT, "controls_ranked.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["site", "magellan_cycle_look", "rank", "lat", "lon_east", "dlon_deg", "site_inc", "control_inc"]); w.writerows(rows)

    # ---- screening zones in the 35-degree belts
    zones = []
    for belt, (a, b) in (("N", (40, 60)), ("S", (-35, -18))):
        for lo in range(0, 360, 30):
            best = None
            for la in np.arange(a, b + 0.01, 0.5):
                for cl in combos:
                    if cl[1] != "l": continue
                    v = inc_at(cl, la, lo + 0.25)
                    if np.isfinite(v) and abs(v - 35) <= 2 and (best is None or abs(v - 35) < best[0]):
                        best = (abs(v - 35), la, cl, v)
            if best is None: zones.append([f"Z{belt}{lo:03d}", "", lo, "", "", "no Magellan left-look within ±2° of 35° here"]); continue
            _, la, cl, v = best
            near = any(gc(la, lo, s["lat"], s["lon_east"] % 360) < CTRL_KM + s["zone_km"] for s in sites)
            zones.append([f"Z{belt}{lo:03d}", round(float(la), 2), lo, cname(cl), f"{v:.1f}", "overlaps a tier-1 site, dropped" if near else "screening zone"])
    with open(os.path.join(OUT, "screening_zones.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["zone", "lat", "lon_east", "magellan_cycle_look", "magellan_inc", "status"]); w.writerows(zones)
    print(f"  screening zones: {sum(z[5] == 'screening zone' for z in zones)} of {len(zones)} usable")

    # ---- VSAR named targets (exploratory), copied from the 35-degree table
    src = os.path.join(ROOT, "output", "magellan_35deg_targets.csv")
    with open(src) as f, open(os.path.join(OUT, "vsar_named_targets.csv"), "w", newline="") as g:
        r = csv.DictReader(f); w = csv.DictWriter(g, fieldnames=r.fieldnames); w.writeheader()
        for row in r:
            if row["kind"] == "VSAR target": w.writerow(row)

    # ---- map
    fig, ax = plt.subplots(figsize=(14, 6.4))
    cov = np.where(np.isfinite(inc[(1, "l")]) & (np.abs(inc[(1, "l")] - 35) <= 2), 1.0, np.nan)
    c3 = np.where(np.isfinite(inc.get((3, "l"), np.full(LA.shape, np.nan))) & (np.abs(inc.get((3, "l"), np.full(LA.shape, np.nan)) - 35) <= 2), 1.0, np.nan)
    ax.imshow(cov, origin="lower", extent=[0, 360, -90, 90], cmap=plt.matplotlib.colors.ListedColormap(["#c6dbef"]), aspect="auto", interpolation="nearest")
    ax.imshow(c3, origin="lower", extent=[0, 360, -90, 90], cmap=plt.matplotlib.colors.ListedColormap(["#9ecae1"]), aspect="auto", interpolation="nearest")
    for z in zones:
        if z[5] == "screening zone": ax.add_patch(plt.Circle((z[2], z[1]), np.degrees(CTRL_KM / R) / math.cos(math.radians(z[1])), color="#1b6ca8", fill=False, lw=1.3))
    for r_ in rows:
        if r_[2] <= 4: ax.plot(r_[4], r_[3], "s", ms=4, mfc="white", mec="#555", mew=0.8)
    for t in sites: ax.plot(t["lon_east"] % 360, t["lat"], "*", ms=14, mfc="#d95f02", mec="#222", mew=0.7); ax.text(t["lon_east"] % 360 + 3, t["lat"] + 2, t["name"], fontsize=9)
    for t in existing: ax.plot(t["lon_east"] % 360, t["lat"], "*", ms=10, mfc="white", mec="#222", mew=0.7)
    ax.plot([], [], "o", mfc="none", mec="#1b6ca8", label="screening zones (Magellan saw them at 35 ± 2°)")
    ax.plot([], [], "*", ms=12, mfc="#d95f02", mec="#222", label="tier-1 sites"); ax.plot([], [], "*", ms=9, mfc="white", mec="#222", label="Magellan-era controls")
    ax.plot([], [], "s", ms=5, mfc="white", mec="#555", label="first 4 ranked VSAR-era controls per site and cycle")
    ax.set_xlim(0, 360); ax.set_ylim(-90, 90); ax.set_xlabel("longitude (°E)"); ax.set_ylabel("latitude (°)")
    ax.legend(loc="lower left", fontsize=9, framealpha=0.9); ax.set_title("VSAR comparison plan, fixed before any data (blue shading: Magellan incidence 35 ± 2°)", fontsize=12, loc="left")
    fig.tight_layout(); fig.savefig(os.path.join(OUT, "prereg_map.png"), dpi=110)
    print("Saved output/vsar_prereg/")

if __name__ == "__main__":
    main()
