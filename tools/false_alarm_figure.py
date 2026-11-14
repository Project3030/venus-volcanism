"""Figure for writeups/false_alarm_note.md: bright survivors at study sites and controls, ranked by strength.
Run: python3 tools/false_alarm_figure.py"""
import csv, os
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITES = ["sif", "niobe", "kunapipi", "toci"]; PUB = {("sif", "1"), ("sif", "2"), ("niobe", "3"), ("niobe", "4")}
rows = {"published change areas (Sif, Niobe)": [], "other study-site survivors": [], "control survivors (no reported change)": []}
for s in SITES + ["ctrl_" + x for x in SITES]:
    for c in csv.DictReader(open(f"{ROOT}/output/{s}/screener4f_candidates.csv")):
        if c["verdict"] != "SURVIVES" or not c["sign"].startswith("bright"): continue
        k = ("control survivors (no reported change)" if s.startswith("ctrl") else
             "published change areas (Sif, Niobe)" if (s, c["rank"]) in PUB else "other study-site survivors")
        rows[k].append((float(c["peak_sigma"]), f"{s.replace('ctrl_', 'control ').title()} #{c['rank']}"))
col = {"published change areas (Sif, Niobe)": "#d95f02", "other study-site survivors": "#7b8794", "control survivors (no reported change)": "#1b6ca8"}
fig, ax = plt.subplots(figsize=(9.5, 3.4))
for i, (k, v) in enumerate(rows.items()):
    y = 2 - i
    ax.plot([x for x, _ in v], [y]*len(v), "o", color=col[k], ms=10, mec="white", mew=1.5)
    ax.text(3.2, y + 0.28, f"{k}  (n = {len(v)})", fontsize=10, color="#222")
top = max(rows["control survivors (no reported change)"])
ax.annotate(f"strongest control: {top[0]:g}σ", (top[0], 0), (top[0], -0.62), ha="center", fontsize=9, color="#222",
            arrowprops=dict(arrowstyle="-", color="#888", lw=0.8))
ax.set_ylim(-0.9, 2.7); ax.set_xlim(3.2, 9.2); ax.set_yticks([])
ax.set_xlabel("strength of the brightening (peak, in units of the site's own noise, σ)")
ax.spines[["top", "right", "left"]].set_visible(False)
ax.set_title("Bright patches that pass every filter: claimed changes and quiet ground overlap", fontsize=11, loc="left")
fig.tight_layout(); fig.savefig(f"{ROOT}/writeups/false_alarm_note.png", dpi=150)
print({k: sorted(x for x, _ in v) for k, v in rows.items()})
