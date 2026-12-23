"""What the web view needs, used by the local server and by the version that runs in the browser."""
import io
import json
import re
import shutil
import threading
import zipfile
import zlib
from collections import OrderedDict
from pathlib import Path

import numpy as np
from PIL import Image

from . import export, look, terrain
from .params import FIELDS, GROUPS, PRESETS, REGIONS, Settings
from .sources import SOURCES

MAX_SIDE = 750      # height points per side in the 3D view
KEEP = 4            # terrains held in memory
PREVIEW_CELLS = 400


def settings_info():
    return dict(fields={k: f.__dict__ for k, f in FIELDS.items()}, groups=GROUPS, sources=SOURCES, defaults=Settings().as_dict(), regions=REGIONS,
                presets={k: dict(de=p["de"], en=p["en"], values=Settings.preset(k).as_dict()) for k, p in PRESETS.items()})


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


class App:
    def __init__(self, out, world_name):
        self.out, self.world_name = Path(out).expanduser(), world_name
        self.terrains, self.busy, self.count = OrderedDict(), threading.Lock(), 0

    def make(self, values, preview):
        s = Settings.from_dict(values)
        with self.busy:
            if preview:
                coarse = next((c for c in (1, 2, 3, 4, 6) if s.size / s.res / c <= PREVIEW_CELLS), 6)
                t = terrain.build(s, coarse=coarse)
            else:
                t = terrain.generate(s)
            self.count += 1
            key = str(self.count)
            self.terrains[key] = t
            while len(self.terrains) > KEEP:
                self.terrains.popitem(last=False)
        return dict(id=key, preview=preview, info=t.info, result=export.summary(t), task=export.task_dict(t), size=t.size)

    def mesh(self, key):
        return mesh_bytes(self.terrains[key])

    def picture(self, key, name):
        t = self.terrains[key]
        return png((look.colours(t) * 255).astype(np.uint8) if name == "natural" else export.CLASS_COLOURS[t.found.classes])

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
