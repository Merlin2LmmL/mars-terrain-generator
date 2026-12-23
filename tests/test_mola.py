import numpy as np
import pytest

from marsterrain import mola, terrain
from marsterrain.params import Settings


@pytest.fixture
def slope(monkeypatch, tmp_path):
    """A planet that rises 10 m per cell towards the east and falls 20 m per cell towards the north."""
    def get(url, start, end):
        i = (start - mola.FIRST) // 2 + np.arange((end - start) // 2)
        return (10 * (i % mola.WIDTH - 53347) + 20 * (i // mola.WIDTH - 26673)).astype("<i2").tobytes()
    monkeypatch.setattr(mola, "get", get)
    monkeypatch.setattr(mola, "CACHE", tmp_path)


def test_gradient(slope):
    elevation, (east, north) = mola.place(0.001, 0.001)
    assert abs(elevation) < 40
    assert east == pytest.approx(10 / 200, rel=0.01) and north == pytest.approx(-20 / 200, rel=0.01)
    assert mola.place(0.001, 0.001)[1][0] == east       # from the cache


def test_estimated_terrain_follows_the_measured_slope(slope):
    t = terrain.build(Settings(place="global,0.001,0.001", size=30, res=0.05, relief=0, hazards=0, craters=0))
    gy, gx = np.gradient(t.z.astype(float), t.res)
    assert gx.mean() == pytest.approx(0.05, abs=0.01) and gy.mean() == pytest.approx(-0.1, abs=0.01)
    assert t.info["source"] == "estimated from global data" and (t.origin == terrain.MODELLED).all()


def test_poles_are_refused():
    with pytest.raises(ValueError):
        mola.cells(0, 89)
