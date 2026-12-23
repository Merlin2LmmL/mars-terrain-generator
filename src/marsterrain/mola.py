"""Elevation of any place on Mars: blended MOLA and HRSC model of USGS (200 m grid, 16 bit, one strip per row) and coarse global maps."""
import json
import zlib
from functools import lru_cache
from importlib import resources

import numpy as np

from . import net
from .noise import sample

URL = "https://asc-pds-services.s3.us-west-2.amazonaws.com/mosaic/Mars/HRSC_MOLA_Blend/Mars_HRSC_MOLA_BlendDEM_Global_200mp_v2.tif"
FIRST, WIDTH, HEIGHT = 854272, 106694, 53347       # byte of the first height, columns, rows
STEP = 0.003374120830641                            # degrees
RADIUS = 3396190.0                                  # m, sphere used by the map projections
CELL = np.radians(STEP) * RADIUS                    # m
SPAN = 256                                          # columns read at once
rows = {}


def to_degrees(x, y, lon, lat):
    """Longitude and latitude of points x m east and y m north of a place, along great circles (azimuthal equidistant map)."""
    r = np.hypot(x, y)
    c, a, near = r / RADIUS, np.radians(lat), np.maximum(r, 1e-9)
    phi = np.arcsin(np.clip(np.cos(c) * np.sin(a) + y / near * np.sin(c) * np.cos(a), -1, 1))
    lam = np.arctan2(x * np.sin(c), near * np.cos(a) * np.cos(c) - y * np.sin(a) * np.sin(c))
    return (lon + np.degrees(lam) + 180) % 360 - 180, np.degrees(phi)


def check(lon, lat):
    if not -180 <= lon <= 180 or not -88 <= lat <= 88:
        raise ValueError("place must lie between 180 W and 180 E, 88 S and 88 N")


def _read(r0, r1, c0, c1, step):
    """Every step-th row r0..r1 and column c0..c1 (counted in steps) of the 200 m grid, NaN outside the measured area."""
    last = WIDTH // step
    spans = range(c0 // SPAN, c1 // SPAN + 1)
    inside = [r for r in range(r0, r1 + 1) if 0 <= r * step < HEIGHT]
    around = last // SPAN + 1
    missing = []            # one request for neighbouring blocks of a row
    for r in inside:
        for b in sorted({b % around for b in spans}):
            if (step, r, b) not in rows:
                if missing and missing[-1][0] == r and missing[-1][2] == b:
                    missing[-1][2] = b + 1
                else:
                    missing.append([r, b, b + 1])
    parts = []
    for r, a, b in missing:
        start = FIRST + 2 * r * step * WIDTH
        parts.append((URL, start + 2 * a * SPAN * step, start + 2 * min(b * SPAN * step, WIDTH)))
    for (r, a, b), data in zip(missing, net.get_many(parts) if parts else []):
        z = np.frombuffer(data, "<i2").astype(float)
        z[z == -32768] = np.nan
        z = np.pad(z, (0, (b - a) * SPAN * step - len(z)), constant_values=np.nan).reshape(-1, step)
        z = z[:, step // 2 - (step > 1):step // 2 + 1].mean(1)
        for k in range(a, b):
            rows[step, r, k] = z[(k - a) * SPAN:(k - a + 1) * SPAN]
    out = np.full((r1 - r0 + 1, len(spans) * SPAN), np.nan)
    for r in inside:
        out[r - r0] = np.concatenate([rows[step, r, b % around] for b in spans])
    return out[:, c0 - spans[0] * SPAN:c1 + 1 - spans[0] * SPAN]


def heights(lon, lat, step=1):
    """Elevation in m at points given in degrees, from every step-th measurement."""
    lon = np.unwrap(lon, period=360) if np.ptp(lon) > 180 else lon
    v, u = ((90 - lat) / STEP - 0.5) / step, ((lon + 180) / STEP - 0.5) / step
    if step > 1:
        v, u = v, u - (step // 2 - 0.5) / step
    r0, c0 = int(np.floor(v.min())) - 1, int(np.floor(u.min())) - 1
    z = _read(r0, int(np.floor(v.max())) + 2, c0, int(np.floor(u.max())) + 2, step)
    return sample(z, v - r0, u - c0)


@lru_cache
def catalogue():
    """What the global maps show: factor, offset, unit, source."""
    return json.loads(resources.files("marsterrain").joinpath("data/globe.json").read_text())


@lru_cache
def globe(name):
    """Global map with 8 values per degree, first row north, first column 180 W. NaN where nothing was measured."""
    about = catalogue()[name]
    if net.BROWSER:
        data = net.get(f"globe/{name}.z")
    else:
        data = resources.files("marsterrain").joinpath(f"web/globe/{name}.z").read_bytes()
    raw = np.cumsum(np.frombuffer(zlib.decompress(data), about["type"]).reshape(1440, 2880), axis=1, dtype=about["type"])
    return np.where(raw == about["empty"], np.nan, raw * about["factor"] + about["offset"])


def value(name, lon, lat):
    """Global map at one place, None if nothing was measured."""
    z = globe(name)[min(int((90 - lat) * 8), 1439), int((lon + 180) * 8) % 2880]
    return None if np.isnan(z) else float(z)


def far_heights(lon, lat):
    """Elevation from the coarse global map, for large distances."""
    z = globe("elevation")
    z = np.concatenate([z[:, -4:], z, z[:, :4]], 1)
    return sample(z, np.clip((90 - lat) * 8 - 0.5, 1, 1437), (lon + 180) * 8 + 3.5)


def place(lon, lat):
    """Elevation in m and the gradient towards east and north, averaged over 600 m."""
    check(lon, lat)
    row, col = int((90 - lat) / STEP), min(max(int((lon + 180) / STEP), 1), WIDTH - 2)
    z = _read(row - 1, row + 1, col - 1, col + 1, 1)
    if np.isnan(z).any():
        raise ValueError("no-data")
    east = (z[:, 2] - z[:, 0]).mean() / (2 * CELL * np.cos(np.radians(lat)))
    north = (z[0] - z[2]).mean() / (2 * CELL)
    return float(z[1, 1]), np.array([east, north])
