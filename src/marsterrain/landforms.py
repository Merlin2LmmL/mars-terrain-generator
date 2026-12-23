"""Bedrock layers, slabs, craters and sand. Everything in metres on Mars."""
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

from . import relief
from .relief import smooth_noise


def smoothstep(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def soft_max(a, b, width):
    """max(a, b) with a rounded transition of the given height."""
    h = np.clip(0.5 + 0.5 * (a - b) / width, 0, 1)
    return b + (a - b) * h + width * h * (1 - h)


def ledges(z, res, height, amount, rng):
    """Turns part of the hillsides into steps, as harder layers do when softer ones erode.

    Returns the new surface and how strongly each cell belongs to a step (0..1).
    """
    n = z.shape[0]
    if height <= 0 or amount <= 0:
        return z, np.zeros_like(z)
    low = gaussian_filter(z, 3.0 / res)
    ragged = 0.10 * smooth_noise(n, res, 7.0, rng, 3)
    layer = height * (1 + 0.25 * smooth_noise(n, res, 60.0, rng))
    u = low / layer + ragged + rng.uniform()
    frac = u - np.floor(u)
    riser = 0.035
    where = smoothstep((smooth_noise(n, res, 28.0, rng, 2) - (0.9 - 1.8 * amount)) / 0.35)
    step = smoothstep((frac - 0.5) / riser + 0.5) - frac
    out = z + where * layer * step
    return out, where * np.exp(-((frac - 0.5) / (3 * riser))**2)


def slabs(bed, res, size, rng, where):
    """Breaks the bed into flat, slightly tilted plates with cracks in the cells marked by where."""
    n = bed.shape[0]
    out = bed.copy()
    if not where.any():
        return out
    extent = n * res
    m = int(np.ceil(extent / size)) + 4
    g = (np.indices((m, m)).reshape(2, -1).T - 1.5 + rng.uniform(-0.48, 0.48, (m * m, 2))) * size
    warp = 0.18 * size
    wx, wy = warp * smooth_noise(n, res, 5 * size, rng, 2), warp * smooth_noise(n, res, 5 * size, rng, 2)
    iy, ix = np.nonzero(where)
    p = np.c_[iy * res + wy[iy, ix], ix * res + wx[iy, ix]]
    d, i = cKDTree(g).query(p, k=2, workers=relief.WORKERS)
    near = i[:, 0]
    offset = rng.normal(0, 0.035, len(g))
    at = np.clip((g / res).round().astype(int), 0, n - 1)
    slope = np.stack(np.gradient(gaussian_filter(bed, size / res), res), -1)[at[:, 0], at[:, 1]]
    tilt = 0.6 * slope + rng.normal(0, np.tan(np.radians(2.5)), (len(g), 2))
    level = bed[at[:, 0], at[:, 1]]
    crack = 0.14 * np.exp(-((d[:, 1] - d[:, 0]) / 0.09)**1.5)
    out[iy, ix] = level[near] + offset[near] + np.sum((p - g[near]) * tilt[near], 1) - crack
    return out


def draw_craters(extent, per_hectare, wear, rng, big=0, dmin=3.0, dmax=45.0):
    """Diameters follow N(>D) ~ D^-2, plus one big crater near the middle. Rows of x, y, diameter, wear."""
    rate = per_hectare * (extent / 100)**2 * (dmin / 5)**-2
    count = rng.poisson(rate)
    u = rng.uniform((dmin / dmax)**2, 1, count)
    d = dmin / np.sqrt(u)
    w = rng.beta(1 + 6 * wear, 1 + 6 * (1 - wear), count)
    table = np.c_[rng.uniform(0, extent, (count, 2)), d, w]
    if big:
        table = np.r_[[[*rng.uniform(0.3 * extent, 0.7 * extent, 2), big, wear]], table]
    return table


def crater_depth(d, wear):
    """0.2 of the diameter when fresh, about 0.01 when worn down (Homestead Hollow: 27 m wide, 0.3 m deep)."""
    return d * (0.19 * (1 - wear)**1.5 + 0.011)


def craters(n, res, table, rng):
    """Height change and closeness to a sharp rim (0..1)."""
    dz, rim = np.zeros((n, n)), np.zeros((n, n))
    for cx, cy, d, wear in table:
        r0 = d / 2
        reach = 2.6 * r0
        i0, i1 = max(0, int((cy - reach) / res)), min(n, int((cy + reach) / res) + 2)
        j0, j1 = max(0, int((cx - reach) / res)), min(n, int((cx + reach) / res) + 2)
        if i0 >= i1 or j0 >= j1:
            continue
        y, x = np.mgrid[i0:i1, j0:j1] * res
        a = np.arctan2(y - cy, x - cx)
        shape = 1 + sum(rng.normal(0, 0.05 / np.sqrt(m)) * np.cos(m * a + rng.uniform(0, 6.3)) for m in range(2, 7))
        r = np.hypot(x - cx, y - cy) / (r0 * shape)
        depth, height = crater_depth(d, wear), 0.04 * d * (1 - wear)**2
        inside = -depth + (depth + height) * r**(2 + wear)
        outside = height * np.maximum(r, 1)**-3 * smoothstep((2.6 - r) / 1.2)
        dz[i0:i1, j0:j1] += np.where(r < 1, inside, outside)
        rim[i0:i1, j0:j1] = np.maximum(rim[i0:i1, j0:j1], (1 - wear) * np.exp(-((r - 1.05) / 0.25)**2))
    return dz, rim


def fill_level(bed, res, reach, share):
    """Smooth surface that covers the given share of the bed, hollows first."""
    level = gaussian_filter(bed, reach / res, mode="nearest")
    if share <= 0:
        return np.full_like(bed, -1e9)
    return level + np.quantile(bed - level, min(share, 0.999))


def ripples(n, res, wavelength, height, wind_deg, rng):
    """Sharp-crested sand ripples across the wind, with bends and forks. Height 0..height."""
    y, x = np.mgrid[0:n, 0:n] * res
    a = np.radians(wind_deg)
    along = x * np.cos(a) + y * np.sin(a)
    bend = 0.16 * smooth_noise(n, res, 5 * wavelength, rng, 2) + 0.7 * smooth_noise(n, res, 30 * wavelength, rng)

    def crests(shift, stretch):
        p = along / (wavelength * stretch) + bend + shift
        p = p - np.floor(p)
        up = np.where(p < 0.62, p / 0.62, (1 - p) / 0.38)      # gentle windward, steeper lee side
        return up**1.4

    mix = smoothstep(smooth_noise(n, res, 9 * wavelength, rng) * 2 + 0.5)
    pattern = mix * crests(0, 1) + (1 - mix) * crests(0.37, 1.18)
    patch = 0.75 + 0.25 * np.clip(smooth_noise(n, res, 12 * wavelength, rng), -1.5, 1.5) / 1.5
    return height * pattern * patch
