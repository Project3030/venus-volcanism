"""
Target settings for the Step 4 screener.

Every Step 4 script works on one volcano at a time. Which one is chosen on the command line:

    python3 screener4a_fullres.py --target kunapipi

(or by setting the environment variable VENUS_TARGET=kunapipi). The settings come from
targets/<name>.toml; see targets/kunapipi.toml for the fields. Step 3 scores for the target are
looked up in output/screener3_targets.csv by its catalogue_id.

Usage inside a script:
    from target import T
    T.lat, T.lon_east, T.zone_km, T.inc_c1, T.cache, T.out(...)
"""
import csv
import os
import sys
import tomllib
from dataclasses import dataclass

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
TARGETS_DIR = os.path.join(HERE, "targets")


@dataclass(frozen=True)
class Target:
    name: str
    slug: str
    catalogue_id: str
    lat: float
    lon_east: float
    zone_km: float
    box_km: float
    dem_swath: str
    inc_c1: np.ndarray        # (n, 2) table: latitude, incidence angle (deg)
    inc_c2: np.ndarray | None # None when Cycle 2 never imaged the target (no [cycle2] section)
    inc_c3: np.ndarray
    c2_orbits: range | None
    step3: dict               # Step 3 scores: c3_frac, topo_frac, flat_frac, median_slope

    @property
    def dem(self):
        return os.path.join(HERE, "data", "herrick_dem", self.dem_swath, "dem-combined.tif")

    @property
    def cache(self):
        """Folder for this target's downloaded crops and intermediate .npz files."""
        return os.path.join(HERE, "data", self.slug)

    @property
    def where(self):
        """e.g. '34.2°S, 86.4°E'."""
        return f"{abs(self.lat):.1f}°{'N' if self.lat >= 0 else 'S'}, {self.lon_east:.1f}°E"

    def out(self, filename):
        """Path for a figure/table in output/<slug>/ (folder created if needed)."""
        d = os.path.join(HERE, "output", self.slug)
        os.makedirs(d, exist_ok=True)
        return os.path.join(d, filename)


def available():
    return sorted(f[:-5] for f in os.listdir(TARGETS_DIR) if f.endswith(".toml"))


def _inc_table(rows, label, slug):
    t = np.array(rows, dtype=float)
    if t.ndim != 2 or t.shape[1] != 2 or len(t) < 2:
        raise ValueError(f"{slug}: incidence.{label} needs at least two [latitude, angle] pairs")
    if np.any(np.diff(t[:, 0]) <= 0):
        raise ValueError(f"{slug}: incidence.{label} latitudes must increase (np.interp needs that)")
    return t


def _step3_scores(catalogue_id):
    if not catalogue_id:      # target not centred on a catalogue volcano (e.g. a site from a paper)
        return {k: float("nan") for k in ("c3_frac", "topo_frac", "flat_frac", "median_slope")}
    path = os.path.join(HERE, "output", "screener3_targets.csv")
    with open(path) as f:
        for row in csv.DictReader(f):
            if row["id"] == catalogue_id:
                return {k: float(row[k]) for k in ("c3_frac", "topo_frac", "flat_frac", "median_slope")}
    raise ValueError(f"catalogue_id {catalogue_id!r} not found in {path}")


def load(slug):
    path = os.path.join(TARGETS_DIR, f"{slug}.toml")
    if not os.path.exists(path):
        raise SystemExit(f"No settings file {path}. Available targets: {', '.join(available())}")
    with open(path, "rb") as f:
        c = tomllib.load(f)
    if c["slug"] != slug:
        raise ValueError(f"{path}: slug = {c['slug']!r} does not match the file name")
    has_c2 = "cycle2" in c
    if has_c2:
        first, last = c["cycle2"]["orbits"]
    return Target(
        name=c["name"], slug=slug, catalogue_id=c.get("catalogue_id", ""),
        lat=float(c["lat"]), lon_east=float(c["lon_east"]),
        zone_km=c["zone_km"], box_km=c["box_km"], dem_swath=c["dem_swath"],
        inc_c1=_inc_table(c["incidence"]["c1"], "c1", slug),
        inc_c2=_inc_table(c["incidence"]["c2"], "c2", slug) if has_c2 else None,
        inc_c3=_inc_table(c["incidence"]["c3"], "c3", slug),
        c2_orbits=range(first, last + 1) if has_c2 else None,
        step3=_step3_scores(c.get("catalogue_id", "")),
    )


def _chosen_slug():
    argv = sys.argv[1:]
    for i, a in enumerate(argv):
        if a == "--target" and i + 1 < len(argv):
            return argv[i + 1]
        if a.startswith("--target="):
            return a.split("=", 1)[1]
    if os.environ.get("VENUS_TARGET"):
        return os.environ["VENUS_TARGET"]
    raise SystemExit("Choose a target: add  --target <name>  to the command. "
                     f"Available: {', '.join(available())}")


T = load(_chosen_slug())
