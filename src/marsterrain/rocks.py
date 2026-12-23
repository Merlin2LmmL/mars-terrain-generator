"""Rocks: how many, how large, what shape, and how they sit in the ground. Metres on Mars."""
from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from scipy.spatial import ConvexHull


def q_of(k):
    return 1.79 + 0.152 / k


def covered_share(k, d):
    """Share of the area covered by rocks of at least diameter d (Golombek & Rapp 1997)."""
    return k * np.exp(-q_of(k) * d)


def sample_diameters(k, area, dmin, dmax, rng, bins=60):
    """Diameters of all rocks on the given area, largest first."""
    if k <= 0:
        return np.empty(0)
    edges = np.geomspace(dmin, dmax, bins + 1)
    mid = np.sqrt(edges[1:] * edges[:-1])
    share = covered_share(k, edges[:-1]) - covered_share(k, edges[1:])
    counts = rng.poisson(share * area / (np.pi / 4 * mid**2))
    d = np.repeat(edges[:-1], counts) * (edges[1] / edges[0])**rng.uniform(size=counts.sum())
    return np.sort(d)[::-1]


@dataclass(frozen=True)
class Shape:
    vertices: np.ndarray    # mean horizontal diameter 1, height 1, base at 0
    faces: np.ndarray


@lru_cache
def shapes(family, count=24):
    """Convex rock shapes: angular blocks, flat plates or rounded cobbles."""
    rng = np.random.default_rng({"angular": 11, "flat": 12, "round": 13}[family])
    out = []
    for _ in range(count):
        m = {"angular": 24, "flat": 26, "round": 70}[family]
        p = rng.normal(size=(m, 3))
        p /= np.linalg.norm(p, axis=1, keepdims=True)
        power = {"angular": 0.55, "flat": 0.5, "round": 0.95}[family]
        p = np.sign(p) * np.abs(p)**power
        p *= rng.uniform(0.75, 1.0, (m, 1)) if family != "round" else rng.uniform(0.94, 1.0, (m, 1))
        p[:, 1] *= rng.uniform(0.6, 0.95)
        p[:, 2] -= p[:, 2].min()
        p[:, 2] /= p[:, 2].max()
        p[:, :2] /= np.mean(np.ptp(p[:, :2], axis=0))
        hull = ConvexHull(p)
        faces = hull.simplices.copy()
        a, b, c = p[faces[:, 0]], p[faces[:, 1]], p[faces[:, 2]]
        flip = np.sum(np.cross(b - a, c - a) * hull.equations[:, :3], axis=1) < 0
        faces[flip] = faces[flip][:, ::-1]
        used, inverse = np.unique(faces, return_inverse=True)
        out.append(Shape(p[used], inverse.reshape(faces.shape)))
    return tuple(out)


@dataclass
class Rock:
    x: float
    y: float
    d: float
    vertices: np.ndarray    # relative to x, y; z absolute
    faces: np.ndarray


def make_rock(x, y, d, ground, burial, angular, rng):
    family = "angular" if rng.uniform() < angular else "round"
    if family == "angular" and rng.uniform() < 0.3:
        family = "flat"
    shape = shapes(family)[rng.integers(24)]
    tall = {"angular": 0.62, "flat": 0.28, "round": 0.55}[family] * rng.uniform(0.75, 1.3)
    v = shape.vertices * [d, d, d * tall]
    yaw, tilt = rng.uniform(0, 2 * np.pi), rng.normal(0, 0.16, 2)
    c, s = np.cos(yaw), np.sin(yaw)
    v = v @ np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])
    v[:, 2] += v[:, 0] * tilt[0] + v[:, 1] * tilt[1]
    sunk = np.clip(rng.normal(burial, 0.15), 0.08, 0.85)
    v[:, 2] += ground - v[:, 2].min() - sunk * np.ptp(v[:, 2])
    return Rock(x, y, d, v, shape.faces)


def upper_surface(rock, x, y):
    """Top of the rock at the given points, -inf beside it."""
    a, b, c = (rock.vertices[rock.faces[:, i]] for i in range(3))
    nrm = np.cross(b - a, c - a)
    up, down = nrm[:, 2] > 1e-12, nrm[:, 2] < -1e-12

    def planes(mask):
        m, p = nrm[mask], a[mask]
        return -(m[:, 0, None] * (x.ravel() - rock.x - p[:, 0, None])
                 + m[:, 1, None] * (y.ravel() - rock.y - p[:, 1, None])) / m[:, 2, None] + p[:, 2, None]

    top, bottom = planes(up).min(0), planes(down).max(0)
    return np.where(top >= bottom, top, -np.inf).reshape(x.shape)


def stamp(z, res, rock):
    """Raises z to the rock where the rock is higher. Returns the changed slice and mask."""
    n, m = z.shape
    r = np.abs(rock.vertices[:, :2]).max(0) + res
    i0, i1 = max(0, int((rock.y - r[1]) / res)), min(n, int((rock.y + r[1]) / res) + 2)
    j0, j1 = max(0, int((rock.x - r[0]) / res)), min(m, int((rock.x + r[0]) / res) + 2)
    if i0 >= i1 or j0 >= j1:
        return None
    y, x = np.mgrid[i0:i1, j0:j1] * res
    top = upper_surface(rock, x, y)
    part = z[i0:i1, j0:j1]
    mask = top > part
    part[mask] = top[mask]
    return (slice(i0, i1), slice(j0, j1)), mask


def place(diameters, weight, res, rng, tries=30):
    """Positions for rocks, denser where weight is high. Rocks above 0.6 m keep clear of each other."""
    n = weight.shape[0]
    cum = np.cumsum(weight.ravel())
    pos = np.empty((len(diameters), 2))
    big = []

    def draw(count):
        c = np.searchsorted(cum, rng.uniform(0, cum[-1], count), side="right")
        c = np.minimum(c, cum.size - 1)
        return np.c_[(c % n + rng.uniform(size=count)) * res, (c // n + rng.uniform(size=count)) * res]

    split = int(np.sum(diameters > 0.6))
    for i in range(split):
        for _ in range(tries):
            p = draw(1)[0]
            if all((p[0] - q[0])**2 + (p[1] - q[1])**2 > (0.5 * (diameters[i] + q[2]))**2 for q in big):
                break
        pos[i] = p
        big.append((p[0], p[1], diameters[i]))
    pos[split:] = draw(len(diameters) - split)
    return pos
