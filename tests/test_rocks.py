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
    r = np.random.default_rng(3)
    groups = rocks.make(np.array([5.0, 2.0, 7.5]), np.array([5.0, 3.0, 8.0]), np.array([2.0, 0.6, 1.1]), np.zeros(3), 0.3, 0.7, r.uniform(size=(3, 5)), r.normal(size=(3, 3)))
    x = np.arange(501) * 0.02
    top = rocks.tops(groups, x, x, 0.02)
    seen = 0
    for rock in (q for g in groups for q in g.rocks()):
        a, b, c = (rock.vertices[rock.faces[:, i]] for i in range(3))
        centre = (a + b + c) / 3 + [rock.x, rock.y, 0]
        normal = np.cross(b - a, c - a)
        for px, py, pz in centre[normal[:, 2] > 0.7 * np.linalg.norm(normal, axis=1)]:
            i, j = round(py / 0.02), round(px / 0.02)
            assert top[i - 1:i + 2, j - 1:j + 2].max() == pytest.approx(pz, abs=0.06)
            seen += 1
        assert top.max() >= rock.vertices[:, 2].max() - 0.05
    assert seen > 20


def test_faces_point_outwards():
    for family in ("angular", "flat", "round"):
        for s in rocks.shapes(family):
            a, b, c = (s.vertices[s.faces[:, i]] for i in range(3))
            assert np.all(np.sum(np.cross(b - a, c - a) * (a - s.vertices.mean(0)), 1) > 0)


def test_large_rocks_do_not_overlap():
    x, y, d = np.array([0, 0.5, 5, 0.3]), np.zeros(4), np.array([2.0, 1.0, 1.0, 0.2])
    assert rocks.apart(x, y, d).tolist() == [True, False, True, True]


def test_height_and_burial_match_the_landing_sites():
    r, n = np.random.default_rng(0), 20000
    g = r.normal(size=(n, 3))
    groups = rocks.make(np.zeros(n), np.zeros(n), np.ones(n), np.zeros(n), 0.2, 0.55, r.uniform(size=(n, 5)), g)
    tall = np.concatenate([q.vertices[..., 2].max(1) for q in groups])
    assert tall.mean() == pytest.approx(0.5, abs=0.02)          # Golombek et al. (2021)
    sunk = 0.2 + 0.2 * g[:, 2]
    assert np.mean(sunk < 0.1) == pytest.approx(0.37, abs=0.08) and np.mean(sunk > 0.5) == pytest.approx(0.08, abs=0.03)
