import numpy as np
import pytest

from marsterrain import hirise, world
from marsterrain.params import Settings

import planet

PRODUCT = "DTEEC_001414_1780_001612_1780_U01"


def test_both_elevation_models_meet_without_a_step(monkeypatch):
    planet.use(monkeypatch)
    _, west, south, east, north = next(f for f in hirise.catalog() if f[0] == PRODUCT)
    lon, lat = (west + east) / 2, (south + north) / 2
    ground = world.mola.heights

    def measured(product, at_lon, at_lat, cell=1.0):
        """40 m above the global model, falling to 10 m at the western edge."""
        z = ground(at_lon, at_lat) + 10 + 30 * np.clip((at_lon - west) / (lon - west), 0, 1)
        return np.where((at_lon > west) & (at_lon < east) & (at_lat > south) & (at_lat < north), z, np.nan)

    monkeypatch.setattr(hirise, "heights", measured)
    w = world.World(Settings(seed=1, place=f"{PRODUCT},{lon},{lat}", relief=0))
    edge = np.radians(west - lon) * world.mola.RADIUS * np.cos(np.radians(lat))
    x = np.arange(edge - 300, edge + 300, 4.0)
    y = np.arange(0, 40, 4.0)
    z, _, share = w.base(x, y, 4.0)
    assert share[0, 0] == 0 and share[0, -1] == 1
    trend = (z[:, -1] - z[:, 0]) / (len(x) - 1)
    assert np.abs(np.diff(z, axis=1) - trend[:, None]).max() < 1.5
    far = w._offset.at("offset", np.array([edge - 6000]), np.array([0.0]))
    assert far[0] == pytest.approx(w.shift, abs=1)
