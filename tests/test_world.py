import numpy as np
import pytest

from marsterrain import terrain
from marsterrain.hazards import BEDROCK, ROCK, SAND
from marsterrain.params import Settings
from marsterrain.world import World


@pytest.fixture(scope="module")
def world():
    return World(Settings(seed=4, rocks=0.12))


def test_windows_fit_together(world):
    a, b = world.window(-40, 30, 120, 150, world.dx, colours=True), world.window(20, 100, 90, 130, world.dx, colours=True)
    assert np.allclose(a.z[60:, 70:], b.z[:60, :80], atol=1e-6)
    assert np.array_equal(a.material[60:, 70:], b.material[:60, :80]) and np.array_equal(a.soft[60:, 70:], b.soft[:60, :80])
    assert np.allclose(a.colours[60:, 70:], b.colours[:60, :80])


def test_every_rock_belongs_to_one_window(world):
    count = lambda *at: world.window(*at, world.dx).count
    assert count(0, 0, 100, 160) == count(0, 0, 100, 80) + count(0, 80, 100, 80)


@pytest.mark.parametrize("level", [1, 2, 3, 4, 5])
def test_coarser_grids_show_the_same_surface(world, level):
    k = 2**level
    fine, wide = world.window(0, 0, 321, 321, world.dx), world.window(0, 0, 320 // k + 1, 320 // k + 1, world.dx * k)
    clear = fine.material[::k, ::k] != ROCK
    assert np.std((fine.z[::k, ::k] - wide.z)[clear]) < 0.02 + 0.04 * world.dx * k


def test_far_from_the_terrain(world):
    w = world.window(10**6, -10**6, 65, 65, world.dx)
    assert np.isfinite(w.z).all() and np.ptp(w.z) < 5


@pytest.mark.parametrize("key,share", [("sand", 0.2), ("sand", 0.6), ("rocks", 0.05), ("rocks", 0.2)])
def test_wanted_shares_are_met(key, share):
    t = terrain.build(Settings(seed=2, **{key: share}, rock_min=0.15, clustering=0.3, res=0.03))
    if key == "sand":
        assert np.mean(t.material == SAND) == pytest.approx(share, abs=0.05)
    else:
        d = 5 * np.array([r.d for r in t.rocks])
        want = share * np.exp(-(1.79 + 0.152 / share) * 0.4)
        assert np.sum(np.pi / 4 * d**2) / 150**2 == pytest.approx(want, rel=0.25)


def test_bedrock_without_sand():
    t = terrain.build(Settings(seed=2, bedrock=0.5, sand=0, rocks=0, res=0.05))
    assert np.mean(t.material == BEDROCK) == pytest.approx(0.45, abs=0.08)       # the cracks count as regolith
