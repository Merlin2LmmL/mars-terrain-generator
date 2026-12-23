import numpy as np
import pytest

from marsterrain import rocks


@pytest.mark.parametrize("k", [0.03, 0.07, 0.2])
def test_area_share_follows_golombek(k):
    d = rocks.sample_diameters(k, 4e5, 0.2, 5, np.random.default_rng(1))
    for limit in (0.2, 0.5, 1.0):
        share = np.sum(np.pi / 4 * d[d >= limit]**2) / 4e5
        assert share == pytest.approx(rocks.covered_share(k, limit) - rocks.covered_share(k, 5), rel=0.08)


def test_no_rocks():
    assert len(rocks.sample_diameters(0, 1e4, 0.2, 3, np.random.default_rng(1))) == 0


def test_mesh_and_height_field_agree():
    r = rocks.make_rock(5, 5, 2.0, 0.0, 0.3, 1.0, np.random.default_rng(3))
    z = np.zeros((501, 501))
    rocks.stamp(z, 0.02, r)
    assert z.max() == pytest.approx(r.vertices[:, 2].max(), abs=0.03)
    a, b, c = (r.vertices[r.faces[:, i]] for i in range(3))
    centre = (a + b + c) / 3 + [r.x, r.y, 0]
    up = np.cross(b - a, c - a)[:, 2] > 0
    top = centre[up & (centre[:, 2] > 0.05)]
    assert np.allclose(rocks.upper_surface(r, top[:, 0], top[:, 1]), top[:, 2], atol=1e-6)


def test_faces_point_outwards():
    for family in ("angular", "flat", "round"):
        for s in rocks.shapes(family):
            a, b, c = (s.vertices[s.faces[:, i]] for i in range(3))
            assert np.all(np.sum(np.cross(b - a, c - a) * (a - s.vertices.mean(0)), 1) > 0)


def test_rocks_gather_where_the_weight_is():
    w = np.ones((100, 100))
    w[:, 50:] = 9
    p = rocks.place(np.full(4000, 0.2), w, 100, np.random.default_rng(0))
    assert np.mean(p[:, 0] > 50) == pytest.approx(0.9, abs=0.02)
