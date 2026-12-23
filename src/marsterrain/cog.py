"""Reads parts of the cloud-optimised GeoTIFFs of USGS (float32, tiled, deflate) without GDAL, so that it also works in the browser."""
import struct
import zlib

import numpy as np

from .net import get_many

SIZES = {1: 1, 2: 1, 3: 2, 4: 4, 5: 8, 11: 4, 12: 8, 16: 8}
CODES = {1: "B", 2: "s", 3: "H", 4: "I", 11: "f", 12: "d", 16: "Q"}


class Cog:
    """width, height, res (m), left and top (m, equirectangular); read() loads only the tiles it needs."""

    def __init__(self, url, head=65536):
        self.url = url
        self.data = get_many([(url, 0, head)])[0]
        if self.data[:4] not in (b"II*\0", b"II+\0"):
            raise ValueError(f"not a little-endian TIFF: {url}")
        self.big = self.data[2] == 43
        self.levels, at = [], struct.unpack_from("<Q" if self.big else "<I", self.data, 8 if self.big else 4)[0]
        while at:
            tags, at = self._directory(at)
            self.levels.append(tags)
        t = self.levels[0]
        if t[259][0] not in (8, 32946) or t[258][0] != 32 or t.get(339, (1,))[0] != 3:
            raise ValueError(f"unexpected TIFF layout: {url}")
        self.width, self.height, self.res = t[256][0], t[257][0], t[33550][0]
        self.left, self.top = t[33922][3], t[33922][4]
        self.tiles = {}

    def _bytes(self, at, size):
        while at + size > len(self.data):
            self.data += get_many([(self.url, len(self.data), len(self.data) + 262144)])[0]
        return self.data[at:at + size]

    def _directory(self, at):
        count_code, entry, inline = ("<Q", 20, 8) if self.big else ("<H", 12, 4)
        k = struct.calcsize(count_code)
        count = struct.unpack(count_code, self._bytes(at, k))[0]
        tags = {}
        for i in range(count):
            raw = self._bytes(at + k + i * entry, entry)
            tag, kind = struct.unpack_from("<HH", raw)
            n = struct.unpack_from("<Q" if self.big else "<I", raw, 4)[0]
            if kind not in CODES:
                continue
            size = SIZES[kind] * n
            value = raw[-inline:]
            if size > inline:
                value = self._bytes(struct.unpack("<Q" if self.big else "<I", value)[0], size)
            tags[tag] = value[:size] if kind == 2 else struct.unpack(f"<{n}{CODES[kind]}", value[:size])
        end = at + k + count * entry
        return tags, struct.unpack("<Q" if self.big else "<I", self._bytes(end, inline))[0]

    def _load(self, level, wanted):
        """Fetches the tiles that are not in memory at the same time."""
        t = self.levels[level]
        w, h, offset, size = t[322][0], t[323][0], t[324], t[325]
        wanted = [i for i in wanted if (level, i) not in self.tiles]
        filled = [i for i in wanted if size[i]]
        data = dict(zip(filled, get_many([(self.url, offset[i], offset[i] + size[i]) for i in filled])))
        for i in wanted:
            a = np.full((h, w), np.nan, np.float32)
            if i in data:
                raw = np.frombuffer(zlib.decompress(data[i]), "<u4").reshape(h, w)
                if t.get(317, (1,))[0] == 2:
                    raw = np.cumsum(raw, axis=1, dtype=np.uint32)
                a = raw.view("<f4").copy()
                a[np.abs(a) > 1e6] = np.nan
            self.tiles[level, i] = a

    def read(self, col, row, width, height, level=0):
        """Heights with NaN for gaps and for everything outside the file."""
        t = self.levels[level]
        tw, th, across = t[322][0], t[323][0], -(-t[256][0] // t[322][0])
        out = np.full((height, width), np.nan, np.float32)
        self._load(level, [ty * across + tx for ty in range(max(0, row // th), min(-(-t[257][0] // th), (row + height - 1) // th + 1))
                           for tx in range(max(0, col // tw), min(across, (col + width - 1) // tw + 1))])
        for ty in range(max(0, row // th), min(-(-t[257][0] // th), (row + height - 1) // th + 1)):
            for tx in range(max(0, col // tw), min(across, (col + width - 1) // tw + 1)):
                y0, y1 = max(row, ty * th), min(row + height, (ty + 1) * th, t[257][0])
                x0, x1 = max(col, tx * tw), min(col + width, (tx + 1) * tw, t[256][0])
                if y1 > y0 and x1 > x0:
                    out[y0 - row:y1 - row, x0 - col:x1 - col] = self.tiles[level, ty * across + tx][y0 - ty * th:y1 - ty * th, x0 - tx * tw:x1 - tx * tw]
        return out
