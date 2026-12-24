"""Cuts a terrain out of the surface: heights, material, rocks, truth map."""
import os
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

import numpy as np

from . import __version__, hazards, mola, relief
from .net import BROWSER
from .noise import rng
from .params import Settings
from .world import INTERPOLATED, MEASURED, MODELLED, open_world

PIECE = 384             # points per side of the pieces that are built at the same time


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
    colours: np.ndarray     # RGB, 8 bit
    found: hazards.Assessment = None
    task: hazards.Task = None
    info: dict = field(default_factory=dict)

    @property
    def size(self):
        return self.res * (self.z.shape[0] - 1)


def piece(surface, attempt, coarse, *at):
    """Computed by a helper: see build."""
    w = open_world(surface, attempt).window(*at, open_world(surface, attempt).dx * coarse, colours=True)
    return w.z, w.ground, w.material, w.soft, w.origin, (w.colours * 255).astype(np.uint8), w.groups, w.count


def build(s, attempt=0, coarse=1, world=None, crew=None):
    """coarse > 1 gives a quick preview of the same terrain on a wider grid, without a task.

    crew: runs piece(*job) for a list of jobs, for example in other processes.
    """
    world = world or open_world(s.surface, attempt)
    cells = int(round(s.size / s.res)) // coarse
    n, res, dx, first = cells + 1, s.res * coarse, world.dx * coarse, [int(round(v / s.res / coarse)) - cells // 2 for v in (s.north, s.east)]
    t = Terrain(s, res, *(np.empty((n, n), kind) for kind in (float, float, np.uint8, bool, np.uint8)), [], np.empty((n, n, 3), np.uint8))

    starts = [(i, j) for i in range(0, n, PIECE) for j in range(0, n, PIECE)]
    jobs = [(s.surface, attempt, coarse, first[0] + i, first[1] + j, min(PIECE, n - i), min(PIECE, n - j)) for i, j in starts]
    if crew and len(jobs) > 1:
        done = crew(jobs)
    elif BROWSER:
        done = map(lambda job: piece(*job), jobs)
    else:
        with ThreadPoolExecutor(os.cpu_count()) as pool:
            done = list(pool.map(lambda job: piece(*job), jobs))
    groups, count = [], 0
    for (i, j), (*layers, rocks, inside) in zip(starts, done):
        for name, a in zip(("z", "ground", "material", "soft", "origin", "colours"), layers):
            getattr(t, name)[i:i + len(a), j:j + a.shape[1]] = a
        groups += rocks
        count += inside

    low, bottom, left = t.z.min(), first[0] * dx, first[1] * dx
    t.z, t.ground = (((a - low) / s.scale).astype(np.float32) for a in (t.z, t.ground))
    for g in groups:
        for r in g.rocks():
            r.vertices = (r.vertices - [0, 0, low]) / s.scale
            r.x, r.y, r.d = (r.x - left) / s.scale, (r.y - bottom) / s.scale, r.d / s.scale
            t.rocks.append(r)
    t.rocks.sort(key=lambda r: -r.d)
    t.found = hazards.assess(t.z, res, s, t.material, t.soft)
    t.info = describe(world, s) | dict(rocks=count, separate_rocks=len(t.rocks), relief_m=round(float(np.ptp(t.z)), 3), low_m=float(low),
                                    real_range=relief.compare(t, s.region) if world.fine is None else {})
    if coarse == 1:
        plan(t)
    return t


def plan(t):
    """Finds start, goal and path. Poses from the settings are kept, what is missing is chosen."""
    s, half = t.settings, t.size / 2
    start, goal = ((p[0] + half, p[1] + half) if (p := s.pose(name)) else None for name in ("start", "goal"))
    if goal and not start and not s.task:
        start = tuple(t.res * k for k in hazards.safe_spot(t.found, t.res, s)[::-1])
    t.task = None
    if s.task or goal:
        t.task = hazards.plan_task(t.found, t.res, s, rng((s.seed, t.info["attempt"]), "task"), start=start, goal=goal)


def describe(world, s):
    """Where the surface comes from and what was found when it was set up."""
    info = dict(version=__version__, source="generated", region=s.region, attempt=world.attempt)
    if s.place:
        lon, lat = (float(v) for v in mola.to_degrees(s.east * s.scale, s.north * s.scale, world.lon, world.lat))
        elevation, slope = mola.place(lon, lat)
        info |= dict(source="estimated from global data" if s.estimated else "real place", place=f"{world.product}, {lon:.4f} E {lat:.4f} N",
                     model=world.product, lon=round(lon, 6), lat=round(lat, 6), start_m=round(world.start, 1), extra_sources=["mola_hrsc"] + ["hirise"] * (not s.estimated),
                     elevation_m=round(elevation), slope_deg=round(float(np.degrees(np.arctan(np.hypot(*slope)))), 2))
    x, y = (v * s.scale + np.array([-world.half, world.half]) for v in (s.east, s.north))
    return info | dict(craters=len(world.craters(x, y)), rock_share_k=round(world.k, 4), cliff_share=round(world.cliffs, 4))


def generate(s, attempts=12, crew=None):
    """With a task: builds terrains until one offers a safe path with a blocked straight line. Rejections are recorded.

    With own poses or away from the origin of the surface it is always the same terrain.
    """
    if not s.task or s.start or s.goal or s.east or s.north:
        return build(s, s.variant, crew=crew)
    rejected = []
    for attempt in range(s.variant, s.variant + attempts):
        t = build(s, attempt, crew=crew)
        if t.task and t.task.direct_blocked:
            break
        rejected.append("no safe path of the wanted length" if t.task is None else "straight line is free")
    t.info["rejected"] = rejected
    t.info["task_ok"] = bool(t.task and t.task.direct_blocked)
    return t