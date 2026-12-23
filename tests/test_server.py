import io
import json
import threading
import urllib.error
import urllib.request
import zipfile
from http.server import ThreadingHTTPServer

import numpy as np
import pytest

from marsterrain import app, server
from marsterrain.params import Settings


@pytest.fixture
def ask(tmp_path):
    handler = type("H", (server.Handler,), dict(app=app.App(tmp_path, "mars")))
    s = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=s.serve_forever, daemon=True).start()

    def call(path, data=None, **headers):
        body = None if data is None else json.dumps(data).encode()
        request = urllib.request.Request(f"http://127.0.0.1:{s.server_port}{path}", body, {"Content-Type": "application/json"} | headers)
        with urllib.request.urlopen(request) as r:
            raw = r.read()
            return json.loads(raw) if r.headers["Content-Type"] == "application/json" else raw

    yield call
    s.shutdown()


def test_make_look_and_export(ask, tmp_path):
    assert set(ask("/api/settings")["defaults"]) == set(Settings().as_dict())
    made = ask("/api/terrain", dict(settings=dict(size=8, res=0.04, seed=3)))
    data = np.frombuffer(ask(f"/api/terrain/{made['id']}/mesh"), "<f4")
    n = int(data[0])
    assert n == 201 and len(data) == 3 + n * n + 9 * int(data[2])
    for name in ("natural", "hazards"):
        assert ask(f"/api/terrain/{made['id']}/{name}.png")[:4] == b"\x89PNG"
    out = ask("/api/export", dict(id=made["id"], world_name="dbg_world"))
    assert 'world name="dbg_world"' in open(out["folder"] + "/world.sdf").read()


def test_archive(tmp_path):
    engine = app.App(tmp_path, "mars")
    data = engine.archive(engine.make(dict(size=8, res=0.04), False)["id"], "dbg_world")
    names = zipfile.ZipFile(io.BytesIO(data)).namelist()
    assert any(n.endswith("/world.sdf") for n in names) and any(n.endswith("/meshes/terrain.glb") for n in names)
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("settings", [dict(size=1e6), dict(nonsense=1), dict(rocks="many")])
def test_bad_settings_get_a_message(ask, settings):
    with pytest.raises(urllib.error.HTTPError) as e:
        ask("/api/terrain", dict(settings=settings))
    assert e.value.code == 400 and json.loads(e.value.read())["error"]


def test_foreign_hosts_and_paths_are_refused(ask):
    for path, headers in (("/api/settings", dict(Host="evil.example")), ("/../params.py", {})):
        with pytest.raises(urllib.error.HTTPError) as e:
            ask(path, **headers)
        assert e.value.code in (403, 404)
