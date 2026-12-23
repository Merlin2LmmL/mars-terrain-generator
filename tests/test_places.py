import numpy as np
import planet
import pytest
from scipy.ndimage import gaussian_filter

from marsterrain import hirise, terrain
from marsterrain.hazards import ROCK
from marsterrain.mola import RADIUS
from marsterrain.params import Settings
from marsterrain.world import World

LON, LAT = 77.405, 18.49
PLACE = f"DTEEC_002387_1985_003798_1985_A01,{LON},{LAT}"


def shape(x, y):
    bumps = 0.25 * np.sin(x / 1.9) * np.sin(y / 2.3 + 1) + 0.1 * np.sin(x / 1.1 + y / 1.4)
    return 700 + 4 * np.exp(-(x**2 + (y + 10)**2) / 300) + 0.05 * x + bumps


@pytest.fixture
def hill(monkeypatch):
    """A made-up measured model that ends 60 m west of the place."""
    planet.use(monkeypatch)

    def heights(product, lon, lat, cell=1.0):
        x, y = np.radians(lon - LON) * RADIUS * np.cos(np.radians(LAT)), np.radians(lat - LAT) * RADIUS
        return np.where(x > -60, shape(x, y), np.nan)
    monkeypatch.setattr(hirise, "heights", heights)


def test_measured_shape_is_kept(hill):
    t = terrain.build(Settings(place=PLACE, size=12, res=0.04, rocks=0.03))
    x = (np.arange(t.z.shape[0]) - 150) * 0.2
    clear = gaussian_filter((t.material == ROCK).astype(float), 5) < 0.01
    a, b = (gaussian_filter(v, 3 / 0.2) for v in (t.z * 5, shape(x[None, :], x[:, None])))
    assert np.std((a - b)[clear]) < 0.06 and np.std(b) > 0.8
    assert t.info["source"] == "real place" and np.mean(t.origin == terrain.MEASURED) > 0.9


def test_small_shapes_are_added(hill):
    t = terrain.build(Settings(place=PLACE, size=12, res=0.04, rocks=0, sand=0, bedrock=0))
    z = t.z * 5
    assert 0.005 < np.std(z - gaussian_filter(z, 1 / 0.2)) < 0.2


def test_the_surface_goes_on_beyond_the_model(hill):
    w = World(Settings(place=PLACE, size=12, rocks=0)).window(0, -1200, 41, 1201, 0.1)
    assert np.isfinite(w.z).all() and np.abs(np.diff(w.z, axis=1)).max() < 0.5
    assert (w.origin[:, :300] == terrain.MODELLED).all() and (w.origin[:, 900:] == terrain.MEASURED).all()


def test_places_outside_the_model_are_refused(hill):
    with pytest.raises(ValueError, match="no-data"):
        World(Settings(place=PLACE.replace(str(LON), str(LON - 0.01))))


def test_bad_places_are_refused():
    with pytest.raises(ValueError):
        Settings(place="somewhere")
    with pytest.raises(ValueError):
        hirise.open_model("../secret")
