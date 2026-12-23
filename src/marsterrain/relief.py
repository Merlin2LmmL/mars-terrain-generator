"""Large-scale shape: random fields with the roughness of real Mars windows."""
import json
from functools import lru_cache
from importlib import resources

import numpy as np
from scipy import fft
from scipy.ndimage import gaussian_filter, map_coordinates

from .stats import plane, radial_psd, structure_function

WORKERS = -1        # threads for the transforms; batches use one per process
SMOOTH = 1.0        # m; measured shapes are kept above about 4 m
WINDOW = 256.0      # m; size of the real windows
RELIABLE = 5.0      # m; the HiRISE models are smoothed below this wavelength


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


def level_for_slope(region, psd, slope, rng):
    """Factor that makes a spectrum as rough as a real window with about the given slope."""
    windows = [w for w in reference(region)["windows"] if not w["held_out"]]
    near = np.argsort(np.abs(np.log([w["tilt"] for w in windows]) - np.log(max(slope, 1e-3))))[:len(windows) // 8]
    return np.exp(np.mean(np.log(windows[rng.choice(near)]["psd"][:len(psd)])) - np.mean(np.log(psd)))


def domain(length, n, res):
    """Cells per side of a periodic domain of at least the given length. n x res fits in, and it splits evenly for coarse previews."""
    return 12 * fft.next_fast_len(int(np.ceil(max(length / res, n) / 12)))


def random_waves(m, rng):
    """Complex amplitudes of all waves on an m x m domain (rfft2 layout, mean power 1).

    Drawn from long to short waves in shells, so a finer grid adds detail and keeps the rest.
    """
    seeds = rng.integers(2**63, size=16)
    half = m // 2
    c = np.zeros((m, half + 1), complex)
    lo, hi = 0, 1
    for seed in seeds:
        draw = np.random.default_rng(seed).standard_normal((2, 2 * hi, hi)) / np.sqrt(2)
        i = np.arange(-hi, hi)
        ok = np.abs(i) < half
        j = min(hi, half)
        block = (draw[0] + 1j * draw[1])[ok][:, :j]
        new = np.maximum(np.abs(i[ok])[:, None], np.arange(j)[None]) >= lo
        rows = i[ok] % m
        c[rows, :j] = np.where(new, block, c[rows, :j])
        if hi >= half:
            break
        lo, hi = hi, 2 * hi
    k = np.arange(1, half)
    c[m - k, 0] = np.conj(c[k, 0])
    c[0, 0] = 0
    return c


def field(amplitude, m, n, res, rng):
    """n x n cells of the periodic field with sqrt(power spectral density) = amplitude(frequency)."""
    f = np.hypot(fft.fftfreq(m, res)[:, None], fft.rfftfreq(m, res)[None, :])
    f[0, 0] = f[0, 1]
    return fft.irfft2(random_waves(m, rng) * amplitude(f) * (m / res), s=(m, m), workers=WORKERS)[:n, :n]


def synth_field(freq, psd, n, res, rng, coarse=1):
    """Gaussian field whose spectrum follows (freq, psd), continued as a power law towards short waves.

    The spectra were measured after removing the tilt of each window, so the tilt over one window is removed here too.

    coarse: draws the field of an n x n grid with spacing res only at every coarse-th cell.
    """
    lf, lp = np.log(freq), np.log(psd)
    tail = np.polyfit(lf[-4:], lp[-4:], 1)[0]

    def amplitude(f):
        logf = np.log(f)
        p = np.where(logf > lf[-1], lp[-1] + tail * (logf - lf[-1]), np.interp(logf, lf, lp))
        return np.where(f < freq[0] * 0.7, 0, np.exp(p / 2))

    m = domain(1.3 * max(n * res, WINDOW), n, res)
    cell, small = res * coarse, (n - 1) // coarse + 1
    wide = max(small, int(WINDOW / cell))
    z = field(amplitude, m // coarse, wide, cell, rng)
    k = max(1, int(1 / cell))
    gx, gy = plane(z[:int(WINDOW / cell):k, :int(WINDOW / cell):k])[1] / k
    i = np.arange(small)
    return z[:small, :small] - gx * i[None, :] - gy * i[:, None]


def real_base(s, full, res, coarse, rng):
    """Shape of a real place: measured waves stay, shorter ones than the model can show are added.

    The added ones continue the power law that the place itself follows between 5 m and 30 m.
    Returns heights and a mask of interpolated cells.
    """
    from .hirise import place
    margin = 10.0
    size = (full - 1) * res
    z, gaps = place(*s.location(), size + 2 * margin)
    n = (full - 1) // coarse + 1
    at = np.meshgrid(*[margin + np.arange(n) * res * coarse] * 2, indexing="ij")
    base = map_coordinates(gaussian_filter(z, SMOOTH), at, order=3)
    bins = np.geomspace(1 / 30, 1 / RELIABLE, 7)
    f, p = np.sqrt(bins[1:] * bins[:-1]), radial_psd(z, 1.0, bins)
    ok = np.isfinite(p)
    tail, level = np.polyfit(np.log(f[ok]), np.log(p[ok]), 1)

    def amplitude(f):
        kept = np.exp(-2 * (np.pi * SMOOTH * f)**2)
        return np.exp((level + tail * np.log(f)) / 2) * np.sqrt(1 - kept**2) * (f > 1 / 12)

    m = domain(1.3 * size, full, res)
    fine = field(amplitude, m // coarse, n, res * coarse, rng)
    return base - base.min() + fine, map_coordinates(gaps.astype(float), at, order=0) > 0.5


def smooth_noise(n, res, wavelength, rng, octaves=1):
    """Unit-variance noise with features of about the given wavelength (m)."""
    f0 = 1 / wavelength

    def amplitude(f):
        return sum(0.25**i * np.exp(-((f - f0 * 2**i) / (0.6 * f0 * 2**i))**2) for i in range(octaves)) / f0

    # the domain length must not depend on the grid spacing
    length = 12 * np.ceil(((n - 1) * res + 2 * wavelength) / 12)
    m = 2 * fft.next_fast_len(int(np.ceil(length / res / 2)))
    z = field(amplitude, m, n, length / m, rng)
    total = np.hypot(fft.fftfreq(256, 1 / (16 * f0))[:, None], fft.fftfreq(256, 1 / (16 * f0))[None, :])
    return z / np.sqrt(np.sum(amplitude(total)**2) * (16 * f0 / 256)**2)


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
