"""
Four-target summary figure for writeups/four_targets_summary.md.

Top row: the corrected C3 − C1 change map (3 km averaging, after slope + terrain-type correction, Step 4e)
for Kunapipi, Sif, Toci and Niobe on one colour scale, with each study zone and the Step 4f survivors.
Bottom row: noise floor vs averaging size, and how often planted fake flows were found (Step 4f).

Run: python3 tools/summary_figure.py            (needs Steps 4a–4f caches for all four targets; ~1 min)
     python3 tools/summary_figure.py --dump X   (internal: writes one target's map to a temp file)
"""
import csv
import os
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TARGETS = [("kunapipi", "Kunapipi Mons"), ("sif", "Sif Mons"), ("toci", "Toci Tholus"), ("niobe", "Niobe Planitia")]
OUT = os.path.join(HERE, "writeups", "four_targets_summary.png")

# Step 4e/4f numbers (printed by the scripts; Niobe 2026-11-08)
SCALES = [0.6, 1.8, 3.0, 5.4, 9.0]
NOISE = {"kunapipi": [1.10, 0.59, 0.45, 0.33, 0.24],
         "sif": [0.97, 0.44, 0.33, 0.24, 0.16],
         "toci": [0.87, 0.34, 0.23, 0.14, 0.09],
         "niobe": [1.08, 0.50, 0.39, 0.32, 0.21]}
FAKES = ["+4", "+3", "+2", "−2", "−3"]
FOUND = {"kunapipi": [96, 88, 54, 35, 83],
         "sif": [98, 98, 88, 73, 96],
         "toci": [98, 96, 98, 96, 100],
         "niobe": [95, 82, 57, 58, 80]}

# reference categorical slots 1–4 (validated palette), text inks, and a blue–grey–red diverging scale
SERIES = {"kunapipi": "#2a78d6", "sif": "#eb6834", "toci": "#1baf7a", "niobe": "#eda100"}
INK, INK2, MUTED, GRID = "#0b0b0b", "#52514e", "#8a8984", "#e4e3df"
DIV = ["#104281", "#2a78d6", "#86b6ef", "#f0efec", "#f2a3a2", "#e34948", "#9b1c1c"]


def dump(slug, path):
    """Run inside a fresh process (the screener modules read --target at import time)."""
    sys.argv = ["x", "--target", slug]
    sys.path.insert(0, HERE)
    import screener4a_fullres as s4a
    import screener4c_slope_bias_model as s4c
    import screener4e_surface_types as s4e
    z, tf, cm = s4a.load_dem()
    _, _, _, lat, lon = s4a.slope_maps(z, tf, cm)
    e = np.load(os.path.join(s4a.CACHE, "surface_types.npz"))
    r3 = s4c.smooth(e["residual"], e["use"], s4e.K_CAND)
    r3 = np.where(e["use"], r3, np.nan)
    zone = s4a.gc_km(lat, lon) <= s4a.ZONE_KM
    np.savez_compressed(path, r3=r3.astype(np.float32), lat=lat.astype(np.float32), lon=lon.astype(np.float32),
                        zone=zone, clat=s4a.T.lat, clon=s4a.T.lon_east, zkm=s4a.ZONE_KM)


