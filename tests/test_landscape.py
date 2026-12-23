import numpy as np
import pytest

from marsterrain.app import TILE, App


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    return App(tmp_path_factory.mktemp("out"), "mars")


def parts(data, fine):
    n = TILE + 1
    rocks, low, high, _ = np.frombuffer(data, "<f4", 4)
    at, out = 16, dict(rocks=int(rocks), low=low, high=high)
    for name, kind, size in [("ground", "<f4", n * n), ("z", "<f4", n * n * fine), ("normals", "<i2", 4 * n * n), ("corners", "<f4", 9 * int(rocks)), ("colours", "u1", 4 * n * n), ("paint", "u1", 12 * int(rocks))]:
        out[name] = np.frombuffer(data, kind, size, at)
        at += out[name].nbytes
    assert at == len(data)
    return out


def test_landscape_continues_the_terrain(app):
    values = dict(size=10, seed=5)
    made = app.make(values, False)
    land = app.landscape(values, made["info"]["attempt"])
    buffer = np.frombuffer(app.ground(made["id"]), "<f4")
    n, step = int(buffer[0]), buffer[1]
    z = buffer[2:2 + n * n].reshape(n, n)
    tile = parts(app.tile(land["id"], 0, 0, 0), True)
    k = round(float(land["step"] / step), 5)
    assert k == int(k)
    middle = (n - 1) // 2
    same = z[middle::int(k), middle::int(k)][:TILE, :TILE]
    ours = tile["z"].reshape(TILE + 1, -1)[:same.shape[0], :same.shape[1]] - made["info"]["low_m"] / 5
    assert np.allclose(same, ours, atol=2e-3)


@pytest.mark.parametrize("level", [0, 3, 6])
def test_neighbouring_tiles_meet(app, level):
    land = app.landscape(dict(seed=5))
    a, b, c = (parts(app.tile(land["id"], level, *at), level == 0)["ground"].reshape(TILE + 1, TILE + 1) for at in ((40, -7), (40, -6), (41, -7)))
    assert np.allclose(a[:, -1], b[:, 0], atol=1e-5)
    assert np.allclose(a[-1], c[0], atol=1e-5)


def test_rocks_lie_on_their_tile(app):
    land = app.landscape(dict(seed=5, rocks=0.2))
    tile = parts(app.tile(land["id"], 0, 3, 3), True)
    assert tile["rocks"] > 0
    corners = tile["corners"].reshape(-1, 3)
    size = TILE * land["step"]
    assert corners[:, :2].min() > -1 and corners[:, :2].max() < size + 1
    assert tile["low"] - 1 < corners[:, 2].min() and corners[:, 2].max() < tile["high"] + 1
    assert tile["low"] <= tile["ground"].min() + 1e-4 and tile["ground"].max() <= tile["high"] + 1e-4


def test_unknown_landscape(app):
    with pytest.raises(KeyError):
        app.tile("nothing", 0, 0, 0)
