import numpy as np
import pytest

from marsterrain import landforms, relief


def test_crater_depths_match_the_literature():
    assert landforms.crater_depth(10, 0) == pytest.approx(2.0, abs=0.05)
    assert landforms.crater_depth(27, 1) == pytest.approx(0.3, abs=0.02)


def test_crater_is_carved():
    dz, _ = landforms.craters(400, 0.1, [[20, 20, 12, 0.0]], np.random.default_rng(0))
    assert dz.min() == pytest.approx(-landforms.crater_depth(12, 0), rel=0.05)
    assert 0.2 < dz.max() < 0.6


def test_ledges_make_steps_of_the_wanted_height():
    y, x = np.mgrid[0:800, 0:800] * 0.1
    out, mask = landforms.ledges(0.06 * x, 0.1, 1.5, 1.0, np.random.default_rng(2))
    rise = out[:, 8:] - out[:, :-8]           # over 0.8 m
    assert np.percentile(rise, 99.5) > 0.7
    assert mask.max() > 0.9


def test_no_ledges_when_switched_off():
    z = np.random.default_rng(0).normal(size=(50, 50))
    assert landforms.ledges(z, 0.1, 0, 1, None)[0] is z


def test_fill_level_covers_the_share():
    bed = relief.smooth_noise(300, 0.2, 10, np.random.default_rng(1))
    assert np.mean(landforms.fill_level(bed, 0.2, 5, 0.4) > bed) == pytest.approx(0.4, abs=0.01)


def test_ripple_spacing_and_direction():
    z = landforms.ripples(1024, 0.1, 3.0, 0.2, 0, np.random.default_rng(0))
    p = np.abs(np.fft.rfft(z - z.mean(), axis=1))**2
    f = np.fft.rfftfreq(1024, 0.1)
    assert 2.0 < 1 / np.sum(f * p.mean(0)) * p.mean(0).sum() < 3.6
    assert z.min() >= 0 and z.max() <= 0.2 * 1.01


def test_field_has_the_requested_spectrum():
    from marsterrain import stats
    f = np.geomspace(0.005, 0.2, 10)
    p = 1e-3 * f**-3.2
    z = np.mean([stats.radial_psd(relief.synth_field(f, p, 512, 0.5, np.random.default_rng(i)), 0.5, np.array([0.02, 0.04, 0.08, 0.16, 0.5])) for i in range(4)], 0)
    want = 1e-3 * np.array([0.03, 0.06, 0.12, 0.3])**-3.2
    assert np.all(np.abs(np.log(z / want)) < 0.45)


def test_slabs_are_flat_plates():
    y, x = np.mgrid[0:400, 0:400] * 0.05
    bed = 0.3 * np.sin(x) * np.sin(y)
    where = np.zeros((400, 400), bool)
    where[:, 200:] = True
    out = landforms.slabs(bed, 0.05, 2.0, np.random.default_rng(0), where)
    assert np.array_equal(out[:, :200], bed[:, :200])
    bend = lambda z: np.median(np.abs(z[:, 200:-2] - 2 * z[:, 201:-1] + z[:, 202:]))
    assert bend(out) < 0.5 * bend(bed)
