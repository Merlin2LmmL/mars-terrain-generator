import numpy as np
import pytest

from marsterrain import hazards
from marsterrain.params import Settings

S = Settings(size=10)
N = 501


def flat():
    return np.zeros((N, N)), np.zeros((N, N), np.uint8), np.zeros((N, N), bool)


@pytest.mark.parametrize("deg,want", [(5, 0), (16, 1), (25, 2)])
def test_ramps(deg, want):
    z, m, soft = flat()
    z += np.arange(N) * 0.02 * np.tan(np.radians(deg))
    a = hazards.assess(z, 0.02, S, m, soft)
    assert np.median(a.classes) == want
    assert np.median(a.slope) == pytest.approx(deg, abs=0.1)


@pytest.mark.parametrize("height,kind", [(0.02, 0), (0.10, hazards.EDGE)])
def test_steps(height, kind):
    z, m, soft = flat()
    z[:, 250:] = height
    a = hazards.assess(z, 0.02, S, m, soft)
    assert a.kinds[250, 250] == kind


def test_rock_is_an_obstacle_and_soft_sand_is_found():
    z, m, soft = flat()
    z[200:210, 200:210], m[200:210, 200:210] = 0.2, hazards.ROCK
    soft[400:450, 400:450] = True
    a = hazards.assess(z, 0.02, S, m, soft)
    assert a.kinds[200, 200] == hazards.OBSTACLE
    assert a.kinds[425, 425] == hazards.SOFT_SAND and a.classes[425, 425] == hazards.RISKY


def test_safe_path_goes_around_the_wall():
    z, m, soft = flat()
    z[60:440, 245:255] = 0.3
    a = hazards.assess(z, 0.02, S, m, soft)
    t = hazards.plan_task(a, 0.02, S, np.random.default_rng(0), starts=40)
    assert t.direct_blocked and 1.05 <= t.length / t.direct <= 2.5
    i, j = (t.path[:, 1] / 0.02).astype(int), (t.path[:, 0] / 0.02).astype(int)
    assert np.all(a.classes[i, j] < 2)


def test_no_task_when_everything_is_blocked():
    z, m, soft = flat()
    z[::8] = 0.5
    assert hazards.plan_task(hazards.assess(z, 0.02, S, m, soft), 0.02, S, np.random.default_rng(0)) is None
