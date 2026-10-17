"""
Screener Step 3 — Which volcanoes sit in trustworthy ground?

WHY: A new lava flow would show up on and around a volcano. A C1-vs-C3
brightness change there is only believable if (a) Cycle 3 imaged it and
(b) the ground is flat, so the stereo angle difference can't fake a change.
Steps 1 and 2b mapped (a) and (b) on a 0.1° grid. Here we lay the
Hahn & Byrne (2023) volcano catalogue on top and score every target.

TARGETS:
  - Volcanoes >= 5 km (catalogue files 03 and 05). Zone = a circle out to
    one full diameter from the centre (the edifice plus its surroundings,
    where flows would spread), at least 15 km and at most 150 km in radius
    (the cap stops giant volcanoes winning on size alone).
  - Volcanic fields (file 08). Zone = the field's mapped outline.

SCORE per target (all areas in km², each 0.1° cell weighted by its true area):
  c3_frac   — share of the zone that Cycle 3 imaged (coverage > 50%)
  topo_frac — share of the zone that ALSO has stereo topography to judge slope
  flat_km2  — trustworthy area: imaged + has topography, times the share of
              that ground whose local slope is under 1°
  flat_frac — flat_km2 / zone area
  median_slope — typical slope over the judged part of the zone
RANKING — like is compared with like: volcanoes in three size classes
  (5-20 km, 20-100 km, >100 km) and volcanic fields, each ranked separately.
  Eligible only if Cycle 3 imaged >= 50% of the zone AND stereo topography
  covers >= 50% of it (otherwise we can't honestly call it flat).
  Eligible targets are ranked by flat_frac (how much of the zone is
  trustworthy), ties broken by flat_km2. Ineligible ones stay in the CSV, unranked.

NAMES: official IAU names from the USGS Gazetteer of Planetary Nomenclature.
  name    — each named volcanic feature (Mons, Tholus, Patera, Farrum) goes to
            ONE catalogued volcano: among those whose centre is within
            max(volcano radius, 25 km) of it, the one closest in size
  on      — for smaller volcanoes sitting on a bigger named one ("on Kunapipi Mons")
  region  — smallest named Regio/Planitia/Terra/Planum whose extent contains it
  flows   — named lava-flow fields (Fluctus) centred inside the zone

Output:
  output/screener3_targets.csv — every target with its scores
  output/screener3_targets.png — map of top targets on the trust map

Data credit: Hahn & Byrne (2023), doi:10.7936/8xy0-x885 (CC BY 4.0);
  USGS Gazetteer of Planetary Nomenclature (IAU WGPSN).
Run: python3 screener3_score_targets.py
"""
import csv
import os

import numpy as np
import rasterio
from rasterio.features import rasterize
import shapefile
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
CAT = os.path.join(HERE, "data", "hahn_byrne_2023", "HahnByrne_VolcanoCatalogUpdated")
NAMES = os.path.join(HERE, "data", "usgs_nomenclature", "VENUS_nomenclature_center_pts")
VOLCANIC_TYPES = ("Mons", "Tholus", "Patera", "Farrum")
REGION_TYPES = ("Regio", "Planitia", "Terra", "Planum")
R_KM = 6051.0
KM_PER_DEG = np.pi * R_KM / 180
FLAT_DEG = 1.0
MIN_RADIUS_KM = 15.0
MAX_RADIUS_KM = 150.0
MIN_C3_FRAC = 0.5
MIN_TOPO_FRAC = 0.5
SIZE_CLASSES = [("volcano 5-20 km", 0, 20), ("volcano 20-100 km", 20, 100),
                ("volcano >100 km", 100, 1e9)]
TOP_N = 10


def load_grids():
    with rasterio.open(os.path.join(HERE, "data", "c3_coverage_0p1deg.tif")) as src:
        coverage, tf = src.read(1), src.transform
    with rasterio.open(os.path.join(HERE, "data", "slope_0p1deg.tif")) as src:
        median, frac1, frac3, dem_frac = src.read()
    lats = tf.f + tf.e * (np.arange(coverage.shape[0]) + 0.5)
    lons = tf.c + tf.a * (np.arange(coverage.shape[1]) + 0.5)
    cell_km2 = (tf.a * KM_PER_DEG) ** 2 * np.cos(np.radians(lats))[:, None] * np.ones(coverage.shape)
    imaged = coverage > 0.5
    judged = imaged & (dem_frac > 0.3) & ~np.isnan(median)
    flat_km2 = np.where(judged, cell_km2 * np.nan_to_num(frac1), 0.0)
    return dict(tf=tf, lats=lats, lons=lons, cell_km2=cell_km2, imaged=imaged,
                judged=judged, flat_km2=flat_km2, median=median)


