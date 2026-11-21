"""Download Magellan's planned viewing geometry for the whole planet.

WHY: to compare Magellan with a later radar (e.g. VSAR on ISRO's Venus Orbiter Mission, ~35 deg incidence),
we need to know where, and in which cycle, Magellan already viewed the ground at a similar angle and from
which side. Each full-resolution MIDR tile on PDS has a small GEOM.TAB listing, for the orbits used in that
tile, the incidence angle and resolution at points 2 deg apart. Each orbit's F-BIDR label gives its mission
phase (cycle) and look direction.

Output: data/magellan_geom/geom_points.csv  (orbit, lat, lon_east, altitude_km, swath_km, look_angle,
        incidence, range_res_m, azimuth_res_m, looks, snr_db, ambiguity_db, tile, volume)
        data/magellan_geom/orbit_labels.csv  (orbit, phase, look, date)
Run: python3 tools/magellan_geometry_crawl.py   (about 1-2 hours; resumes where it stopped)"""
import csv, os, re, subprocess, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "magellan_geom"); os.makedirs(os.path.join(OUT, "raw"), exist_ok=True)
MIDR = "https://pds-geosciences.wustl.edu/mgn/mgn-v-rdrs-5-midr-full-res-v1"
UA = "venus-citizen-science-script"

def curl(url):
    for attempt in range(4):
        r = subprocess.run(["curl", "-s", "-f", "-A", UA, "--max-time", "60", url], capture_output=True)
        if r.returncode == 0: return r.stdout
        if r.returncode == 22: return None          # HTTP error (404 etc.)
        time.sleep(5 * (attempt + 1))
    return None

def geom_tables():
    rows = []; global bad; bad = []
    for v in range(1, 128):
        vol = f"mg_{v:04d}"
        cache = os.path.join(OUT, "raw", f"{vol}_tiles.txt")
        if not os.path.exists(cache):
            html = (curl(f"{MIDR}/{vol}/") or b"").decode("latin-1")
            open(cache, "w").write("\n".join(sorted(set(re.findall(r"/((?:f\d\d|c[123]\d\d)[ns]\d{3}|pn|ps)/", html)))))
        for tile in open(cache).read().split():
            f = os.path.join(OUT, "raw", f"{vol}_{tile}_geom.tab")
            if not os.path.exists(f):
                b = curl(f"{MIDR}/{vol}/{tile}/geom.tab")
                open(f, "wb").write(b or b""); time.sleep(0.2)
            for line in open(f, "rb").read().replace(b"\0", b"\n").decode("latin-1").splitlines():
                p = [x.strip() for x in line.split(",")]
                if len(p) == 12 and p[0].isdigit():
                    try: rows.append([int(p[0])] + [float(x) for x in p[1:]] + [tile, vol])
                    except ValueError: bad.append(f"{vol}/{tile}: {line.strip()[:60]}")   # damaged row: skip, report
        print(f"  {vol}: {len(rows)} geometry points so far", flush=True)
    return rows

def find_fbidr_root():
    for root in ("https://pds-geosciences.wustl.edu/mgn/urn-nasa-pds-magellan_fbidr/data",):
        if curl(root + "/"): return root
    raise SystemExit("F-BIDR data folder not found; check tools/c1_source_check.py for the current path")

def orbit_labels(orbits):
    root = find_fbidr_root(); path = os.path.join(OUT, "orbit_labels.csv")
    have = {}
    if os.path.exists(path):
        have = {int(r["orbit"]): r for r in csv.DictReader(open(path))}
    listing = {}
    for o in sorted(orbits):
        if o in have: continue
        start = (o // 100) * 100; rng = f"orbits_{start:04d}_to_{start + 99:04d}"
        if rng not in listing:
            listing[rng] = (curl(f"{root}/{rng}/") or b"").decode("latin-1")
        m = re.search(rf"(fbidr_{o:04d}_v\d+)/", listing[rng])
        if not m:
            have[o] = dict(orbit=o, phase="", look="", date=""); continue
        x = (curl(f"{root}/{rng}/{m.group(1)}/{m.group(1)}_eq.xml") or b"").decode("latin-1")
        g = lambda pat: (re.search(pat, x) or [None, ""])[1]
        have[o] = dict(orbit=o, phase=g(r"mission_phase_name>([^<]+)<"), look=g(r"radar_look_direction>([^<]+)<"),
                       date=g(r"start_date_time>([\d-]+)T"))
        time.sleep(0.2)
        if len(have) % 50 == 0:
            print(f"  labels: {len(have)}", flush=True); save(path, have)
    save(path, have)
    return have

def save(path, have):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["orbit", "phase", "look", "date"]); w.writeheader()
        for o in sorted(have): w.writerow(have[o])

if __name__ == "__main__":
    rows = geom_tables()
    with open(os.path.join(OUT, "geom_points.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["orbit", "lat", "lon_east", "altitude_km", "swath_km", "look_angle", "incidence", "range_res_m",
                    "azimuth_res_m", "looks", "snr_db", "ambiguity_db", "tile", "volume"])
        w.writerows(rows)
    print(f"skipped damaged rows: {len(bad)}" + "".join(f"\n    {b}" for b in bad[:10]))
    print(f"geometry points: {len(rows)}; distinct orbits: {len({r[0] for r in rows})}")
    labs = orbit_labels({r[0] for r in rows})
    print(f"orbit labels: {sum(1 for v in labs.values() if v['look'])} found, {sum(1 for v in labs.values() if not v['look'])} missing")
