"""Rocks: how many, how large, what shape, and how they sit in the ground. Metres on Mars."""
from dataclasses import dataclass
from functools import lru_cache

import numpy as np
from scipy.spatial import ConvexHull


FLAT = 0.4              # share of flat-topped rocks among the angular ones (Golombek 2003, landing sites of Viking 1, 2 and Pathfinder)
TALL = {"angular": 0.64, "flat": 0.42, "round": 0.56}         # height of the whole rock divided by its diameter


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
    d = np.repeat(edges[:-1], counts.astype(np.intp)) * (edges[1] / edges[0])**rng.uniform(size=counts.sum())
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


@lru_cache
def packed(family):
    """All shapes of a family as arrays of equal length."""
    all_shapes = shapes(family)
    fill = lambda a, n: np.pad(a, ((0, n - len(a)), (0, 0)), mode="edge")
    v, f = max(len(s.vertices) for s in all_shapes), max(len(s.faces) for s in all_shapes)
    return np.stack([fill(s.vertices, v) for s in all_shapes]), np.stack([fill(s.faces, f) for s in all_shapes])


@dataclass
class Group:
    """Rocks of one family. Corners relative to x, y; z absolute."""
    x: np.ndarray
    y: np.ndarray
    d: np.ndarray
    vertices: np.ndarray
    faces: np.ndarray

    def pick(self, which):
        return Group(self.x[which], self.y[which], self.d[which], self.vertices[which], self.faces[which])

    def rocks(self):
        for x, y, d, v, f in zip(self.x, self.y, self.d, self.vertices, self.faces):
            used, corner = np.unique(f, return_inverse=True)
            corner = corner.reshape(f.shape)
            yield Rock(float(x), float(y), float(d), v[used], corner[np.sort(np.unique(corner, axis=0, return_index=True)[1])])


def make(x, y, d, ground, burial, angular, u, g):
    """Shapes, turns and sinks the rocks. u: five evenly, g: three normally distributed numbers per rock."""
    family = np.where(u[:, 0] < angular, np.where(u[:, 1] < FLAT, 1, 0), 2)
    out = []
    for k, (name, tall) in enumerate(TALL.items()):
        i = np.flatnonzero(family == k)
        if not len(i):
            continue
        shape = (u[i, 2] * 24).astype(int)
        v, f = (a[shape] for a in packed(name))
        size = np.stack([d[i], d[i], d[i] * tall * (0.75 + 0.55 * u[i, 3])], 1)
        v = v * size[:, None]
        c, s = np.cos(2 * np.pi * u[i, 4])[:, None], np.sin(2 * np.pi * u[i, 4])[:, None]
        vx, vy = v[..., 0] * c - v[..., 1] * s, v[..., 0] * s + v[..., 1] * c
        vz = v[..., 2] + 0.16 * (vx * g[i, :1] + vy * g[i, 1:2])
        low, high = vz.min(1), vz.max(1)
        sunk = np.clip(burial + 0.2 * g[i, 2], 0.02, 0.85)
        vz = vz + (ground[i] - low - sunk * (high - low))[:, None]
        out.append(Group(x[i], y[i], d[i], np.stack([vx, vy, vz], -1), f))
    return out


def tops(groups, x, y, dx, most=2_000_000):
    """Height of the highest rock at each point of the grid x, y; -inf where there is none."""
    out = np.full((len(y), len(x)), -np.inf)
    for g in groups:
        reach = np.abs(g.vertices[..., :2]).max(1)
        j0, i0 = np.ceil((g.x - reach[:, 0] - x[0]) / dx).astype(int), np.ceil((g.y - reach[:, 1] - y[0]) / dx).astype(int)
        width = np.maximum((2 * reach.max(1) / dx).astype(int) + 1, 1)
        order = np.argsort(width)
        while len(order):
            w = max(4, int(width[order[0]] * 1.35) + 1)
            n = np.searchsorted(width[order], w, "right")
            n = max(1, min(n, most // (g.faces.shape[1] * w * w)))
            k, order = order[:n], order[n:]
            _stamp(out, g.pick(k), i0[k], j0[k], w, x[0], y[0], dx)
    return out


def _stamp(out, g, i0, j0, w, x0, y0, dx):
    a, b, c = (np.take_along_axis(g.vertices, g.faces[..., m, None], 1) for m in range(3))
    nrm = np.cross(b - a, c - a)
    nz = nrm[..., 2]
    up, down = nz > 1e-12, nz < -1e-12
    nz = np.where(up | down, nz, 1)
    sx, sy = -nrm[..., 0] / nz, -nrm[..., 1] / nz
    level = a[..., 2] - sx * a[..., 0] - sy * a[..., 1]
    i, j = i0[:, None] + np.arange(w), j0[:, None] + np.arange(w)
    px, py = x0 + j * dx - g.x[:, None], y0 + i * dx - g.y[:, None]
    z = level[:, :, None, None] + (sy[:, :, None] * py[:, None])[..., None] + (sx[:, :, None] * px[:, None])[:, :, None]
    top = np.where(up[:, :, None, None], z, np.inf).min(1)
    bottom = np.where(down[:, :, None, None], z, -np.inf).max(1)
    ii, jj = np.broadcast_arrays(i[:, :, None], j[:, None])
    ok = (top >= bottom) & (ii >= 0) & (ii < out.shape[0]) & (jj >= 0) & (jj < out.shape[1])
    np.maximum.at(out, (ii[ok], jj[ok]), top[ok])


def apart(x, y, d, big=0.6):
    """False for rocks above 0.6 m that would lie on a larger one."""
    keep = np.ones(len(d), bool)
    large = np.flatnonzero(d > big)
    if len(large) > 1:
        from scipy.spatial import cKDTree
        p = np.c_[x, y][large]
        for a, b in cKDTree(p).query_pairs(d[large].max()):
            a, b = large[a], large[b]
            if np.hypot(x[a] - x[b], y[a] - y[b]) < 0.5 * (d[a] + d[b]):
                keep[a if d[a] < d[b] else b] = False
    return keep
