import json

import numpy as np
import pytest

from marsterrain import cli, export, terrain
from marsterrain.params import PRESETS, Settings

SMALL = dict(size=10, res=0.04)


def test_same_seed_same_terrain():
    a, b = (terrain.build(Settings(seed=5, **SMALL)) for _ in range(2))
    assert np.array_equal(a.z, b.z) and np.array_equal(a.found.classes, b.found.classes)
    assert not np.array_equal(a.z, terrain.build(Settings(seed=6, **SMALL)).z)


def test_preview_shows_the_same_terrain():
    s = Settings(seed=5, size=12, rocks=0, res=0.02)
    fine, rough = terrain.build(s), terrain.build(s, coarse=3)
    assert rough.z.shape == (201, 201) and rough.task is None
    d = fine.z[::3, ::3] - rough.z
    assert np.std(d) < 0.12 * np.std(fine.z)
    assert np.mean(fine.material[::3, ::3] == rough.material) > 0.93


def test_changing_rocks_keeps_the_hills():
    a, b = (terrain.build(Settings(seed=5, rocks=k, **SMALL)) for k in (0, 0.1))
    assert a.info["rocks"] == 0 and b.info["rocks"] > 20
    assert np.median(np.abs((a.z - a.z.mean()) - (b.z - b.z.mean()))) < 0.02


@pytest.mark.parametrize("name", PRESETS)
def test_presets(name):
    t = terrain.build(Settings.preset(name, seed=2, **SMALL))
    assert np.isfinite(t.z).all() and t.z.min() == 0
    assert 0 < np.mean(t.found.classes == 2) < 0.6


@pytest.mark.parametrize("change", [dict(size=3), dict(rocks=0), dict(sand=0), dict(bedrock=0), dict(hazards=0), dict(relief=0), dict(scale=1), dict(craters=0)])
def test_extreme_settings(change):
    assert np.isfinite(terrain.build(Settings(**(SMALL | change))).z).all()


@pytest.mark.parametrize("bad", [dict(size=1000), dict(region="moon"), dict(rock_min=1, rock_max=0.8), dict(detour_min=1.9, detour_max=1.2)])
def test_bad_settings_are_refused(bad):
    with pytest.raises(ValueError):
        Settings(**bad)


def test_export(tmp_path):
    t = terrain.generate(Settings(seed=3, **SMALL))
    for _ in range(2):              # writing into an existing folder is fine
        r = export.export(t, tmp_path)
    world = (tmp_path / "world.sdf").read_text()
    for name in ("firm", "rocks"):
        assert f"meshes/{name}.stl" in world and (tmp_path / "meshes" / f"{name}.stl").stat().st_size > 84
    truth = np.load(tmp_path / "truth.npz")
    assert np.array_equal(truth["classes"], t.found.classes)
    assert json.loads((tmp_path / "report.json").read_text())["settings"]["seed"] == 3
    assert r["result"]["modelled"] == 1
    assert "10.1016/j.pss.2021.105301" in (tmp_path / "report.md").read_text()


def test_task_only_on_request():
    t = terrain.generate(Settings(seed=1, **SMALL))
    assert t.task is None and export.task_dict(t) is None and "task_ok" not in t.info
    p = export.spawn(t)
    i, j = (int(round((p[k] + t.size / 2) / t.res)) for k in "yx")
    assert (t.found.classes[i - 5:i + 6, j - 5:j + 6] == 0).all()


def test_start_looks_where_the_way_is_free():
    t = terrain.generate(Settings(seed=1, task=True, **SMALL))
    yaw = export.task_dict(t)["start"]["yaw"]
    ways = [export.free_way(t, w) for w in np.radians(np.arange(0, 360, 30))]
    assert export.free_way(t, yaw) >= 0.9 * max(ways) > t.settings.rover_length


def test_batch(tmp_path):
    assert cli.main(["batch", "--count", "2", "--size", "8", "--res", "0.05", "--task", "--out", str(tmp_path), "--jobs", "2"]) == 0
    assert len((tmp_path / "index.csv").read_text().splitlines()) == 3
