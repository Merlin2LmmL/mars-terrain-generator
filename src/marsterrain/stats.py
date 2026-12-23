"""Roughness statistics that are compared between real and generated terrain."""
import numpy as np


def structure_function(z, res, lags):
    """RMS height difference for each lag (in cells), along both axes. NaN cells are skipped."""
    out = []
    for lag in lags:
        d = np.concatenate([(z[lag:] - z[:-lag]).ravel(), (z[:, lag:] - z[:, :-lag]).ravel()])
        d = d[np.isfinite(d)]
        out.append(np.sqrt(np.mean(d**2)) if d.size else np.nan)
    return np.array(out)


def slopes_deg(z, res):
    gy, gx = np.gradient(z, res)
    return np.degrees(np.arctan(np.hypot(gx, gy)))


def plane(z):
    """Best fitting plane and its gradient per cell along x and y."""
    y, x = np.indices(z.shape)
    a = np.c_[x.ravel(), y.ravel(), np.ones(z.size)]
    coef, *_ = np.linalg.lstsq(a, z.ravel(), rcond=None)
    return (a @ coef).reshape(z.shape), coef[:2]


def detrend(z):
    return z - plane(z)[0]


def psd_bins(size, fmax, n=14):
    return np.geomspace(1.0 / size, fmax, n + 1)


def radial_psd(z, res, bins):
    """Mean power spectral density (m^4) in radial frequency bins. The plane is removed and a Hann window applied."""
    n = z.shape[0]
    w = np.outer(np.hanning(n), np.hanning(n))
    f2 = np.abs(np.fft.fft2(detrend(z) * w))**2 * res**2 / np.sum(w**2)
    k = np.fft.fftfreq(n, res)
    f = np.hypot(*np.meshgrid(k, k))
    which = np.digitize(f.ravel(), bins) - 1
    ok = (which >= 0) & (which < len(bins) - 1)
    total = np.bincount(which[ok], f2.ravel()[ok], len(bins) - 1)
    count = np.bincount(which[ok], minlength=len(bins) - 1)
    return np.where(count > 0, total / np.maximum(count, 1), np.nan)
