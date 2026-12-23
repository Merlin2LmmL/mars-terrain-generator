"""Compares generated terrain with real windows that were not used for fitting.

python scripts/validate.py [region] [count] [preset]       writes docs/validation_<region>.md
Only wavelengths above 4 m are compared: below that the HiRISE models show no detail.
"""
import sys
from pathlib import Path

import numpy as np

from marsterrain import relief, stats, terrain
from marsterrain.cli import pool
from marsterrain.params import Settings

LAGS = [4, 8, 16, 32, 64]


def measure(job):
    region, preset, seed = job
    t = terrain.generate(Settings.preset(preset, seed=seed, region=region, size=52, res=0.04, task=True))
    k = 5       # 0.2 m to 1 m on Mars
    n = 256 * k
    z = t.z[:n, :n].astype(float).reshape(256, k, 256, k).mean((1, 3)) * t.settings.scale
    c = stats.detrend(z)
    row = {f"height difference over {lag} m": v for lag, v in zip(LAGS, stats.structure_function(z, 1.0, LAGS))}
    return row | {"relief of the window": np.ptp(z), "skewness": np.mean(c**3) / np.mean(c**2)**1.5}, len(t.info["rejected"])


def real_rows(ref, held_out):
    at = [ref["lags_m"].index(lag) for lag in LAGS]
    return {(w["model"], i): {f"height difference over {lag} m": w["rms"][a] for lag, a in zip(LAGS, at)}
            | {"relief of the window": w["relief"], "skewness": w["skew"]} for i, w in enumerate(ref["windows"]) if w["held_out"] == held_out}


def main(region="jezero", count="60", preset="mixed"):
    ref = relief.reference(region)
    with pool() as workers:
        rows, rejected = zip(*workers.map(measure, [(region, preset, 1000 + i) for i in range(int(count))]))
    fitted, held = real_rows(ref, False), real_rows(ref, True)
    lines = [f"# Generated terrain against real terrain: {region}", "",
             f"{count} generated terrains (preset `{preset}`, 256 x 256 m on Mars) against {len(held)} real windows from "
             f"{len({k[0] for k in held})} HiRISE models that were not used for fitting ({len(fitted)} windows from {len({k[0] for k in fitted})} models were). "
             f"{sum(rejected)} terrains were rejected because no suitable task was found.", "",
             "Columns: median and 5-95 % range. *Inside*: share of generated terrains within the 2.5-97.5 % range of all real windows (95 % would be perfect).", "",
             "| Quantity | real, used for fitting | real, held out | generated | inside |", "|---|---|---|---|---|"]
    ok = True
    for key in rows[0]:
        g, h = np.array([r[key] for r in rows]), np.array([r[key] for r in held.values()])
        f = np.array([r[key] for r in fitted.values()])
        everything = np.r_[h, f]
        lo, hi = np.percentile(everything, [2.5, 97.5])
        inside = np.mean((g >= lo) & (g <= hi))
        ok &= inside >= 0.8
        show = lambda a: f"{np.median(a):.2f} ({np.percentile(a, 5):.2f} to {np.percentile(a, 95):.2f})"
        lines.append(f"| {key}{'' if key == 'skewness' else ' (m)'} | {show(f)} | {show(h)} | {show(g)} | {100 * inside:.0f} % |")
    lines += ["", "Real places differ from each other: compare the two real columns before judging the generated one. "
              "Shapes smaller than 4 m are not tested here."]
    out = Path(__file__).parents[1] / "docs" / f"validation_{region}.md"
    out.write_text("\n".join(lines) + "\n")
    print("\n".join(lines[6:-2]), "\nall above 80 %" if ok else "\nNOT all above 80 %")


if __name__ == "__main__":
    main(*sys.argv[1:])
