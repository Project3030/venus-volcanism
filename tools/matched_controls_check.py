"""
Added 2026-12-01 (after the results were known, so descriptive only, not a pre-registered test).

1. Survivors at Sif + Niobe against their own same-latitude controls.
2. How much the survivor counts depend on the Step 4f cutoffs: one place's cutoffs applied everywhere.

Reads output/<place>/screener4f_candidates.csv; changes nothing.
Run: python3 tools/matched_controls_check.py
"""
import csv
import math
import os

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# usable km2 (notes/session_2026-11-09_controls.md)
SITES = {"kunapipi": 49689, "sif": 39227, "toci": 33099, "niobe": 14098}
CTRLS = {"ctrl_kunapipi": 23871, "ctrl_sif": 28353, "ctrl_toci": 19850, "ctrl_niobe": 22008}
PUBLISHED = {("sif", "1"), ("sif", "2"), ("niobe", "3"), ("niobe", "4")}
# E-W dipole, shape percentile, edge percentile, as rounded in the session notes
CUTOFFS = {"kunapipi": (0.66, 77, 91), "toci": (0.44, 89, 91), "sif": (0.50, 98, 100), "niobe": (0.78, 99, 99)}


def rows(p):
    with open(os.path.join(HERE, "output", p, "screener4f_candidates.csv")) as f:
        return [dict(r, place=p) for r in csv.DictReader(f)]


def passes(r, cut):
    d, n, s, e = (float(r[k]) for k in ("dip_ew", "dip_ns", "shape_pct", "edge_pct"))
    return not ((d > cut[0] and d > n) or s > cut[1] or e > cut[2] or math.isnan(s) or math.isnan(e))


def rate(n, places):
    area = sum({**SITES, **CTRLS}[p] for p in places)
    return f"{n} on {area:,} km2 = {n / area * 1e4:.2f} per 10,000 km2"


R = {p: rows(p) for p in {**SITES, **CTRLS}}
surv = {p: [r for r in v if r["verdict"] == "SURVIVES"] for p, v in R.items()}
pub = lambda r: (r["place"], r["rank"]) in PUBLISHED
print("Own cutoffs:")
for p in surv:
    b = [f"{float(r['peak_sigma']):.1f}s {r['peak_db']} dB {r['area_km2']} km2{'*' if pub(r) else ''}"
         for r in surv[p] if r["sign"].startswith("bright")]
    print(f"  {p:14s} candidates {len(R[p]):2d}  survivors {len(surv[p]):2d}  bright: {', '.join(b)}")
two = surv["sif"] + surv["niobe"]
print("Sif+Niobe            ", rate(len(two), ["sif", "niobe"]))
print("  without published  ", rate(sum(not pub(r) for r in two), ["sif", "niobe"]))
print("their two controls   ", rate(len(surv["ctrl_sif"] + surv["ctrl_niobe"]), ["ctrl_sif", "ctrl_niobe"]))
for name, cut in CUTOFFS.items():
    a = [r for p in SITES for r in R[p] if passes(r, cut)]
    c = [r for p in CTRLS for r in R[p] if passes(r, cut)]
    x = [r for r in c if r["place"] != "ctrl_kunapipi"]
    print(f"{name} cutoffs everywhere: sites {rate(len(a), SITES)}; controls {rate(len(c), CTRLS)}; "
          f"controls w/o ctrl_kunapipi {rate(len(x), [p for p in CTRLS if p != 'ctrl_kunapipi'])}; "
          f"published kept {sum(map(pub, a))}/4")
