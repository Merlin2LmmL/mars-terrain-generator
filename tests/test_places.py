import numpy as np
import pytest
from scipy.ndimage import gaussian_filter

from marsterrain import hirise, terrain
from marsterrain.hazards import ROCK
from marsterrain.params import Settings

PLACE = "DTEEC_002387_1985_003798_1985_A01,77.405,18.49"


@pytest.fixture
def hill(monkeypatch):
    """A made-up measured window, so that the tests need no internet."""
    def place(product, lon, lat, size_m, cell=1.0):
        n = int(np.ceil(size_m / cell)) + 1
        y, x = np.mgrid[0:n, 0:n] * cell
        noise = gaussian_filter(np.random.default_rng(0).normal(size=(n, n)), 2) * 0.3
        return 4 * np.exp(-((x - 40)**2 + (y - 30)**2) / 300) + 0.05 * x + noise, np.zeros((n, n), bool)
    monkeypatch.setattr(hirise, "place", place)
    return place


def test_measured_shape_is_kept(hill):
    s = Settings(place=PLACE, size=12, res=0.04, rocks=0.03)
    t = terrain.build(s)
    n = t.z.shape[0]
    real, _ = hill(None, 0, 0, 80)
    i = 10 + np.arange(n) * 0.2
    want = real[np.ix_(i.round().astype(int), i.round().astype(int))]
    clear = gaussian_filter((t.material == ROCK).astype(float), 5) < 0.01
    a, b = (gaussian_filter(v, 3 / 0.2) for v in (t.z * 5, want))
    d = (a - b)[clear]
    assert np.std(d) < 0.06 and np.std(b) > 0.8
    assert t.info["source"] == "real place" and np.mean(t.origin == terrain.MEASURED) > 0.9


def test_small_shapes_are_added(hill):
    t = terrain.build(Settings(place=PLACE, size=12, res=0.04, rocks=0, sand=0, bedrock=0))
    z = t.z * 5
    assert 0.005 < np.std(z - gaussian_filter(z, 1 / 0.2)) < 0.2


def test_bad_places_are_refused():
    with pytest.raises(ValueError):
        Settings(place="somewhere")
    with pytest.raises(ValueError):
        hirise.open_model("../secret")
