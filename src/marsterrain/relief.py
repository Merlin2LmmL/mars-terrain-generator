"""Large-scale shape: random fields with the roughness of real Mars windows."""
import json
from functools import lru_cache
from importlib import resources

import numpy as np
from scipy import fft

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
    s = s[:components] / np.sqrt(len(logp) - 1)
    draw = np.clip(rng.standard_normal(components), -2, 2)
    p = np.exp(mean + (draw * s) @ vt[:components])
    f = np.sqrt(bins[1:] * bins[:-1])
    ok = f <= 1 / RELIABLE
    return f[ok], p[ok]


def synth_field(freq, psd, n, res, rng, fmax=None):
    """Gaussian field of n x n cells whose spectrum follows (freq, psd), continued as a power law on both ends."""
    size = fft.next_fast_len(int(max(n * 1.3, 0.8 / freq[0] / res)))
    k = fft.fftfreq(size, res)
    kr = fft.rfftfreq(size, res)
    f = np.hypot(k[:, None], kr[None, :])
    f[0, 0] = freq[0]
    lf, lp = np.log(freq), np.log(psd)
    tail = np.polyfit(lf[-4:], lp[-4:], 1)[0]
    logf = np.log(f)
    target = np.interp(logf, lf, lp)
    high = logf > lf[-1]
    target[high] = lp[-1] + tail * (logf[high] - lf[-1])
    amp = np.exp(target / 2)
    amp[f < freq[0] * 0.7] = 0
    if fmax:
        amp *= np.exp(-(f / fmax)**4)
    noise = fft.rfft2(rng.standard_normal((size, size)), workers=-1)
    z = fft.irfft2(noise * amp / res, s=(size, size), workers=-1)
    return z[:n, :n]


def smooth_noise(n, res, wavelength, rng, octaves=1):
    """Unit-variance noise with features of about the given wavelength (m)."""
    f0 = 1 / wavelength
    size = fft.next_fast_len(int(n + 2 * wavelength / res))
    f = np.hypot(fft.fftfreq(size, res)[:, None], fft.rfftfreq(size, res)[None, :])
    amp = sum(0.5**i * 2.0**-i * np.exp(-((f - f0 * 2**i) / (0.6 * f0 * 2**i))**2) for i in range(octaves))
    z = fft.irfft2(fft.rfft2(rng.standard_normal((size, size)), workers=-1) * amp, s=(size, size), workers=-1)
    return ((z - z.mean()) / z.std())[:n, :n]
