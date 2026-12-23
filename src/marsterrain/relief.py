"""Large-scale shape: noise layers with the roughness of real Mars windows."""
import json
from functools import lru_cache
from importlib import resources

import numpy as np
from scipy.optimize import nnls

from .noise import layer_psd
from .stats import radial_psd, structure_function

SMOOTH = 1.0        # m; measured shapes are kept above about 4 m
RELIABLE = 5.0      # m; the HiRISE models are smoothed below this wavelength
LONGEST = 128.0     # m between the random numbers of the longest waves
SHORTEST = 0.05


@lru_cache
def reference(region):
    return json.loads(resources.files("marsterrain").joinpath(f"data/reference_{region}.json").read_text())


def draw_spectrum(region, rng, components=3):
    """One plausible spectrum: mean and main variations of the fitted (not held out) windows."""
    ref = reference(region)
    bins = np.array(ref["psd_bins"])
    logp = np.log([w["psd"] for w in ref["windows"] if not w["held_out"]])
    mean = logp.mean(0)
    _, s, vt = np.linalg.svd(logp - mean, full_matrices=False)
    vt = vt * np.sign(vt[np.arange(len(vt)), np.abs(vt).argmax(1)])[:, None]     # the sign depends on the maths library otherwise
    s = s[:components] / np.sqrt(len(logp) - 1)
    draw = np.clip(rng.standard_normal(components), -2, 2)
    p = np.exp(mean + (draw * s) @ vt[:components])
    f = np.sqrt(bins[1:] * bins[:-1])
    ok = f <= 1 / RELIABLE
    return f[ok], p[ok]


def draw_tilt(region, psd, rng):
    """Overall gradient (dx, dy) of a real window about as rough as the drawn spectrum, turned to a random direction.

    Steep places are rougher (correlation 0.7 to 0.8), so the two are not drawn independently.
    """
    windows = [w for w in reference(region)["windows"] if not w["held_out"]]
    rough = [np.mean(np.log(w["psd"][:len(psd)])) for w in windows]
    near = np.argsort(np.abs(rough - np.mean(np.log(psd))))[:len(windows) // 8]
    a = rng.uniform(0, 2 * np.pi)
    return windows[rng.choice(near)]["tilt"] * np.array([np.cos(a), np.sin(a)])


def power_law(freq, psd):
    """Power spectral density as a function: the measured values, continued as a power law towards short waves."""
    lf, lp = np.log(freq), np.log(psd)
    tail = np.polyfit(lf[-4:], lp[-4:], 1)[0]

    def density(f):
        x = np.log(f)
        return np.exp(np.where(x > lf[-1], lp[-1] + tail * (x - lf[-1]), np.interp(x, lf, lp)))
    return density


def octaves(density, longest=LONGEST, shortest=SHORTEST):
    """Spacings and heights of noise layers whose sum has the given power spectral density."""
    spacing = longest / 2.0**np.arange(int(np.log2(longest / shortest)) + 1)
    f = np.geomspace(0.35 / longest, 0.3 / spacing[-1], 5 * len(spacing))
    share = np.stack([layer_psd(f, h, k == 0) for k, h in enumerate(spacing)], 1) / density(f)[:, None]
    return [(h, np.sqrt(p)) for h, p in zip(spacing, nnls(share, np.ones(len(f)))[0])]


@lru_cache
def slope_law(region):
    """How rough the ground is on slopes: mean log power = a + b log(slope), scatter, and the measured range of slopes."""
    windows = [w for w in reference(region)["windows"] if not w["held_out"]]
    count = np.sum(np.sqrt(np.array(reference(region)["psd_bins"])[1:] * np.array(reference(region)["psd_bins"])[:-1]) <= 1 / RELIABLE)
    slope = np.log([w["tilt"] for w in windows])
    rough = np.array([np.mean(np.log(w["psd"][:count])) for w in windows])
    b, a = np.polyfit(slope, rough, 1)
    return a, b, np.std(rough - a - b * slope), np.exp(np.percentile(slope, [2, 98]))


def missing_detail(z):
    """Power spectral density of the waves that a model with a 1 m grid cannot show.

    They continue the power law that the place itself follows between 5 m and 30 m.
    """
    bins = np.geomspace(1 / 30, 1 / RELIABLE, 7)
    f, p = np.sqrt(bins[1:] * bins[:-1]), radial_psd(z, 1.0, bins)
    ok = np.isfinite(p)
    tail, level = np.polyfit(np.log(f[ok]), np.log(p[ok]), 1)
    return lambda f: np.exp(level + tail * np.log(f)) * np.maximum(1 - np.exp(-4 * (np.pi * SMOOTH * f)**2), 1e-3)


def compare(t, region):
    """Roughness of a terrain against all real windows of the region, for 4 m to 32 m on Mars."""
    ref = reference(region)
    k = max(1, int(round(1 / (t.res * t.settings.scale))))
    n = t.z.shape[0] // k
    z = t.z[:n * k, :n * k].astype(float).reshape(n, k, n, k).mean((1, 3)) * t.settings.scale
    cell = k * t.res * t.settings.scale
    out = {}
    for lag in (4, 8, 16, 32):
        step = int(round(lag / cell))
        if step >= n // 2:
            continue
        real = [w["rms"][ref["lags_m"].index(lag)] for w in ref["windows"]]
        lo, hi = np.percentile(real, [2.5, 97.5])
        value = structure_function(z, cell, [step])[0]
        out[f"{lag} m"] = dict(value=round(float(value), 3), low=round(float(lo), 3), high=round(float(hi), 3), inside=bool(lo <= value <= hi))
    return out