def score(zone, g):
    """zone: boolean mask on the grid. Returns the score dict."""
    area = g["cell_km2"][zone].sum()
    if area == 0:
        return None
    judged = zone & g["judged"]
    flat = g["flat_km2"][zone].sum()
    med = float(np.median(g["median"][judged])) if judged.any() else np.nan
    return dict(zone_km2=area,
                c3_frac=g["cell_km2"][zone & g["imaged"]].sum() / area,
                topo_frac=g["cell_km2"][judged].sum() / area,
                flat_km2=flat, flat_frac=flat / area, median_slope=med)


def circle_zone(lat, lon, radius_km, g):
    """Cells within radius_km of (lat, lon), via great-circle distance."""
    dlat = radius_km / KM_PER_DEG
    dlon = dlat / max(np.cos(np.radians(lat)), 0.05)
    rows = np.nonzero(np.abs(g["lats"] - lat) <= dlat + 0.1)[0]
    lon_diff = (g["lons"] - lon + 180) % 360 - 180          # handles the ±180° seam
    cols = np.nonzero(np.abs(lon_diff) <= dlon + 0.1)[0]
    zone = np.zeros(g["imaged"].shape, bool)
    if rows.size == 0 or cols.size == 0:
        return zone
    la1, lo1 = np.radians(lat), np.radians(lon)
    la2 = np.radians(g["lats"][rows])[:, None]
    lo2 = np.radians(g["lons"][cols])[None, :]
    cosang = (np.sin(la1) * np.sin(la2) + np.cos(la1) * np.cos(la2) * np.cos(lo2 - lo1))
    dist = R_KM * np.arccos(np.clip(cosang, -1, 1))
    zone[np.ix_(rows, cols)] = dist <= radius_km
    return zone


