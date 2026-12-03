"""Figure for writeups/false_alarm_note.md: bright survivors at each study site beside its own matched control.
Run: python3 tools/false_alarm_figure.py"""
import csv, os
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUB = {("sif", "1"), ("sif", "2"), ("niobe", "3"), ("niobe", "4")}
PLACES = [("sif", "Sif  (44.5° / 31°)"), ("ctrl_sif", "Sif control"), ("niobe", "Niobe  (44.6° / 25°)"),
          ("ctrl_niobe", "Niobe control"), ("kunapipi", "Kunapipi  (31° / 16°)"), ("ctrl_kunapipi", "Kunapipi control"),
          ("toci", "Toci  (42° / 33°)"), ("ctrl_toci", "Toci control")]
COL = {"published change area": "#d95f02", "other study-site survivor": "#7b8794", "control survivor": "#1b6ca8"}
fig, ax = plt.subplots(figsize=(9.5, 4.6))
ys, seen = [], set()
for i, (p, name) in enumerate(PLACES):
    y = -(i + 0.6 * (i // 2))
    ys.append(y)
    with open(f"{ROOT}/output/{p}/screener4f_candidates.csv") as f:
        b = [c for c in csv.DictReader(f) if c["verdict"] == "SURVIVES" and c["sign"].startswith("bright")]
    for c in b:
        k = ("control survivor" if p.startswith("ctrl") else
             "published change area" if (p, c["rank"]) in PUB else "other study-site survivor")
        ax.plot(float(c["peak_sigma"]), y, "o", color=COL[k], ms=10, mec="white", mew=1.5, label=None if k in seen else k)
        seen.add(k)
    if not b:
        ax.text(3.3, y, "none", va="center", fontsize=9, color="#666")
    print(name, sorted(float(c["peak_sigma"]) for c in b))
ax.set_yticks(ys, [n for _, n in PLACES]); ax.tick_params(axis="y", length=0)
ax.set_xlim(3.2, 9.2); ax.set_ylim(min(ys) - 0.7, 0.7)
ax.set_xlabel("strength of the brightening (peak, in units of the place's own noise, σ)")
ax.spines[["top", "right", "left"]].set_visible(False); ax.grid(axis="y", color="#eee"); ax.set_axisbelow(True)
ax.legend(loc="upper center", bbox_to_anchor=(0.4, -0.16), ncol=3, frameon=False, fontsize=9)
ax.set_title("Bright patches that pass every filter, each site beside its matched control", fontsize=11, loc="left")
fig.tight_layout(); fig.savefig(f"{ROOT}/writeups/false_alarm_note.png", dpi=150)
