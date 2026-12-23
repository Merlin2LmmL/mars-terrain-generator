import numpy as np
import pytest

from marsterrain import noise, relief, stats

KEY = (3, 0)
x, y = np.arange(200) * 0.5 + 31, np.arange(150) * 0.5 - 77


def test_every_window_shows_the_same_noise():
    whole = noise.smooth(KEY, "a", x, y, 9.0, 3)
    part = noise.smooth(KEY, "a", x[40:90], y[20:120], 9.0, 3)
    assert np.allclose(whole[20:120, 40:90], part, atol=1e-12)
    assert not np.allclose(whole, noise.smooth(KEY, "b", x, y, 9.0, 3))


def test_a_sum_of_layers_equals_its_layers():
    together = noise.layers(KEY, ["a", "b", "c"], x, y, 8.0, [1.0, 0.5, 0.25], bounded=True)
    single = [noise.layers(KEY, [name], x, y, 8.0 / 2**k, [0.5**k], bounded=k == 0) for k, name in enumerate("abc")]
    assert np.allclose(together, sum(single), atol=1e-12)


def test_unit_variance():
    far = np.arange(1500) * 1.0
    assert noise.smooth(KEY, "a", far, far, 12.0, 3).std() == pytest.approx(1, abs=0.03)


def test_layers_follow_the_wanted_spectrum():
    f = np.geomspace(0.005, 0.2, 10)
    waves = relief.octaves(relief.power_law(f, 1e-3 * f**-3.2))
    grid = np.arange(512) * 0.5
    shown = [(h, a) for h, a in waves if h >= 0.75]
    bins = np.array([0.02, 0.04, 0.08, 0.16, 0.3])
    z = np.mean([stats.radial_psd(noise.layers((i, 0), [f"{h:g}" for h, _ in shown], grid, grid, shown[0][0], [a for _, a in shown], True), 0.5, bins) for i in range(6)], 0)
    want = 1e-3 * np.array([0.028, 0.056, 0.11, 0.22])**-3.2
    assert np.all(np.abs(np.log(z / want)) < 0.5)


def test_resampling_keeps_values_and_slopes():
    a = np.add.outer(np.arange(12) * 2.0, np.arange(15) * -0.5)
    v, u = np.linspace(2, 8, 13), np.linspace(1.5, 11, 9)
    assert np.allclose(noise.resample(a, v, u), np.add.outer(2 * v, -0.5 * u))
    assert noise.sample(a, np.array([3.25]), np.array([4.5]))[0] == pytest.approx(3.25 * 2 - 2.25)
