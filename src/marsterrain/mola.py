"""Elevation and slope of any place on Mars from the blended MOLA and HRSC model of USGS (200 m grid, 16 bit, one strip per row)."""
import numpy as np

from .hirise import CACHE, RADIUS
from .net import get

URL = "https://asc-pds-services.s3.us-west-2.amazonaws.com/mosaic/Mars/HRSC_MOLA_Blend/Mars_HRSC_MOLA_BlendDEM_Global_200mp_v2.tif"
FIRST, WIDTH, HEIGHT = 854272, 106694, 53347       # byte of the first height, columns, rows
STEP = 0.003374120830641                            # degrees


def cells(lon, lat):
    """3 x 3 heights in m around a place, row 0 north."""
    if not -180 <= lon <= 180 or not -88 <= lat <= 88:
        raise ValueError("place must lie between 180 W and 180 E, 88 S and 88 N")
    row, col = int((90 - lat) / STEP), min(max(int((lon + 180) / STEP), 1), WIDTH - 2)
    path = CACHE / "global" / f"{row}_{col}.npy"
    if not path.exists():
        starts = [FIRST + 2 * (r * WIDTH + col - 1) for r in (row - 1, row, row + 1)]
        z = np.array([np.frombuffer(get(URL, a, a + 6), "<i2") for a in starts])
        path.parent.mkdir(parents=True, exist_ok=True)
        np.save(path, z)
    z = np.load(path).astype(float)
    if (z == -32768).any():
        raise ValueError("no-data")
    return z


def place(lon, lat):
    """Elevation in m and the gradient towards east and north, averaged over 600 m."""
    z, cell = cells(lon, lat), np.radians(STEP) * RADIUS
    east = (z[:, 2] - z[:, 0]).mean() / (2 * cell * np.cos(np.radians(lat)))
    north = (z[0] - z[2]).mean() / (2 * cell)
    return float(z[1, 1]), np.array([east, north])
