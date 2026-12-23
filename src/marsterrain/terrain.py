"""Builds a terrain: large shape, bedrock, craters, regolith, sand, rocks, truth map."""
import zlib
from dataclasses import dataclass, field

import numpy as np
from scipy.ndimage import gaussian_filter, maximum_filter

from . import __version__, hazards, landforms, relief, rocks
from .hazards import BEDROCK, REGOLITH, ROCK, SAND
from .params import Settings

MEASURED, INTERPOLATED, MODELLED = 0, 1, 2
SEPARATE = 0.08         # rocks from this model diameter (m) are exported as their own bodies


@dataclass
class Terrain:
    settings: Settings
    res: float
    z: np.ndarray           # model metres, row = y, column = x, origin lower left
    ground: np.ndarray      # like z, without the separate rocks
    material: np.ndarray
    soft: np.ndarray
    origin: np.ndarray      # measured, interpolated or modelled
    rocks: list             # separate rocks in model metres
    found: hazards.Assessment = None
    task: hazards.Task = None
    info: dict = field(default_factory=dict)

    @property
    def size(self):
        return self.res * (self.z.shape[0] - 1)


def stream(seed, attempt, name):
    """Independent random numbers per building block, so changing the rocks leaves the hills alone."""
    return np.random.default_rng([seed, attempt, zlib.crc32(name.encode())])


def build(s, attempt=0, coarse=1):
    """coarse > 1 gives a quick preview of the same terrain on a wider grid, without a task."""
    rng = lambda name: stream(s.seed, attempt, name)
    full = int(round(s.size / s.res)) + 1
    n = (full - 1) // coarse + 1
    res = s.res * coarse
    dx = res * s.scale
    extent = s.size * s.scale

    freq, psd = relief.draw_spectrum(s.region, rng("spectrum"))
    base = relief.synth_field(freq, psd * max(s.relief, 1e-6)**2, full, dx / coarse, rng("relief"), coarse)
    tilt = s.relief * relief.draw_tilt(s.region, psd, rng("tilt"))
    base += (np.arange(n) * dx * tilt[0])[None, :] + (np.arange(n) * dx * tilt[1])[:, None]

    bed, step = landforms.ledges(base, dx, s.ledge * (0.4 + 1.2 * s.hazards), s.hazards, rng("ledges"))
    table = landforms.draw_craters(extent, s.craters, s.crater_wear, rng("crater table"), s.big_crater)
    dz, rim = landforms.craters(n, dx, table, rng("crater shapes"))
    bed = bed + dz

    cover = landforms.fill_level(bed, dx, 2.5, 1 - s.bedrock)
    bare = bed > cover - 0.1
    if s.bedrock > 0:
        bed = landforms.slabs(bed, dx, s.slab_size, rng("slabs"), bare)
    ground = landforms.soft_max(bed, cover, 0.05)
    material = np.where(bed > cover, BEDROCK, REGOLITH).astype(np.uint8)

    crest = s.ripple_height * s.ripple_length
    thin = 0.05 * relief.smooth_noise(n, dx, 6.0, rng("sand edge"), 4)
    level = landforms.fill_level(ground, dx, 9.0, s.sand)
    if s.sand > 0:
        depth = level - ground
        wave = landforms.ripples(n, dx, s.ripple_length, crest, s.wind, rng("ripples"))
        ramp = landforms.smoothstep((depth + 0.3 * crest) / max(1.5 * crest, 0.05))
        surface = level + wave * ramp + thin * (1 - ramp)
        material[surface > ground] = SAND
        ground = landforms.soft_max(surface, ground, 0.04)
    sandy = material == SAND
    soft = np.zeros((n, n), bool)
    share = s.soft * min(1.0, 2 * s.hazards)
    if sandy.any() and share > 0:
        # deep sand is soft first
        patch = gaussian_filter(depth, 1.5 / dx) / 0.15 + relief.smooth_noise(n, dx, 14.0, rng("soft sand"), 3)
        soft = sandy & (patch > np.quantile(patch[sandy], 1 - share))

    gy, gx = np.gradient(ground, dx)
    cliff = (np.hypot(gx, gy) > np.tan(np.radians(40))) & (material == BEDROCK)
    k = max(s.rocks - cliff.mean(), 0.2 * s.rocks)
    d = rocks.sample_diameters(k, extent**2, s.rock_min, s.rock_max, rng("rock sizes"))
    foot = gaussian_filter(maximum_filter(step * (material != SAND), int(1.5 / dx) | 1), 1.0 / dx)
    weight = np.where(sandy, 0.25, 1.0) + s.clustering * (5 * foot + 6 * rim + 0.6 * (material == BEDROCK))
    weight *= np.exp(0.8 * s.clustering * relief.smooth_noise(n, dx, 18.0, rng("rock patches"), 2))
    pos = rocks.place(d, weight, extent, rng("rock places"))

    shaping = rng("rock shapes")
    wind = np.radians(s.wind)
    cell = lambda v: int(np.clip(round(v / dx), 0, n - 1))
    bodies = []
    for (x, y), size in zip(pos, d):
        i, j = cell(y), cell(x)
        if size > 0.5 and material[i, j] != BEDROCK and shaping.uniform() < 0.6:
            _drift(ground, dx, x, y, size, wind)
        bodies.append(rocks.make_rock(x, y, size, ground[i, j], s.burial, s.angular, shaping))
    z = ground
    large = [r for r in bodies if r.d >= SEPARATE * s.scale]
    for r in bodies[len(large):]:
        hit = rocks.stamp(z, dx, r)
        if hit:
            material[hit[0]][hit[1]] = ROCK
    ground = z.copy()
    for r in large:
        hit = rocks.stamp(z, dx, r)
        if hit:
            material[hit[0]][hit[1]] = ROCK
    soft &= material == SAND

    low = z.min()
    for r in large:
        r.vertices = r.vertices - [0, 0, low]
        r.vertices, r.x, r.y, r.d = r.vertices / s.scale, r.x / s.scale, r.y / s.scale, r.d / s.scale
    t = Terrain(s, res, ((z - low) / s.scale).astype(np.float32), ((ground - low) / s.scale).astype(np.float32),
                material, soft, np.full((n, n), MODELLED, np.uint8), large)
    t.found = hazards.assess(t.z, t.res, s, material, soft)
    if coarse == 1:
        t.task = hazards.plan_task(t.found, t.res, s, rng("task"))
    t.info = dict(version=__version__, source="generated", region=s.region, attempt=attempt,
                  craters=len(table), rocks=len(bodies), separate_rocks=len(large), rock_share_k=round(float(k), 4),
                  cliff_share=round(float(cliff.mean()), 4), relief_m=round(float(np.ptp(t.z)), 3), real_range=relief.compare(t, s.region))
    return t


