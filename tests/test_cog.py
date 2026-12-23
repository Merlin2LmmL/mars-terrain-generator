import struct
import zlib

import numpy as np
import pytest

from marsterrain import cog


def tiff(z, tile=16):
    """Smallest file with the layout USGS uses: float32 tiles, deflate, horizontal differences."""
    h, w = z.shape
    blocks = []
    for y in range(0, h, tile):
        for x in range(0, w, tile):
            a = np.zeros((tile, tile), "<f4")
            part = z[y:y + tile, x:x + tile]
            a[:part.shape[0], :part.shape[1]] = part
            raw = a.view("<u4").copy()
            raw[:, 1:] -= a.view("<u4")[:, :-1]
            blocks.append(zlib.compress(raw.tobytes()))
    n, tags, count = len(blocks), 13, struct.pack
    extra_at = 8 + 2 + tags * 12 + 4
    offsets_at, sizes_at, scale_at, tie_at = extra_at, extra_at + 4 * n, extra_at + 8 * n, extra_at + 8 * n + 24
    at = tie_at + 48
    offsets = [at + sum(map(len, blocks[:i])) for i in range(n)]
    short = lambda tag, v: count("<HHIHH", tag, 3, 1, v, 0)
    far = lambda tag, kind, k, v: count("<HHII", tag, kind, k, v)
    head = b"II*\0" + count("<IH", 8, tags) + b"".join([
        short(256, w), short(257, h), short(258, 32), short(259, 8), short(317, 2), short(322, tile), short(323, tile),
        far(324, 4, n, offsets_at), far(325, 4, n, sizes_at), short(339, 3), far(33550, 12, 3, scale_at), far(33922, 12, 6, tie_at), short(34735, 0),
    ]) + count("<I", 0)
    return head + count(f"<{n}I", *offsets) + count(f"<{n}I", *map(len, blocks)) + count("<3d", 1.0, 1.0, 0) + count("<6d", 0, 0, 0, 500.0, 900.0, 0) + b"".join(blocks)


@pytest.fixture
def heights(monkeypatch):
    z = np.random.default_rng(1).normal(-2500, 3, (40, 50)).astype("<f4")
    z[3, 5] = -3.4028227e38
    data = tiff(z)
    monkeypatch.setattr(cog, "get_many", lambda parts: [data[start:end] for _, start, end in parts])
    return z


def test_window_across_tiles(heights):
    c = cog.Cog("x", head=64)
    assert (c.width, c.height, c.res, c.left, c.top) == (50, 40, 1.0, 500.0, 900.0)
    assert np.array_equal(c.read(10, 12, 30, 20), heights[12:32, 10:40])


def test_gaps_and_outside_are_nan(heights):
    a = cog.Cog("x").read(-2, -2, 60, 50)
    assert np.isnan(a[5, 7]) and np.isnan(a[0]).all() and np.isnan(a[:, 55]).all()
    assert np.isnan(a).sum() == 60 * 50 - 40 * 50 + 1