def read_csv(name):
    with open(os.path.join(CAT, "CSV_updated", name), encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def volcano_targets(g):
    out = []
    for fname, kind in [("03_intermediate_5to100km.csv", "volcano 5-100 km"),
                        ("05_large_greaterthan100.csv", "volcano >100 km")]:
        for r in read_csv(fname):
            lat, lon = float(r["Lat_Center"]), float(r["Lon_Center"])
            diam = float(r["Diam_Geo"])
            radius = min(max(diam, MIN_RADIUS_KM), MAX_RADIUS_KM)
            s = score(circle_zone(lat, lon, radius, g), g)
            if s:
                out.append(dict(kind=kind, id=f"{fname[:2]}-{r['OID_']}", lat=lat, lon=lon,
                                diam_km=diam, radius_km=radius, units="", **s))
    return out


def field_targets(g):
    """Volcanic fields: rasterise each mapped outline onto the grid."""
    m_per_deg = KM_PER_DEG * 1000
    rows = {r["OID_"]: r for r in read_csv("08_volcanic_fields.csv")}
    reader = shapefile.Reader(os.path.join(CAT, "Shapefiles_updated", "08_volcanic_fields"))
    out = []
    for i, shp in enumerate(reader.shapes()):
        geom = shp.__geo_interface__
        to_deg = lambda ring: [(x / m_per_deg, y / m_per_deg) for x, y in ring]
        if geom["type"] == "Polygon":
            geom = {"type": "Polygon", "coordinates": [to_deg(r) for r in geom["coordinates"]]}
        else:
            geom = {"type": "MultiPolygon",
                    "coordinates": [[to_deg(r) for r in p] for p in geom["coordinates"]]}
        zone = rasterize([(geom, 1)], out_shape=g["imaged"].shape, transform=g["tf"],
                         fill=0, dtype="uint8").astype(bool)
        r = rows[str(i)]
        s = score(zone, g)
        if s:
            out.append(dict(kind="volcanic field", id=f"08-{i}", lat=float(r["Lat_center"]),
                            lon=float(r["Lon_center"]), diam_km=float(r["Diam_Geo"]),
                            radius_km=float(r["Diam_Geo"]) / 2,
                            units=f"{r['Volc_comp']} | {r['Tec_comp']}", **s))
    return out


def great_circle_km(lat1, lon1, lat2, lon2):
    la1, la2 = np.radians(lat1), np.radians(lat2)
    c = (np.sin(la1) * np.sin(la2) + np.cos(la1) * np.cos(la2) * np.cos(np.radians(lon2 - lon1)))
    return R_KM * np.arccos(np.clip(c, -1, 1))


def load_names():
    feats = []
    for rec in shapefile.Reader(NAMES).records():
        d = rec.as_dict()
        diam = d["diameter"] or 0
        if None in (d["min_lat"], d["max_lat"], d["min_lon"], d["max_lon"]):
            # no extent recorded: fall back to a box of the feature's diameter
            half = diam / 2 / KM_PER_DEG
            half_lon = half / max(np.cos(np.radians(d["center_lat"])), 0.05)
            d["min_lat"], d["max_lat"] = d["center_lat"] - half, d["center_lat"] + half
            d["min_lon"], d["max_lon"] = d["center_lon"] - half_lon, d["center_lon"] + half_lon
        feats.append(dict(name=d["clean_name"], kind=d["type"].split(",")[0], diam=diam,
                          lat=d["center_lat"], lon=(d["center_lon"] + 180) % 360 - 180,
                          box=(d["min_lat"], d["max_lat"], d["min_lon"] % 360, d["max_lon"] % 360)))
    return feats


def in_box(lat, lon, box):
    lat0, lat1, lon0, lon1 = box
    lon = lon % 360
    inside_lon = lon0 <= lon <= lon1 if lon0 <= lon1 else (lon >= lon0 or lon <= lon1)
    return lat0 <= lat <= lat1 and inside_lon


def attach_names(targets, feats):
    volc = [f for f in feats if f["kind"] in VOLCANIC_TYPES]
    regions = [f for f in feats if f["kind"] in REGION_TYPES]
    flows = [f for f in feats if f["kind"] == "Fluctus"]
    volcanoes = [t for t in targets if t["kind"] != "volcanic field"]
    for t in targets:
        t["name"] = t["on"] = ""

    # Each name goes to one volcano: nearby candidates, closest in size wins
    for f in volc:
        cands = []
        for t in volcanoes:
            d = great_circle_km(t["lat"], t["lon"], f["lat"], f["lon"])
            if d <= max(t["diam_km"] / 2, 25):
                size_mismatch = abs(np.log(t["diam_km"] / f["diam"])) if f["diam"] > 0 else 0
                cands.append((size_mismatch, d, t))
        if cands:
            _, _, best = min(cands, key=lambda c: (c[0], c[1]))
            if not best["name"]:
                best["name"] = f["name"]
        # smaller volcanoes sitting on this named edifice
        for t in volcanoes:
            if (t["diam_km"] < f["diam"] / 2 and
                    great_circle_km(t["lat"], t["lon"], f["lat"], f["lon"]) <= f["diam"] / 2):
                t["on"] = t["on"] or f["name"]

    area = lambda f: (f["box"][1] - f["box"][0]) * ((f["box"][3] - f["box"][2]) % 360)
    for t in targets:
        containing = [f for f in regions if in_box(t["lat"], t["lon"], f["box"])]
        t["region"] = min(containing, key=area)["name"] if containing else ""
        t["flows"] = "; ".join(f["name"] for f in flows
                               if great_circle_km(t["lat"], t["lon"], f["lat"], f["lon"]) <= t["radius_km"])


def rank(group):
    for t in group:
        t["eligible"] = t["c3_frac"] >= MIN_C3_FRAC and t["topo_frac"] >= MIN_TOPO_FRAC
    group.sort(key=lambda t: (not t["eligible"], -t["flat_frac"], -t["flat_km2"]))
    for n, t in enumerate(group, 1):
        t["rank"] = n if t["eligible"] else ""


def label(t):
    if t["name"]:
        return t["name"]
    return f"(on {t['on']})" if t["on"] else ""


def show(title, rows):
    rows = [r for r in rows if r["eligible"]]
    print(f"\n{title}  — {len(rows)} eligible")
    print(f"{'#':>3} {'id':8} {'lat':>6} {'lon(E)':>7} {'diam':>5} {'C3%':>5} {'topo%':>6} "
          f"{'flat km²':>9} {'flat%':>6} {'slope°':>6}  {'name':24} region")
    for r in rows[:TOP_N]:
        print(f"{r['rank']:3d} {r['id']:8} {r['lat']:6.1f} {r['lon'] % 360:7.1f} {r['diam_km']:5.0f} "
              f"{r['c3_frac']:5.0%} {r['topo_frac']:6.0%} {r['flat_km2']:9.0f} {r['flat_frac']:6.0%} "
              f"{r['median_slope']:6.2f}  {label(r)[:24]:24} {r['region']}")


def main():
    g = load_grids()
    volcanoes = volcano_targets(g)
    fields = field_targets(g)
    everything = volcanoes + fields
    for t in everything:
        t["lon_east"] = t["lon"] % 360

    attach_names(everything, load_names())
    classes = {}
    for name, lo, hi in SIZE_CLASSES:
        classes[name] = [v for v in volcanoes if lo <= v["diam_km"] < hi]
        for v in classes[name]:
            v["kind"] = name
        rank(classes[name])
    rank(fields)

    print(f"Scored {len(volcanoes)} volcanoes and {len(fields)} fields. Eligible = C3 imaged "
          f">= {MIN_C3_FRAC:.0%} of zone AND stereo topography over >= {MIN_TOPO_FRAC:.0%} of it.")
    for name, group in classes.items():
        show(f"TOP {name.upper()} — ranked by share of zone that is flat (<1°) and C3-imaged", group)
    show("TOP VOLCANIC FIELDS — ranked by share of outline that is flat (<1°) and C3-imaged", fields)

    print("\nChecks on well-known volcanoes:")
    for want in ("Sif", "Gula", "Maat", "Sapas", "Ozza"):
        hits = [v for v in volcanoes if v["name"].startswith(want + " ")]
        for v in hits:
            n = len([x for x in classes[v["kind"]] if x["eligible"]])
            place = f"rank {v['rank']}/{n} in {v['kind']}" if v["rank"] else f"not eligible ({v['kind']})"
            print(f"  {v['name']:12} {v['id']:7} {place:34} C3 {v['c3_frac']:4.0%}  "
                  f"topo {v['topo_frac']:4.0%}  flat {v['flat_frac']:4.0%}  slope {v['median_slope']:.2f}°")
        if not hits:
            print(f"  {want}: no catalogued volcano matched")

    cols = ["kind", "rank", "eligible", "id", "name", "on", "region", "lat", "lon_east", "diam_km",
            "radius_km", "zone_km2", "c3_frac", "topo_frac", "flat_km2", "flat_frac",
            "median_slope", "units", "flows"]
    path = os.path.join(HERE, "output", "screener3_targets.csv")
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for t in everything:
            w.writerow({k: (round(v, 4) if isinstance(v, float) else v) for k, v in t.items()})

    # Map: trust classes (as in Step 2b) with top targets marked
    shape = g["imaged"].shape
    cls = np.full(shape, np.nan)
    cls[g["imaged"]] = 0
    cls[g["judged"]] = 1
    cls[g["judged"] & (g["median"] < 3)] = 2
    cls[g["judged"] & (g["median"] < 1)] = 3
    cmap = matplotlib.colors.ListedColormap(["#d9d9d9", "#f4b183", "#ffe699", "#c5e0b4"])
    tf = g["tf"]
    extent = [tf.c, tf.c + tf.a * shape[1], tf.f + tf.e * shape[0], tf.f]
    fig, ax = plt.subplots(figsize=(15, 9))
    ax.imshow(cls, extent=extent, cmap=cmap, vmin=-0.5, vmax=3.5, aspect="equal",
              interpolation="nearest")
    top_f = [t for t in fields if t["eligible"]][:TOP_N]
    ax.scatter([t["lon"] for t in top_f], [t["lat"] for t in top_f], s=[t["diam_km"] / 3 for t in top_f],
               facecolors="none", edgecolors="#6a3d9a", linewidths=1.5, label=f"top {TOP_N} volcanic fields")
    for n, t in enumerate(top_f, 1):
        ax.annotate(f"F{n}", (t["lon"], t["lat"]), xytext=(-6, -10), textcoords="offset points",
                    fontsize=8, color="#6a3d9a", weight="bold")
    styles = {"volcano 5-20 km": ("o", 25, "S"), "volcano 20-100 km": ("s", 45, "M"),
              "volcano >100 km": ("^", 90, "L")}
    for name, group in classes.items():
        marker, size, prefix = styles[name]
        top = [t for t in group if t["eligible"]][:TOP_N]
        ax.scatter([t["lon"] for t in top], [t["lat"] for t in top], marker=marker, s=size,
                   c="#c00000", edgecolors="k", linewidths=0.5, label=f"top {TOP_N} {name}")
        for n, t in enumerate(top, 1):
            text = f"{prefix}{n}" + (f" {t['name']}" if t["name"] else "")
            ax.annotate(text, (t["lon"], t["lat"]), xytext=(4, 3), textcoords="offset points",
                        fontsize=7, color="#c00000", weight="bold")
    sif = [v for v in volcanoes if v["name"].startswith("Sif ")]
    if sif:
        ax.plot(sif[0]["lon"], sif[0]["lat"], marker="*", ms=14, c="k", ls="none",
                label="Sif Mons (published claim)")
    handles, _ = ax.get_legend_handles_labels()
    handles += [matplotlib.patches.Patch(color=c, label=l) for c, l in zip(
        cmap.colors, ["C3 imaged, no stereo topo", "steep (≥3°)", "moderate (1–3°)", "flat (<1°)"])]
    ax.legend(handles=handles, loc="lower left", fontsize=8, ncol=2)
    ax.set_xlim(-20, 180)
    ax.set_ylim(-47, 78)
    ax.set_xlabel("Longitude (°E)")
    ax.set_ylabel("Latitude (°)")
    ax.set_title("Screener Step 3 — top-ranked volcanoes and volcanic fields on trustworthy C3 ground")
    png = os.path.join(HERE, "output", "screener3_targets.png")
    fig.savefig(png, dpi=150, bbox_inches="tight")
    print("\nSaved", path, "and", png)


if __name__ == "__main__":
    main()
