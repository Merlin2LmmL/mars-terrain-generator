"""Cuts a terrain out of the surface: heights, material, rocks, truth map."""
import os
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

import numpy as np

from . import __version__, hazards, relief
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


def build(s, attempt=0, coarse=1, world=None):
    """coarse > 1 gives a quick preview of the same terrain on a wider grid, without a task."""
    world = world or open_world(s, attempt)
    cells = int(round(s.size / s.res)) // coarse
    n, res, dx, first = cells + 1, s.res * coarse, world.dx * coarse, -(cells // 2)
    t = Terrain(s, res, *(np.empty((n, n), kind) for kind in (float, float, np.uint8, bool, np.uint8)), [], np.empty((n, n, 3), np.uint8))

    def piece(at):
        i, j = at
        rows, columns = min(PIECE, n - i), min(PIECE, n - j)
        w = world.window(first + i, first + j, rows, columns, dx, colours=True)
        part = slice(i, i + rows), slice(j, j + columns)
        for name in ("z", "ground", "material", "soft", "origin"):
            getattr(t, name)[part] = getattr(w, name)
        t.colours[part] = w.colours * 255
        return w.groups, w.count

    starts = [(i, j) for i in range(0, n, PIECE) for j in range(0, n, PIECE)]
    if BROWSER:
        done = [piece(at) for at in starts]
    else:
        with ThreadPoolExecutor(os.cpu_count()) as pool:
            done = list(pool.map(piece, starts))

    low, left = t.z.min(), first * dx
    t.z, t.ground = (((a - low) / s.scale).astype(np.float32) for a in (t.z, t.ground))
    for g in (g for groups, _ in done for g in groups):
        for r in g.rocks():
            r.vertices = (r.vertices - [0, 0, low]) / s.scale
            r.x, r.y, r.d = (r.x - left) / s.scale, (r.y - left) / s.scale, r.d / s.scale
            t.rocks.append(r)
    t.rocks.sort(key=lambda r: -r.d)
    t.found = hazards.assess(t.z, res, s, t.material, t.soft)
    if s.task and coarse == 1:
        t.task = hazards.plan_task(t.found, res, s, rng(world.key, "task"))
    t.info = describe(world) | dict(rocks=sum(count for _, count in done), separate_rocks=len(t.rocks), relief_m=round(float(np.ptp(t.z)), 3), low_m=float(low),
                                    real_range=relief.compare(t, s.region) if world.fine is None else {})
    return t


def describe(world):
    """Where the surface comes from and what was found when it was set up."""
    s = world.asked
    info = dict(version=__version__, source="generated", region=s.region, attempt=world.attempt)
    if s.place:
        info |= dict(source="estimated from global data" if s.estimated else "real place", place=f"{world.product}, {world.lon:.4f} E {world.lat:.4f} N",
                     model=world.product, lon=world.lon, lat=world.lat, start_m=round(world.start, 1), extra_sources=["mola_hrsc"] + ["hirise"] * (not s.estimated), **world.info)
    half = np.array([-world.half, world.half])
    return info | dict(craters=len(world.craters(half, half)), rock_share_k=round(world.k, 4), cliff_share=round(world.cliffs, 4))


def generate(s, attempts=12):
    """With a task: builds terrains until one offers a safe path with a blocked straight line. Rejections are recorded."""
    if not s.task:
        return build(s)
    rejected = []
    for attempt in range(attempts):
        t = build(s, attempt)
        if t.task and t.task.direct_blocked:
            break
        rejected.append("no safe path of the wanted length" if t.task is None else "straight line is free")
    t.info["rejected"] = rejected
    t.info["task_ok"] = bool(t.task and t.task.direct_blocked)
    return t