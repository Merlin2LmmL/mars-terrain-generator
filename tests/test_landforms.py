import numpy as np
import pytest

from marsterrain import landforms
from marsterrain.noise import smooth

KEY = (0, 0)
X = np.arange(400) * 0.1
noise = lambda name, wavelength, octaves=1: smooth(KEY, name, X, X, wavelength, octaves)


def test_crater_depths_match_the_literature():
    assert landforms.crater_depth(10, 0) == pytest.approx(2.0, abs=0.05)
    assert landforms.crater_depth(27, 1) == pytest.approx(0.3, abs=0.02)


def test_crater_is_carved():
    dz, _ = landforms.craters(X, X, [[20, 20, 12, 0.0, *[0.5] * 11]])
    assert dz.min() == pytest.approx(-landforms.crater_depth(12, 0), rel=0.05)
    assert 0.2 < dz.max() < 0.6


def test_crater_numbers():
    t = landforms.draw_craters(100 * 1e4, 2.0, 0.5, np.random.default_rng(0))
    assert np.sum(t[:, 0] > 5) == pytest.approx(200, abs=45) and np.sum(t[:, 0] > 10) == pytest.approx(50, abs=22)


def test_ledges_make_steps_of_the_wanted_height():
    x = np.arange(800) * 0.1
    z = np.tile(0.06 * x, (800, 1))
    out, mask = landforms.ledges(z, z, 1.5, 1.0, 0.3, lambda name, wavelength, octaves=1: smooth(KEY, name, x, x, wavelength, octaves))
    rise = out[:, 8:] - out[:, :-8]           # over 0.8 m
    assert np.percentile(rise, 99.5) > 0.7
    assert mask.max() > 0.9


def test_no_ledges_when_switched_off():
    z = np.random.default_rng(0).normal(size=(50, 50))
    assert landforms.ledges(z, z, 0, 1, 0, None)[0] is z


def test_ripple_spacing_and_direction():
    x = np.arange(1024) * 0.1
    z = landforms.ripples(x, x, 3.0, 0.2, 0, lambda name, wavelength, octaves=1: smooth(KEY, name, x, x, wavelength, octaves))
    p = np.abs(np.fft.rfft(z - z.mean(), axis=1))**2
    f = np.fft.rfftfreq(1024, 0.1)
    assert 2.0 < 1 / np.sum(f * p.mean(0)) * p.mean(0).sum() < 3.6
    assert z.min() >= 0 and z.max() <= 0.2 * 1.01


def test_slabs_are_flat_plates():
    bed = 0.3 * np.sin(X)[None, :] * np.sin(X)[:, None]
    where = np.zeros((400, 400), bool)
    where[:, 200:] = True
    out = landforms.slabs(bed, X, X, 2.0, KEY, where, noise, lambda x, y: 0.3 * np.sin(x) * np.sin(y))
    assert np.array_equal(out[:, :200], bed[:, :200])
    bend = lambda z: np.median(np.abs(z[:, 200:-2] - 2 * z[:, 201:-1] + z[:, 202:]))
    assert bend(out) < 0.5 * bend(bed)


def test_crater_rims_and_numbers_match_insight():
    assert landforms.rim_height(100, 0) == pytest.approx(3.6) and landforms.rim_height(100, 1) == pytest.approx(1.4)
    assert landforms.crater_number(20) == pytest.approx(1 / 16)
    assert landforms.crater_number(200) / landforms.crater_number(100) == pytest.approx(2**-3.2)


def test_lee_side_of_ripples_reaches_the_angle_of_repose():
    x = np.arange(1024) * 0.1
    z = landforms.ripples(x, x, 2.6, 0.17, 0, lambda name, wavelength, octaves=1: smooth(KEY, name, x, x, wavelength, octaves))
    slope = np.degrees(np.arctan(np.diff(z, axis=1) / 0.1))
    assert 24 < -np.percentile(slope, 1) < 31 and np.percentile(slope, 99) < 10
