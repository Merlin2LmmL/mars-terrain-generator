"""Local web view: mars-terrain ui"""
import io
import json
import re
import threading
import webbrowser
import zlib
from collections import OrderedDict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib import resources
from pathlib import Path

import numpy as np
from PIL import Image

from . import export, look, terrain
from .params import FIELDS, GROUPS, PRESETS, REGIONS, Settings
from .sources import SOURCES

TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript", ".css": "text/css", ".png": "image/png"}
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

    def save(self, key, world_name, mars_gravity):
        world_name = world_name or self.world_name
        if not re.fullmatch(r"[A-Za-z0-9_]+", world_name):
            raise ValueError("world name: only letters, digits and _")
        t = self.terrains[key]
        mark = zlib.crc32(json.dumps(t.settings.as_dict(), sort_keys=True).encode())
        folder = self.out / f"seed{t.settings.seed}_{mark:08x}"
        with self.busy:
            export.export(t, folder, world_name, export.MARS if mars_gravity else export.EARTH)
        return dict(folder=str(folder), files=sorted(str(p.relative_to(folder)) for p in folder.rglob("*") if p.is_file()))


class Handler(BaseHTTPRequestHandler):
    app: App

    def reply(self, body, kind="application/json", code=200):
        body = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def local(self):
        """Other websites must not be able to use this server through the browser."""
        if self.headers.get("Host", "").rsplit(":", 1)[0] in ("127.0.0.1", "localhost"):
            return True
        self.reply(dict(error="only local requests"), code=403)

    def do_GET(self):
        if not self.local():
            return
        path = self.path.split("?")[0].strip("/")
        if path == "api/settings":
            return self.reply(settings_info())
        if path.startswith("api/terrain/"):
            _, _, key, part = path.split("/")
            t = self.app.terrains.get(key)
            if t is None:
                return self.reply(dict(error="terrain no longer in memory"), code=404)
            if part == "mesh":
                return self.reply(mesh_bytes(t), "application/octet-stream")
            if part == "natural.png":
                return self.reply(png((look.colours(t) * 255).astype(np.uint8)), "image/png")
            if part == "hazards.png":
                return self.reply(png(export.CLASS_COLOURS[t.found.classes]), "image/png")
        root = resources.files("marsterrain").joinpath("web")
        file = root.joinpath(path or "index.html")
        if ".." in path or not file.is_file():
            return self.reply(dict(error="not found"), code=404)
        self.reply(file.read_bytes(), TYPES.get(Path(path or "index.html").suffix, "text/plain"))

    def do_POST(self):
        if not self.local():
            return
        if self.headers.get("Content-Type") != "application/json":
            return self.reply(dict(error="JSON expected"), code=415)
        try:
            data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            if self.path == "/api/terrain":
                return self.reply(self.app.make(data["settings"], bool(data.get("preview"))))
            if self.path == "/api/export":
                return self.reply(self.app.save(data["id"], data.get("world_name"), data.get("mars_gravity")))
            self.reply(dict(error="not found"), code=404)
        except (ValueError, TypeError) as e:
            self.reply(dict(error=str(e)), code=400)
        except KeyError:
            self.reply(dict(error="terrain no longer in memory"), code=404)

    def log_message(self, *args):
        pass


def serve(port, out, world_name="mars", browser=True):
    handler = type("LocalHandler", (Handler,), dict(app=App(out, world_name)))
    server = ThreadingHTTPServer(("127.0.0.1", port), handler)
    url = f"http://127.0.0.1:{server.server_port}"
    print(f"{url}   (stop with Ctrl+C)", flush=True)
    if browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
