"""Random numbers and smooth noise that depend only on seed, name and position, not on the window that is asked for."""
import zlib
from functools import lru_cache

import numpy as np
from scipy.sparse import csr_array

BLOCK = 32
SPREAD = 151 / 315      # standard deviation of white noise after interpolation with cubic B-splines in two directions


def rng(key, name, *at):
    return np.random.default_rng([*key, zlib.crc32(name.encode()), *(int(a) & 0xFFFFFFFF for a in at)])


@lru_cache(8192)
def _block(key, name, i, j):
    return rng(key, name, i, j).standard_normal((BLOCK, BLOCK))


def lattice(key, name, i, j, rows, columns):
    """Normally distributed numbers on the integer lattice, from row i and column j."""
    out = np.empty((rows, columns))
    for a in range(i // BLOCK, (i + rows - 1) // BLOCK + 1):
        for b in range(j // BLOCK, (j + columns - 1) // BLOCK + 1):
            i0, i1 = max(i, a * BLOCK), min(i + rows, (a + 1) * BLOCK)
            j0, j1 = max(j, b * BLOCK), min(j + columns, (b + 1) * BLOCK)
            out[i0 - i:i1 - i, j0 - j:j1 - j] = _block(key, name, a, b)[i0 - a * BLOCK:i1 - a * BLOCK, j0 - b * BLOCK:j1 - b * BLOCK]
    return out


def bspline(u):
    """First of the four neighbours and their weights. Smooths."""
    i = np.floor(u).astype(int)
    t = u - i
    s = 1 - t
    return i - 1, np.stack([s**3, 3 * t**3 - 6 * t**2 + 4, 3 * s**3 - 6 * s**2 + 4, t**3]) / 6


def catmull(u):
    """The same for a curve through the values."""
    i = np.floor(u).astype(int)
    t = u - i
    return i - 1, np.stack([-t**3 + 2 * t**2 - t, 3 * t**3 - 5 * t**2 + 2, -3 * t**3 + 4 * t**2 + t, t**3 - t**2]) / 2


def resample(a, v, u, kernel=catmull):
    """Values of the grid a at all crossings of the rows v and the columns u."""
    for at in (v, u):
        first, w = kernel(at)
        columns = np.clip(first, 0, len(a) - 4)[:, None] + np.arange(4)
        a = (csr_array((w.T.ravel(), columns.ravel(), np.arange(0, columns.size + 1, 4)), shape=(len(at), len(a))) @ a).T
    return a


def sample(a, v, u):
    """Values of the grid a at single points."""
    (i, p), (j, q) = catmull(v), catmull(u)
    i, j = np.clip(i, 0, a.shape[0] - 4), np.clip(j, 0, a.shape[1] - 4)
    return sum(p[k] * q[m] * a[i + k, j + m] for k in range(4) for m in range(4))


def refine(a):
    """The same cubic B-spline surface from numbers half as far apart. Starts at the second row and column of a."""
    for _ in range(2):
        out = np.empty((2 * len(a) - 5, a.shape[1]))
        out[::2] = (a[:-2] + 6 * a[1:-1] + a[2:]) / 8
        out[1::2] = (a[1:-2] + a[2:-1]) / 2
        a = out.T
    return a


def layers(key, names, x, y, spacing, heights, bounded=False):
    """Sum of smooth noise layers of the given heights on the grid x (columns), y (rows).

    The random numbers of the first layer are spacing apart, those of each further one half as far.
    bounded: the first layer comes without the waves much longer than its spacing.
    """
    count = len(heights)
    fine = spacing / 2**(count - 1)
    u, v = x / fine, y / fine
    # lattice indices that each layer needs: first row, first column, last row, last column
    need = [(int(np.floor(v[0])) - 1, int(np.floor(u[0])) - 1, int(np.floor(v[-1])) + 2, int(np.floor(u[-1])) + 2)]
    for _ in range(count - 1):
        i0, j0, i1, j1 = need[0]
        need.insert(0, (i0 // 2 - 1, j0 // 2 - 1, -(-i1 // 2) + 1, -(-j1 // 2) + 1))
    a = None
    for k, (name, height, (i0, j0, i1, j1)) in enumerate(zip(names, heights, need)):
        if a is not None:
            i, j = 2 * (need[k - 1][0] + 1), 2 * (need[k - 1][1] + 1)
            a = refine(a)[i0 - i:i1 + 1 - i, j0 - j:j1 + 1 - j]
        pad = 2 * (bounded and k == 0)
        b = height * lattice(key, name, i0 - pad, j0 - pad, i1 + 1 - i0 + 2 * pad, j1 + 1 - j0 + 2 * pad) if height else np.zeros((i1 + 1 - i0 + 2 * pad, j1 + 1 - j0 + 2 * pad))
        if pad:
            c = b
            for _ in range(2):
                c = ((c[:-4] + c[4:] + 4 * (c[1:-3] + c[3:-1]) + 6 * c[2:-2]) / 16).T
            b = b[2:-2, 2:-2] - c
        a = b if a is None else a + b
    return resample(a, v - need[-1][0], u - need[-1][1], bspline) / SPREAD


def layer_psd(f, spacing, bounded=False, angles=24):
    """Power spectral density of a single layer of height 1, averaged over all directions."""
    a = (np.arange(angles) + 0.5) * np.pi / 2 / angles
    fx, fy = np.outer(f, np.cos(a)) * spacing, np.outer(f, np.sin(a)) * spacing
    p = (np.sinc(fx) * np.sinc(fy))**8 * spacing**2 / SPREAD**2
    if bounded:
        p = p * (1 - (np.cos(np.pi * fx) * np.cos(np.pi * fy))**4)**2
    return p.mean(1)


def smooth(key, name, x, y, wavelength, octaves=1):
    """Unit variance noise with features of about the given wavelength, each further octave half as long and half as high."""
    spacing, dx = wavelength / 3, x[1] - x[0]
    shown = max(1, sum(spacing / 2**k >= dx for k in range(octaves)))
    heights = 0.5**np.arange(shown) / np.sqrt(sum(0.25**k for k in range(octaves)))
    return layers(key, [f"{name} {k}" for k in range(shown)], x, y, spacing, heights)
