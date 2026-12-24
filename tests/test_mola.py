import numpy as np
import planet
import pytest

from marsterrain import mola, terrain
from marsterrain.params import Settings


@pytest.fixture
def slope(monkeypatch):
    planet.use(monkeypatch)


def test_gradient(slope):
    elevation, (east, north) = mola.place(0.001, 0.001)
    assert abs(elevation) < 40
    assert east == pytest.approx(10 / 200, rel=0.01) and north == pytest.approx(-20 / 200, rel=0.01)


@pytest.mark.parametrize("step", [1, 4, 16])
def test_heights_between_the_cells(slope, step):
    lon = np.array([0.1, 0.1 + mola.STEP, 1.0])
    z = mola.heights(lon, np.zeros(3), step)
    assert z[1] - z[0] == pytest.approx(10, abs=0.5)
    assert z[2] - z[0] == pytest.approx(10 * 0.9 / mola.STEP, rel=0.01)


def test_distances_on_the_sphere():
    lon, lat = mola.to_degrees(np.array([0.0, 100e3]), np.array([50e3, 0.0]), 20, 60)
    assert lat[0] - 60 == pytest.approx(np.degrees(50e3 / mola.RADIUS)) and lon[0] == pytest.approx(20)
    assert lon[1] - 20 == pytest.approx(np.degrees(100e3 / mola.RADIUS / np.cos(np.radians(60))), rel=0.01)


def test_estimated_terrain_follows_the_measured_slope(slope):
    t = terrain.build(Settings(place="global,0.001,0.001", size=30, res=0.05, relief=0, hazards=0, craters=0))
    gy, gx = np.gradient(t.z.astype(float), t.res)
    assert gx.mean() == pytest.approx(0.05, abs=0.01) and gy.mean() == pytest.approx(-0.1, abs=0.01)
    assert t.info["source"] == "estimated from global data" and (t.origin == terrain.MODELLED).all()


def test_poles_are_refused():
    with pytest.raises(ValueError):
        mola.place(0, 89)


def test_global_maps():
    assert mola.value("elevation", -133.8, 18.65) > 17000 and mola.value("elevation", 70, -42) < -5000
    for name, about in mola.catalogue().items():
        assert mola.globe(name).shape == (1440, 2880) and about["low"] < np.nanmedian(mola.globe(name)) < about["high"]


def test_the_report_describes_the_moved_terrain(slope):
    here, there = (terrain.generate(Settings(size=5, place="global,0.1,0.1", east=east)).info for east in (0, 2000))
    assert there["elevation_m"] - here["elevation_m"] == pytest.approx(10e3 * 10 / 200, abs=15)      # 2 km in the model are 10 km
    assert there["slope_deg"] == pytest.approx(np.degrees(np.arctan(np.hypot(10, 20) / 200)), abs=0.1)
