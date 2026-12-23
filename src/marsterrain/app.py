"""What the web view needs, used by the local server and by the version that runs in the browser."""
import io
import json
import pickle
import re
import shutil
import threading
import zipfile
import zlib
from collections import OrderedDict
from dataclasses import replace
from pathlib import Path

import numpy as np
from PIL import Image

from . import __version__, export, hirise, mola, net, terrain
from .hazards import SAND
from .params import FIELDS, FROM_DATA, GROUPS, PRESETS, REGIONS, Settings
from .sources import SOURCES
from .world import open_world

MAX_SIDE = 750      # height points per side in the 3D view
KEEP = 4            # terrains held in memory
PREVIEW_CELLS = 400
TILE = 128          # cells per side of a landscape tile
VIEW = 1500, 800e3  # m; how far the landscape reaches, generated and at a real place


def settings_info():
    return dict(version=__version__, fields={k: f.__dict__ for k, f in FIELDS.items()}, groups=GROUPS, sources=SOURCES, defaults=Settings().as_dict(), regions=REGIONS, from_data=FROM_DATA,
                layers=mola.catalogue(), presets={k: dict(de=p["de"], en=p["en"], values=Settings.preset(k).as_dict()) for k, p in PRESETS.items()})


def png(a):
    out = io.BytesIO()
    Image.fromarray(a[::-1]).save(out, "PNG", compress_level=1)
    return out.getvalue()


def mesh_bytes(t):
    """Float32: points per side, spacing, number of rock triangles, heights row by row, rock triangles (x, y, z in metres from the centre)."""
    k = int(np.ceil(t.ground.shape[0] / MAX_SIDE))
    z = t.ground[::k, ::k]
    v, f = export.rock_mesh(t)
    return np.concatenate([[z.shape[0], t.res * k, len(f)], z.ravel(), v[f].ravel()]).astype("<f4").tobytes()


def finest(s):
    """Grid spacing (m on Mars) of the finest landscape tiles. It suits the wheels of the rover."""
    return float(np.clip(s.scale * s.rover_length / 20, 0.02, 0.5))


def tile(surface, attempt, level, i, j):
    return tile_bytes(open_world(surface, attempt), finest(surface) * 2**level, i, j, level == 0)