def survivors(slug):
    rows = list(csv.DictReader(open(os.path.join(HERE, "output", slug, "screener4f_candidates.csv"))))
    return [r for r in rows if r.get("verdict", "").upper().startswith("SURVIVES")]


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.colors import LinearSegmentedColormap

    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": MUTED,
                         "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
                         "axes.titlecolor": INK, "axes.titlesize": 10.5})
    cmap = LinearSegmentedColormap.from_list("div", DIV)
    cmap.set_bad("#ffffff")
    fig = plt.figure(figsize=(15, 8.6), facecolor="#fcfcfb")
    gs = fig.add_gridspec(2, 4, height_ratios=[1.15, 1], hspace=0.38, wspace=0.28)
    tmp = tempfile.mkdtemp()
    for k, (slug, name) in enumerate(TARGETS):
        path = os.path.join(tmp, slug + ".npz")
        subprocess.run([sys.executable, __file__, "--dump", slug, path], check=True,
                       stdout=subprocess.DEVNULL)
        d = np.load(path)
        ax = fig.add_subplot(gs[0, k])
        r3 = np.where(d["zone"], d["r3"], np.nan)
        ext = [d["lon"].min(), d["lon"].max(), d["lat"].min(), d["lat"].max()]
        flip = d["lat"][0, 0] < d["lat"][-1, 0]
        im = ax.imshow(r3, cmap=cmap, vmin=-1.2, vmax=1.2, extent=ext, origin="lower" if flip else "upper",
                       interpolation="nearest")
        clat, clon, zkm = float(d["clat"]), float(d["clon"]), float(d["zkm"])
        t = np.linspace(0, 2 * np.pi, 300)
        dlat = np.degrees(zkm / 6051.0)
        ax.plot(clon + dlat * np.sin(t) / np.cos(np.radians(clat)), clat + dlat * np.cos(t), color=MUTED, lw=1, ls="--")
        ax.plot(clon, clat, marker="+", color=INK, ms=9, mew=1.5)
        ax.set_aspect(1 / np.cos(np.radians(clat)))
        pad = dlat * 1.08
        ax.set_xlim(clon - pad / np.cos(np.radians(clat)), clon + pad / np.cos(np.radians(clat)))
        ax.set_ylim(clat - pad, clat + pad)
        for r in survivors(slug):
            ax.plot(float(r["lon_east"]), float(r["lat"]), "o", mfc="none", mec=INK, ms=13, mew=1.6)
        if slug == "sif":
            ax.annotate("published 2024 flow\n= our top 2 outliers", xy=(351.33, 21.74), xytext=(352.05, 22.75),
                        fontsize=8.3, color=INK, bbox=dict(boxstyle="round,pad=0.25", fc="#fcfcfb", ec=MUTED, lw=0.6),
                        arrowprops=dict(arrowstyle="-", color=INK, lw=0.9))
        if slug == "niobe":
            ax.annotate("published 2024 change\n= our 2 bright survivors", xy=(91.6, 21.2), xytext=(91.9, 20.58), ha="center",
                        fontsize=8.3, color=INK, bbox=dict(boxstyle="round,pad=0.25", fc="#fcfcfb", ec=MUTED, lw=0.6),
                        arrowprops=dict(arrowstyle="-", color=INK, lw=0.9))
        n = len(survivors(slug))
        sub = {"kunapipi": "1 survivor; Cycle 2:\nno lasting change",
               "sif": f"{n} survivors; #1–2 =\nSulcanese et al. flow",
               "toci": "0 survivors:\nno change found",
               "niobe": f"{n} survivors; #3–4 =\nSulcanese et al. change"}[slug]
        ax.set_title(f"{name}\n{sub}", loc="left", fontsize=10)
        ax.set_xlabel("longitude (°E)")
        if k == 0:
            ax.set_ylabel("latitude (°)")
        ax.tick_params(labelsize=8)
    cb = fig.colorbar(im, ax=fig.axes[:4], orientation="vertical", fraction=0.015, pad=0.015)
    cb.set_label("C3 − C1 after corrections (dB, 3 km)\nblue = darker in 1992, red = brighter", color=INK2, fontsize=8.5)
    cb.ax.tick_params(labelsize=8)

    ax = fig.add_subplot(gs[1, 0:3])
    w = 0.2
    x = np.arange(len(FAKES))
    for j, (slug, name) in enumerate(TARGETS):
        ax.bar(x + (j - 1.5) * w, FOUND[slug], w - 0.03, color=SERIES[slug], label=name, edgecolor="#fcfcfb", lw=1)
    for j, (slug, _) in enumerate(TARGETS):
        i2 = FAKES.index("−2")
        ax.text(i2 + (j - 1.5) * w, FOUND[slug][i2] + 1.5, f"{FOUND[slug][i2]}", ha="center", fontsize=7.8, color=INK2)
    ax.set_xticks(x, [f"{f} dB" for f in FAKES])
    ax.set_ylim(0, 108)
    ax.set_ylabel("planted fake flows found (%)")
    ax.set_xlabel("brightness change of the planted flow (10–40 km² blobs)")
    ax.set_title("How often would a new flow have been found?", loc="left")
    ax.grid(axis="y", color=GRID, lw=0.7)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=8.5, loc="upper left", ncol=4, bbox_to_anchor=(0, -0.17))
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)

    ax = fig.add_subplot(gs[1, 3])
    for slug, name in TARGETS:
        ax.plot(SCALES, NOISE[slug], color=SERIES[slug], lw=2, marker="o", ms=5, label=name)
        ax.text(9.4, NOISE[slug][-1] + {"kunapipi": 0.04, "niobe": 0.005, "sif": -0.02, "toci": -0.01}.get(slug, 0), name.split()[0], va="center", fontsize=8.3, color=INK2)
    ax.set_xscale("log")
    ax.set_xticks(SCALES, [str(s) for s in SCALES])
    ax.minorticks_off()
    ax.set_xlim(0.5, 15)
    ax.set_ylim(0, 1.2)
    ax.set_xlabel("averaging block (km)")
    ax.set_ylabel("noise floor (dB)")
    ax.set_title("Random 'static' left after all corrections", loc="left")
    ax.grid(color=GRID, lw=0.7)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)

    fig.suptitle("Four Venus sites, Magellan Cycle 1 (1990) vs Cycle 3 (1992)", x=0.07, ha="left",
                 fontsize=13, color=INK, fontweight="bold", y=0.985)
    fig.savefig(OUT, dpi=150, bbox_inches="tight", facecolor=fig.get_facecolor())
    print("wrote", OUT)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--dump":
        dump(sys.argv[2], sys.argv[3])
    else:
        main()
