import numpy as np
import pytest

from marsterrain import export, terrain
from marsterrain.app import App
from marsterrain.params import Settings


@pytest.fixture(scope="module")
def plain():
    return terrain.generate(Settings(size=10, seed=5, rocks=0.03, hazards=0.1))


def test_a_moved_terrain_shows_the_same_ground(plain):
    moved = terrain.generate(Settings(size=10, seed=5, rocks=0.03, hazards=0.1, east=4, north=-2))
    a, b = plain.z[:-100, 200:], moved.z[100:, :-200]
    assert np.allclose(a - a.mean(), b - b.mean(), atol=1e-5)
    assert (plain.material[:-100, 200:] == moved.material[100:, :-200]).all()


def test_own_poses_are_kept(plain):
    s = plain.settings
    t = terrain.generate(Settings(**s.as_dict() | dict(start="-3,-3,90", goal="3.5,3")))
    task, spawn = export.task_dict(t), export.spawn(t)
    assert (task["start"]["x"], task["start"]["y"], task["start"]["yaw"]) == (-3, -3, pytest.approx(np.pi / 2, abs=1e-3))
    assert (task["goal"]["x"], task["goal"]["y"]) == (3.5, 3) and "yaw" not in task["goal"]
    assert spawn["x"] == -3 and task["safe_path_m"] >= task["straight_line_m"]
    assert task["path"][0][:2] == [-3, -3] and task["path"][-1][:2] == [3.5, 3]


def test_only_a_goal(plain):
    t = terrain.generate(Settings(**plain.settings.as_dict() | dict(goal="3,3,45")))
    task = export.task_dict(t)
    assert task["goal"]["yaw"] == pytest.approx(np.pi / 4, abs=1e-3) and task["safe_path_m"]


def test_chosen_goal_for_an_own_start(plain):
    t = terrain.generate(Settings(**plain.settings.as_dict() | dict(start="-4,-4", task=True, detour_min=1.0)))
    assert t.task is None or (export.task_dict(t)["start"]["x"] == -4 and len(t.task.path))


def test_no_way_to_the_goal(plain):
    t = terrain.generate(Settings(**plain.settings.as_dict() | dict(start="-3,-3", goal="3,3")))
    n = len(t.z)
    t.found.classes[:, n // 2 - 10:n // 2 + 10] = 2
    terrain.plan(t)
    task = export.task_dict(t)
    assert task["safe_path_m"] is None and task["path"] == [] and task["straight_line_blocked"]
    export.report_text(export.report(t))


def test_new_plan_without_a_new_terrain(tmp_path):
    app = App(tmp_path, "mars")
    values = dict(size=8, seed=5, rocks=0.03, hazards=0.1)
    made = app.make(values, False)
    assert made["task"] is None
    new = app.plan(made["id"], Settings(**values, start="-2,-2,0", goal="2,2").as_dict())
    assert new["spawn"]["x"] == -2 and new["task"]["goal"]["x"] == 2


@pytest.mark.parametrize("values", [dict(start="1"), dict(start="a,b"), dict(goal="40,0"), dict(east=1e9), dict(size=100, res=0.02), dict(start="nan,1")])
def test_wrong_values(values):
    with pytest.raises(ValueError):
        Settings(**values)
