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
    riser = np.clip(4 * np.hypot(*np.gradient(u)), 0.035, 1)        # over four cells, or its edge gets jagged
    where = smoothstep((noise("ledges", 28.0, 2) - (0.9 - 1.8 * amount)) / 0.35)
    step = smoothstep((frac - 0.5) / riser + 0.5) - frac
    return z + where * layer * step, where * np.exp(-((frac - 0.5) / (3 * riser))**2)


def slabs(bed, x, y, size, key, where, noise, flat, cell=0.1):
    """Breaks the bed into flat, slightly tilted plates with cracks in the cells marked by where.

    flat(x, y): height of the smoothed bed at single points. cell: finest grid spacing; plates of different height
    meet over two cells, a sudden edge would turn into a row of spikes.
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
    second, plate, beside = near.copy(), np.zeros(len(px), int), np.zeros(len(px), int)
    a, b = a - a0, b - b0
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            k = (a + i) * shape[1] + b + j
            d = (px - cx.ravel()[k])**2 + (py - cy.ravel()[k])**2
            closer, between = d < near, (d >= near) & (d < second)
            second = np.where(closer, near, np.where(between, d, second))
            beside = np.where(closer, plate, np.where(between, k, beside))
            plate[closer] = k[closer]
            near = np.where(closer, d, near)
    h, tilt = 0.4, np.tan(np.radians(2.5))
    east = (flat(cx + h, cy) - flat(cx - h, cy)) / (2 * h) + tilt * draw("plate tilt x")
    north = (flat(cx, cy + h) - flat(cx, cy - h)) / (2 * h) + tilt * draw("plate tilt y")
    level = flat(cx, cy) + 0.035 * draw("plate height")
    on = lambda k: level.ravel()[k] + (px - cx.ravel()[k]) * east.ravel()[k] + (py - cy.ravel()[k]) * north.ravel()[k]
    gap = np.sqrt(second) - np.sqrt(near)       # about twice the distance to the edge
    own = 0.5 + 0.5 * smoothstep(gap / (2 * cell))
    out[iy, ix] = own * on(plate) + (1 - own) * on(beside) - 0.05 * np.exp(-(gap / 0.09)**1.5)
    return out


STEEPER = 100.0         # m; above this diameter N(>D) falls with D^-3.2 instead of D^-2 (Warner et al. 2020)


def crater_number(d):
    """Craters above a diameter in relation to those above 5 m."""
    return np.where(d < STEEPER, (d / 5)**-2.0, (STEEPER / 5)**-2 * (d / STEEPER)**-3.2)


def draw_craters(area, per_hectare, wear, rng, dmin=3.0, dmax=45.0):
    """Diameter, wear and eleven numbers for the outline of the craters on an area in m2."""
    most, least = crater_number(dmin), crater_number(dmax)
    count = rng.poisson(per_hectare * area / 1e4 * (most - least))
    n, bend = rng.uniform(least, most, count), crater_number(STEEPER)
    d = np.where(n > bend, 5 * n**-0.5, STEEPER * (n / bend)**(-1 / 3.2))
    return np.c_[d, rng.beta(1 + 6 * wear, 1 + 6 * (1 - wear), count), rng.uniform(size=(count, 11))]


def crater_depth(d, wear):
    """0.2 of the diameter when fresh, about 0.01 when worn down (Homestead Hollow: 27 m wide, 0.3 m deep)."""
    return d * (0.19 * (1 - wear)**1.5 + 0.011)


def rim_height(d, wear):
    """0.036 of the diameter when fresh (Pike 1977), 0.014 when worn down (Warner et al. 2020)."""
    return d * (0.014 + 0.022 * (1 - wear))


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
        depth, height = crater_depth(d, wear), rim_height(d, wear)
        inside = -depth + (depth + height) * r**(1.75 + 1.25 * wear)      # 1.75: Watters et al. (2015)
        outside = height * np.maximum(r, 1)**-3 * smoothstep((2.6 - r) / 1.2)
        dz[i0:i1, j0:j1] += np.where(r < 1, inside, outside)
        rim[i0:i1, j0:j1] = np.maximum(rim[i0:i1, j0:j1], (1 - wear) * np.exp(-((r - 1.05) / 0.25)**2))
    return dz, rim


REPOSE = 30.0           # degrees; lee side of ripples, lower end of the slip faces measured on Mars (Atwood-Stone & McEwen 2013)


def ripples(x, y, wavelength, height, wind_deg, noise):
    """Sharp-crested sand ripples across the wind, with bends and forks. Height 0..height."""
    a = np.radians(wind_deg)
    lee = np.clip(height / np.tan(np.radians(REPOSE)) / wavelength, 0.02, 0.5)
    along = x[None, :] * np.cos(a) + y[:, None] * np.sin(a)
    bend = 0.16 * noise("ripple bends", 5 * wavelength, 2) + 0.7 * noise("ripple arcs", 30 * wavelength)

    def crests(shift, stretch):
        p = along / (wavelength * stretch) + bend + shift
        p = p - np.floor(p)
        return np.where(p < 1 - lee, (p / (1 - lee))**1.4, (1 - p) / lee)      # gentle windward side, slip face in the lee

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