def _drift(ground, dx, x, y, d, wind):
    """Small sand tail in the lee of a rock."""
    n = ground.shape[0]
    reach = 2.2 * d
    i0, i1 = max(0, int((y - reach) / dx)), min(n, int((y + reach) / dx) + 1)
    j0, j1 = max(0, int((x - reach) / dx)), min(n, int((x + reach) / dx) + 1)
    if i0 >= i1 or j0 >= j1:
        return
    yy, xx = np.mgrid[i0:i1, j0:j1] * dx
    a = (xx - x) * np.cos(wind) + (yy - y) * np.sin(wind)
    c = -(xx - x) * np.sin(wind) + (yy - y) * np.cos(wind)
    width = 0.55 * d * np.clip(1 - a / (2.6 * d), 0.2, 1)
    ground[i0:i1, j0:j1] += np.where(a > -0.5 * d, 0.10 * d * np.exp(-(c / width)**2) * landforms.smoothstep((a + 0.5 * d) / (0.5 * d))
                                     * landforms.smoothstep((2.0 * d - a) / (1.8 * d)), 0)


def generate(s, attempts=12):
    """Builds terrains until one offers a safe path with a blocked straight line. Rejections are recorded."""
    rejected = []
    for attempt in range(attempts):
        t = build(s, attempt)
        if t.task and t.task.direct_blocked:
            break
        rejected.append("no safe path of the wanted length" if t.task is None else "straight line is free")
    t.info["rejected"] = rejected
    t.info["task_ok"] = bool(t.task and t.task.direct_blocked)
    return t