def tile_bytes(world, dx, i, j, fine):
    """One tile of the landscape in model metres, heights relative to the origin of the surface.

    Float32: number of rock triangles, lowest and highest point, 0. Then heights row by row, on the finest level also with rocks,
    normals (int16, 4 per point), rock triangles, RGB and material + 8 * soft for each point, RGB and 0 for each corner of the rocks.
    """
    n, scale = TILE + 1, world.s.scale
    w = world.window(i * TILE - 1, j * TILE - 1, n + 2, n + 2, dx, colours=True)
    inner = slice(1, -1), slice(1, -1)
    ground = w.ground if fine else w.z
    north, east = np.gradient(ground, dx)
    normals = np.stack([-east, -north, np.ones_like(east), np.zeros_like(east)], -1)[inner]
    normals = np.round(32767 * normals / np.linalg.norm(normals, axis=-1, keepdims=True)).astype("<i2")
    fade = np.clip((np.log2(dx) + 0.3) / 3, 0, 1)         # sand and dust get lost in the distance
    seen = (1 - fade) * w.colours + fade * world.mean_colour
    colours = np.dstack([(255 * seen).astype(np.uint8), w.material + 8 * (w.soft & (w.material == SAND))]).astype(np.uint8)
    corners, paint = [np.empty((0, 3))], [np.empty((0, 4), np.uint8)]
    for g in w.groups if fine else []:
        g = g.pick((g.x >= j * TILE * dx) & (g.x < (j + 1) * TILE * dx) & (g.y >= i * TILE * dx) & (g.y < (i + 1) * TILE * dx))
        if not len(g.d):
            continue
        at = np.stack([g.x, g.y, np.zeros_like(g.x)], -1)[:, None] + g.vertices
        at = np.take_along_axis(at, g.faces.reshape(len(at), -1, 1), 1).reshape(-1, 3)
        row, column = (np.clip(np.round(at[:, k] / dx).astype(int) - first * TILE + 1, 0, n + 1) for k, first in ((1, i), (0, j)))
        corners.append(at - [j * TILE * dx, i * TILE * dx, 0])
        paint.append(colours[row, column] * np.array([1, 1, 1, 0], np.uint8))
    corners, paint = np.concatenate(corners) / scale, np.concatenate(paint)
    f4 = lambda a: np.asarray(a, "<f4").tobytes()
    return b"".join([f4([len(corners) // 3, ground[inner].min() / scale, ground[inner].max() / scale, 0]), f4(ground[inner] / scale), f4(w.z[inner] / scale) if fine else b"",
                     normals.tobytes(), f4(corners), colours[inner].tobytes(), paint.tobytes()])


class App:
    def __init__(self, out, world_name):
        self.out, self.world_name = Path(out).expanduser(), world_name
        self.terrains, self.busy, self.count = OrderedDict(), threading.Lock(), 0
        self.worlds, self.pool = OrderedDict(), None

    def make(self, values, preview):
        s = Settings.from_dict(values)
        with self.busy:
            if preview:
                t = terrain.build(s, s.variant, coarse=int(np.ceil(s.size / s.res / PREVIEW_CELLS - 1e-6)))
            else:
                t = terrain.generate(s, crew=self.crew)
            self.count += 1
            key = str(self.count)
            self.terrains[key] = t
            while len(self.terrains) > KEEP:
                self.terrains.popitem(last=False)
        return dict(id=key, preview=preview, info=t.info, result=export.summary(t), spawn=export.spawn(t), task=export.task_dict(t), size=t.size)

    def plan(self, key, values):
        """Other start and goal poses on a terrain that is still in memory."""
        t = self.terrains[key]
        t.settings = replace(t.settings, **{name: values[name] for name in ("start", "goal", "task")})
        terrain.plan(t)
        return dict(spawn=export.spawn(t), task=export.task_dict(t))

    @property
    def crew(self):
        if net.BROWSER:
            return net.helpers and (lambda jobs: net.computed("piece", [[job[0].as_dict(), *job[1:]] for job in jobs]))
        return self.pool and (lambda jobs: list(self.pool.map(terrain.piece, *zip(*jobs))))

    def piece(self, surface, *job):
        """In a helper of the web page."""
        return pickle.dumps(terrain.piece(Settings.from_dict(surface), *job))

    def model(self, product):
        """Outline of a HiRISE model for the map. The picture is fetched separately."""
        self.overview = product, *hirise.overview(product)
        return dict(model=product, bounds=[float(v) for v in self.overview[2]], grid=hirise.open_model(product).res)

    def model_picture(self, product):
        if getattr(self, "overview", (None,))[0] != product:
            self.model(product)
        return png(self.overview[1][::-1])

    def detail(self, product, west, south, east, north, side):
        return png(hirise.detail(product, west, south, east, north, min(int(side), 1000))[::-1])

    def global_place(self, lon, lat):
        elevation, slope = mola.place(lon, lat)
        return dict(elevation=elevation, slope=float(np.degrees(np.arctan(np.hypot(*slope)))))

    def random_place(self, size_m):
        product, lon, lat = hirise.random_place(min(float(size_m), 600), np.random.default_rng())
        return dict(model=product, lon=lon, lat=lat)

    def mesh(self, key):
        return mesh_bytes(self.terrains[key])

    def ground(self, key):
        """For the test drive. Float32: points per side, spacing, heights with rocks, then class + 4 * kind of hazard for each point."""
        t = self.terrains[key]
        k = int(np.ceil(t.z.shape[0] / MAX_SIDE))
        z = t.z[::k, ::k]
        code = t.found.classes[::k, ::k] + 4 * t.found.kinds[::k, ::k]
        return np.concatenate([[z.shape[0], t.res * k], z.ravel(), code.ravel()]).astype("<f4").tobytes()

    def landscape(self, values, attempt=0):
        """Opens the surface around a terrain, which goes on without end. The step on the finest level suits the wheels of the rover."""
        s = Settings.from_dict(values).surface
        key = f"{zlib.crc32(json.dumps(s.as_dict(), sort_keys=True).encode()):08x}-{int(attempt)}"
        open_world(s, int(attempt))
        self.worlds[key] = s, int(attempt)
        self.worlds.move_to_end(key)
        while len(self.worlds) > KEEP:
            self.worlds.popitem(last=False)
        dx = finest(s)
        return dict(id=key, step=dx / s.scale, cells=TILE, levels=1 + round(np.log2(VIEW[bool(s.place)] / (TILE * dx))))

    def tile(self, key, level, i, j):
        job = *self.worlds[key], int(level), int(i), int(j)
        return self.pool.submit(tile, *job).result() if self.pool else tile(*job)

    def picture(self, key, name):
        t = self.terrains[key]
        return png(t.colours if name == "natural" else export.CLASS_COLOURS[t.found.classes])

    def save(self, key, world_name=None, mars_gravity=False, nodes=export.MAX_NODES):
        world_name = world_name or self.world_name
        if not re.fullmatch(r"[A-Za-z0-9_]+", world_name):
            raise ValueError("world name: only letters, digits and _")
        t = self.terrains[key]
        mark = zlib.crc32(json.dumps(t.settings.as_dict(), sort_keys=True).encode())
        folder = self.out / f"seed{t.settings.seed}_{mark:08x}"
        with self.busy:
            export.export(t, folder, world_name, export.MARS if mars_gravity else export.EARTH, nodes=nodes)
        return dict(folder=str(folder))

    def archive(self, key, world_name=None, mars_gravity=False):
        """The export as a zip file, with a coarser mesh because browsers have little memory."""
        folder = Path(self.save(key, world_name, mars_gravity, nodes=601)["folder"])
        path = folder.with_suffix(".zip")
        with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=1) as z:
            for p in sorted(folder.rglob("*")):
                if p.is_file():
                    z.write(p, Path(folder.name) / p.relative_to(folder))
        shutil.rmtree(folder)
        data = path.read_bytes()
        path.unlink()
        return data
