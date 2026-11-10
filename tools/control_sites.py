"""
Pick control sites for the false-alarm test, by a rule fixed before any image is looked at.

WHY: Steps 4a-4f end with "survivors" (patches that pass every filter). To know what a survivor is worth
we need to know how many the method produces on ground where nobody has reported a change.

RULE (uses only the 0.1-degree maps from Steps 1 and 2b and the volcano catalogue, never the images):
  * one control per study site, at the SAME latitude (so the radar viewing angles are nearly the same);
  * zone radius 100 km, box half-width 170 km (as for Niobe);
  * the box lies inside one stereo-topography swath and does not overlap any study-site box or other control;
  * in the zone: Cycle 3 imaged >= 80%, stereo topography >= 80%, flat trustworthy ground >= 40%;
  * no catalogued volcano >= 20 km across centred inside the zone;
  * of the longitudes (0.25-degree steps) that qualify, take the one NEAREST the study site.

Run: python3 tools/control_sites.py        (prints the chosen centres; changes nothing)
"""
import csv
import os
import tomllib

import numpy as np
import rasterio

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = 6051.0
ZONE, BOX = 100.0, 170.0
SWATHS = {  # name: lat min, lat max, lon min, lon max (data/herrick_dem/README)
    "maxwella": (18.3, 77, 344.2, 358), "maxwellb": (18.3, 77, 358, 370.2), "swath10": (-19, 17.7, 5, 17),
    "swath11": (-19, 17.7, 17, 29.1), "swath12": (13.3, 77.1, 17.25, 29), "swath13": (13.3, 77.1, 29, 40),
    "swath14": (13.3, 77.1, 40, 50.6), "swath0": (-45.3, 43.2, 50, 60), "swath1": (-45.3, 43.2, 60, 72),
    "swath2": (-45.3, 43.2, 72, 84), "swath3": (-45.3, 43.2, 84, 96), "swath4": (-45.3, 43.2, 96, 108),
    "swath5": (-45.3, 43.2, 123.7, 132), "swath6": (-45.3, 43.2, 132, 144), "swath7": (-45.3, 43.2, 144, 156),
    "swath8": (-45.3, 43.2, 156, 168), "swath9": (-45.3, 43.2, 168, 180)}


def dlon(a, b):
    return (a - b + 180) % 360 - 180


def main():
    with rasterio.open(os.path.join(HERE, "data", "c3_coverage_0p1deg.tif")) as r:
        c3 = r.read(1)
        tf = r.transform
    with rasterio.open(os.path.join(HERE, "data", "slope_0p1deg.tif")) as r:
        lt1, dem = r.read(2), r.read(4)
    glat = tf.f + tf.e * (np.arange(c3.shape[0]) + 0.5)
    glon = (tf.c + tf.a * (np.arange(c3.shape[1]) + 0.5)) % 360
    big = [(float(v["lat"]), float(v["lon_east"])) for v in
           csv.DictReader(open(os.path.join(HERE, "output", "screener3_targets.csv")))
           if v["kind"].startswith("volcano") and float(v["diam_km"] or 0) >= 20]
    big = np.array(big)
    sites = []
    for f in sorted(os.listdir(os.path.join(HERE, "targets"))):
        t = tomllib.load(open(os.path.join(HERE, "targets", f), "rb"))
        if not t["slug"].startswith("ctrl_"):
            sites.append(t)
    boxes = [(t["lat"], t["lon_east"], t["box_km"]) for t in sites]

    def overlaps(lat, lon):
        for la, lo, b in boxes:
            if abs(lat - la) < np.degrees((b + BOX) / R) and \
                    abs(dlon(lon, lo)) < np.degrees((b + BOX) / R) / np.cos(np.radians(lat)):
                return True
        return False

    def score(lat, lon):
        d = R * np.radians(np.hypot(glat[:, None] - lat, dlon(glon[None, :], lon) * np.cos(np.radians(lat))))
        z = d < ZONE
        w = np.cos(np.radians(glat))[:, None] * z
        cov = c3 > 0.5
        topo = cov & (np.nan_to_num(dem) > 0.5)
        flat = np.where(topo, np.nan_to_num(lt1), 0)
        return (w * cov).sum() / w.sum(), (w * topo).sum() / w.sum(), (w * flat).sum() / w.sum()

    for t in sites:
        lat = t["lat"]
        half = np.degrees(BOX / R) / np.cos(np.radians(lat))
        cands = []
        for lon in np.arange(0, 360, 0.25):
            sw = [n for n, (a, b, c, d) in SWATHS.items()
                  if a < lat - np.degrees(BOX / R) and lat + np.degrees(BOX / R) < b
                  and any(c < x - half and x + half < d for x in (lon, lon + 360))]
            if not sw or overlaps(lat, lon):
                continue
            dv = R * np.radians(np.hypot(big[:, 0] - lat, dlon(big[:, 1], lon) * np.cos(np.radians(lat))))
            if (dv < ZONE).any():
                continue
            c, tp, fl = score(lat, lon)
            if c >= 0.8 and tp >= 0.8 and fl >= 0.4:
                cands.append((abs(dlon(lon, t["lon_east"])), lon, sw[0], c, tp, fl))
        if not cands:
            print(f"{t['slug']}: no longitude qualifies")
            continue
        _, lon, sw, c, tp, fl = min(cands)
        boxes.append((lat, lon, BOX))
        print(f"ctrl_{t['slug']}: lat {lat:.4f}, lon {lon:.2f} E, {sw}; C3 {c:.0%}, topo {tp:.0%}, flat {fl:.0%} "
              f"({len(cands)} longitudes qualified; {abs(dlon(lon, t['lon_east'])):.1f} deg from {t['name']})")


if __name__ == "__main__":
    main()
