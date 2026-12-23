"""Local web view: mars-terrain ui"""
import json
import multiprocessing
import os
import signal
import webbrowser
from concurrent.futures import ProcessPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib import resources
from pathlib import Path

from . import hirise
from .app import App, settings_info

TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript", ".css": "text/css", ".png": "image/png", ".bin": "application/octet-stream", ".z": "application/octet-stream"}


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
        if path == "api/models":
            return self.reply(hirise.catalog())
        if path.startswith("api/model/"):
            try:
                product, _, part = path[10:].partition(".")
                return self.reply(self.app.model_picture(product), "image/png") if part else self.reply(self.app.model(product))
            except (ValueError, OSError) as e:
                return self.reply(dict(error=str(e)), code=400)
        if path.startswith(("api/detail/", "api/global/")):
            _, kind, rest = path.split("/", 2)
            try:
                if kind == "global":
                    return self.reply(self.app.global_place(*map(float, rest.split(","))))
                product, *box = rest.removesuffix(".png").split(",")
                return self.reply(self.app.detail(product, *map(float, box)), "image/png")
            except (ValueError, TypeError, OSError) as e:
                return self.reply(dict(error=str(e)), code=400)
        if path.startswith("api/tile/"):
            try:
                return self.reply(self.app.tile(*path.split("/")[2:]), "application/octet-stream")
            except (KeyError, ValueError, TypeError, OSError) as e:
                return self.reply(dict(error=str(e)), code=404)
        if path.startswith("api/terrain/"):
            _, _, key, part = path.split("/")
            if key not in self.app.terrains:
                return self.reply(dict(error="terrain no longer in memory"), code=404)
            if part == "mesh":
                return self.reply(self.app.mesh(key), "application/octet-stream")
            if part == "ground":
                return self.reply(self.app.ground(key), "application/octet-stream")
            if part in ("natural.png", "hazards.png"):
                return self.reply(self.app.picture(key, part[:-4]), "image/png")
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
            if self.path == "/api/plan":
                return self.reply(self.app.plan(data["id"], data["settings"]))
            if self.path == "/api/landscape":
                return self.reply(self.app.landscape(data["settings"], data.get("attempt", 0)))
            if self.path == "/api/random":
                return self.reply(self.app.random_place(data["size_m"]))
            if self.path == "/api/export":
                return self.reply(self.app.save(data["id"], data.get("world_name"), data.get("mars_gravity")))
            self.reply(dict(error="not found"), code=404)
        except (ValueError, TypeError, OSError) as e:
            self.reply(dict(error=str(e)), code=400)
        except KeyError:
            self.reply(dict(error="terrain no longer in memory"), code=404)

    def log_message(self, *args):
        pass


def quiet():
    """Ctrl+C reaches the helpers as well, but the server ends them."""
    signal.signal(signal.SIGINT, signal.SIG_IGN)


def serve(port, out, world_name="mars", browser=True):
    handler = type("LocalHandler", (Handler,), dict(app=App(out, world_name)))
    server = ThreadingHTTPServer(("127.0.0.1", port), handler)
    count = min(8, os.cpu_count())
    pool = handler.app.pool = ProcessPoolExecutor(count, multiprocessing.get_context("spawn"), quiet)
    for _ in range(count):
        pool.submit(quiet)          # starts all of them now
    url = f"http://127.0.0.1:{server.server_port}"
    print(f"{url}   (stop with Ctrl+C)", flush=True)
    if browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    pool.shutdown(cancel_futures=True)
