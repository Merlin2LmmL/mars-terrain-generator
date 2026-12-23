"""Bedrock layers, slabs, craters and sand. Everything in metres on Mars."""
import numpy as np

from .noise import lattice


def smoothstep(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def soft_max(a, b, width):
    """max(a, b) with a rounded transition of the given height."""
    h = np.clip(0.5 + 0.5 * (a - b) / width, 0, 1)
    return b + (a - b) * h + width * h * (1 - h)


def ledges(z, low, height, amount, shift, noise):
    """Turns part of the hillsides into steps, as harder layers do when softer ones erode.

    low: smoothed surface. Returns the new surface and how strongly each cell belongs to a step (0..1).
    """
    if height <= 0 or amount <= 0:
        return z, np.zeros_like(z)
    layer = height * (1 + 0.25 * noise("layer thickness", 60.0))
    u = low / layer + 0.10 * noise("ragged", 7.0, 3) + shift
    frac = u - np.floor(u)
    riser = 0.035
    where = smoothstep((noise("ledges", 28.0, 2) - (0.9 - 1.8 * amount)) / 0.35)
    step = smoothstep((frac - 0.5) / riser + 0.5) - frac
    return z + where * layer * step, where * np.exp(-((frac - 0.5) / (3 * riser))**2)


def slabs(bed, x, y, size, key, where, noise, flat):
    """Breaks the bed into flat, slightly tilted plates with cracks in the cells marked by where.

    flat(x, y): height of the smoothed bed at single points.
    """
    out = bed.copy()
    if not where.any():
        return out
    iy, ix = np.nonzero(where)
    warp = 0.18 * size
    px = x[ix] + warp * noise("crack bends x", 5 * size, 2)[iy, ix]
    py = y[iy] + warp * noise("crack bends y", 5 * size, 2)[iy, ix]
    a, b = np.floor(py / size).astype(int), np.floor(px / size).astype(int)
    a0, b0 = a.min() - 1, b.min() - 1
    shape = a.max() + 2 - a0, b.max() + 2 - b0
    draw = lambda name: lattice(key, name, a0, b0, *shape)
    cy = (np.arange(a0, a0 + shape[0])[:, None] + 0.5 + np.clip(0.28 * draw("plate y"), -0.48, 0.48)) * size
    cx = (np.arange(b0, b0 + shape[1])[None, :] + 0.5 + np.clip(0.28 * draw("plate x"), -0.48, 0.48)) * size
    near = np.full(len(px), np.inf)
    second, plate = near.copy(), np.zeros(len(px), int)
    a, b = a - a0, b - b0
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            k = (a + i) * shape[1] + b + j
            d = (px - cx.ravel()[k])**2 + (py - cy.ravel()[k])**2
            closer = d < near
            second = np.where(closer, near, np.minimum(second, d))
            plate[closer] = k[closer]
            near = np.where(closer, d, near)
    h, tilt = 0.4, np.tan(np.radians(2.5))
    east = 0.6 * (flat(cx + h, cy) - flat(cx - h, cy)) / (2 * h) + tilt * draw("plate tilt x")
    north = 0.6 * (flat(cx, cy + h) - flat(cx, cy - h)) / (2 * h) + tilt * draw("plate tilt y")
    level = flat(cx, cy) + 0.035 * draw("plate height")
    crack = 0.14 * np.exp(-((np.sqrt(second) - np.sqrt(near)) / 0.09)**1.5)
    out[iy, ix] = (level.ravel()[plate] + (px - cx.ravel()[plate]) * east.ravel()[plate]
                   + (py - cy.ravel()[plate]) * north.ravel()[plate] - crack)
    return out


def draw_craters(area, per_hectare, wear, rng, dmin=3.0, dmax=45.0):
    """Diameter, wear and eleven numbers for the outline of the craters on an area in m2. Diameters follow N(>D) ~ D^-2."""
    count = rng.poisson(per_hectare * area / 1e4 * ((dmin / 5)**-2 - (dmax / 5)**-2))
    d = dmin / np.sqrt(rng.uniform((dmin / dmax)**2, 1, count))
    return np.c_[d, rng.beta(1 + 6 * wear, 1 + 6 * (1 - wear), count), rng.uniform(size=(count, 11))]


def crater_depth(d, wear):
    """0.2 of the diameter when fresh, about 0.01 when worn down (Homestead Hollow: 27 m wide, 0.3 m deep)."""
    return d * (0.19 * (1 - wear)**1.5 + 0.011)


def craters(x, y, table):
    """Height change and closeness to a sharp rim (0..1). Rows of the table: x, y, diameter, wear, eleven numbers for the outline."""
    dz, rim = np.zeros((len(y), len(x))), np.zeros((len(y), len(x)))
    for cx, cy, d, wear, *form in table:
        r0 = d / 2
        i0, i1 = np.searchsorted(y, [cy - 2.6 * r0, cy + 2.6 * r0])
        j0, j1 = np.searchsorted(x, [cx - 2.6 * r0, cx + 2.6 * r0])
        if i0 >= i1 or j0 >= j1:
            continue
        v, u = y[i0:i1, None] - cy, x[None, j0:j1] - cx
        a = np.arctan2(v, u)
        shape = 1 + sum(0.17 / np.sqrt(m) * (form[m] - 0.5) * np.cos(m * a + 6.283 * form[m + 4]) for m in range(2, 7))
        r = np.hypot(u, v) / (r0 * shape)
        depth, height = crater_depth(d, wear), 0.04 * d * (1 - wear)**2
        inside = -depth + (depth + height) * r**(2 + wear)
        outside = height * np.maximum(r, 1)**-3 * smoothstep((2.6 - r) / 1.2)
        dz[i0:i1, j0:j1] += np.where(r < 1, inside, outside)
        rim[i0:i1, j0:j1] = np.maximum(rim[i0:i1, j0:j1], (1 - wear) * np.exp(-((r - 1.05) / 0.25)**2))
    return dz, rim


def ripples(x, y, wavelength, height, wind_deg, noise):
    """Sharp-crested sand ripples across the wind, with bends and forks. Height 0..height."""
    a = np.radians(wind_deg)
    along = x[None, :] * np.cos(a) + y[:, None] * np.sin(a)
    bend = 0.16 * noise("ripple bends", 5 * wavelength, 2) + 0.7 * noise("ripple arcs", 30 * wavelength)

    def crests(shift, stretch):
        p = along / (wavelength * stretch) + bend + shift
        p = p - np.floor(p)
        up = np.where(p < 0.62, p / 0.62, (1 - p) / 0.38)      # gentle windward, steeper lee side
        return up**1.4

    mix = smoothstep(noise("ripple forks", 9 * wavelength) * 2 + 0.5)
    pattern = mix * crests(0, 1) + (1 - mix) * crests(0.37, 1.18)
    patch = 0.75 + 0.25 * np.clip(noise("ripple height", 12 * wavelength), -1.5, 1.5) / 1.5
    return height * pattern * patch


def drift(ground, x, y, cx, cy, d, wind):
    """Adds a small sand tail in the lee of a rock."""
    i0, i1 = np.searchsorted(y, [cy - 2.2 * d, cy + 2.2 * d])
    j0, j1 = np.searchsorted(x, [cx - 2.2 * d, cx + 2.2 * d])
    if i0 >= i1 or j0 >= j1:
        return
    v, u = y[i0:i1, None] - cy, x[None, j0:j1] - cx
    a, c = u * np.cos(wind) + v * np.sin(wind), -u * np.sin(wind) + v * np.cos(wind)
    width = 0.55 * d * np.clip(1 - a / (2.6 * d), 0.2, 1)
    ground[i0:i1, j0:j1] += np.where(a > -0.5 * d, 0.10 * d * np.exp(-(c / width)**2) * smoothstep((a + 0.5 * d) / (0.5 * d))
                                     * smoothstep((2.0 * d - a) / (1.8 * d)), 0)
