"""Figures for docs/method.md. Needs matplotlib.

PYTHONPATH=src python scripts/plot_figures.py [spectrum|scales]
"""
import sys
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from marsterrain import look, relief, stats
from marsterrain.params import Settings
from marsterrain.world import World

OUT = Path(__file__).parents[1] / "docs" / "images"
INK, SOFT, BLUE = "#191919", "#666666", "#257de0"
plt.rcParams.update({"font.family": "sans-serif", "font.size": 9, "text.color": INK, "axes.labelcolor": INK, "axes.edgecolor": SOFT, "xtick.color": SOFT, "ytick.color": SOFT,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 0.8, "legend.frameon": False})


def spectrum(count=60):
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.2), sharey=True, layout="constrained")
    for ax, region in zip(axes, ("jezero", "gale")):
        ref = relief.reference(region)
        bins = np.array(ref["psd_bins"])
        real = np.array([w["psd"] for w in ref["windows"]])
        made = np.array([stats.radial_psd(World(Settings(seed=1000 + i, region=region)).window(-128, -128, 256, 256, 1.0).z, 1.0, bins) for i in range(count)])
        f = np.sqrt(bins[1:] * bins[:-1])
        ok = f <= 1 / relief.RELIABLE
        for psd, colour, name, alpha in ((real, SOFT, f"HiRISE ({len(real)} windows)", 0.22), (made, BLUE, f"generated ({count} terrains)", 0.2)):
            low, middle, high = np.percentile(psd[:, ok], [5, 50, 95], axis=0)
            ax.fill_between(1 / f[ok], low, high, color=colour, alpha=alpha, linewidth=0)
            ax.plot(1 / f[ok], middle, color=INK if colour == SOFT else colour, linewidth=2, label=name)
        ax.set(xscale="log", yscale="log", title=region.capitalize(), xlabel="wavelength (m)")
        ax.set_xticks([5, 10, 20, 50, 100, 200], ["5", "10", "20", "50", "100", "200"])
        ax.minorticks_off()
        ax.legend(loc="upper left")
    axes[0].set_ylabel("power spectral density (m⁴)")
    fig.savefig(OUT / "spectrum.png", dpi=200)


def scales(place="DTEEC_005533_1975_005388_1975_A01,-133.30,17.32", n=600):
    world = World(Settings(seed=1, place=place))
    widths = (150, 6e3, 100e3, 1000e3)
    fig, axes = plt.subplots(1, 4, figsize=(7.2, 2.05), layout="constrained")
    for k, (ax, width) in enumerate(zip(axes, widths)):
        dx = width / n
        shade = look.hillshade(world.window(-n // 2, -n // 2, n, n, dx).z, dx)
        low, high = np.percentile(shade, [0.5, 99.5])
        ax.imshow(shade, cmap="gray", vmin=low - 0.15 * (high - low), vmax=high, origin="lower", extent=[-width / 2, width / 2] * 2)
        if k:
            side = max(widths[k - 1], 0.03 * width) / 2
            ax.plot([-side, side, side, -side, -side], [-side, -side, side, side, -side], color="#f47230", linewidth=1)
        name = f"{width:.0f} m" if width < 1e3 else f"{width / 1e3:.0f} km"
        ax.set_title(name, fontsize=9)
        ax.set_xticks([])
        ax.set_yticks([])
        for edge in ax.spines.values():
            edge.set_visible(False)
    fig.savefig(OUT / "scales.png", dpi=250)


if __name__ == "__main__":
    for name in sys.argv[1:] or ("spectrum", "scales"):
        globals()[name]()
