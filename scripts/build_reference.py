"""Measures roughness of real Mars windows and writes src/marsterrain/data/reference_<region>.json.

python scripts/build_reference.py jezero 77.45 18.44
Every third model is held out: the generator is fitted to the rest and later tested against these.
"""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from marsterrain import hirise, stats

SIZE, PER_MODEL, REACH = 256.0, 40, 0.25    # m, windows, degrees around the centre
LAGS = [1, 2, 4, 8, 16, 32, 64]

region, lon, lat = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
near = sorted(f[0] for f in hirise.catalog() if hirise.grid_spacing(f[0]) == 1.0
              and f[1] - REACH <= lon <= f[3] + REACH and f[2] - REACH <= lat <= f[4] + REACH)
bins = stats.psd_bins(SIZE, 0.5)


def measure(job):
    i, product = job
    windows = []
    for z, res, col, row in hirise.random_windows(product, SIZE, PER_MODEL, np.random.default_rng([2026, i])):
        # smooth facets are matching failures, not terrain
        flat = float(np.mean(np.abs(np.diff(z, 2, axis=0)) < 1e-4))
        s = stats.slopes_deg(z, res)
        c = stats.detrend(z)
        windows.append(dict(
            model=product, col=col, row=row, held_out=i % 3 == 2, flat=round(flat, 4),
            psd=[float(f"{v:.5g}") for v in stats.radial_psd(z, res, bins)],
            rms=[round(float(v), 5) for v in stats.structure_function(z, res, LAGS)],
            slope=[round(float(v), 3) for v in np.percentile(s, [5, 25, 50, 75, 90, 95, 99])],
            steep=[round(float(np.mean(s > t)), 5) for t in (10, 15, 20, 30)],
            tilt=round(float(np.hypot(*stats.plane(z)[1]) / res), 5),
            relief=round(float(np.ptp(z)), 2), skew=round(float(np.mean(c**3) / np.mean(c**2)**1.5), 3)))
    print(product, len(windows), flush=True)
    return windows


with ThreadPoolExecutor(4) as pool:
    windows = [w for part in pool.map(measure, enumerate(near)) for w in part]
out = Path(__file__).parents[1] / "src/marsterrain/data" / f"reference_{region}.json"
out.write_text(json.dumps(dict(region=region, lon=lon, lat=lat, size_m=SIZE, lags_m=LAGS, psd_bins=[round(float(b), 6) for b in bins],
                               slope_percentiles=[5, 25, 50, 75, 90, 95, 99], steep_over_deg=[10, 15, 20, 30],
                               source="HiRISE DTM, NASA/USGS, doi:10.5066/P9VQTS7V", windows=windows)))
print(out, len(windows), "windows,", sum(w["held_out"] for w in windows), "held out")
