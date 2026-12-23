"""Reads the HiRISE terrain models published by USGS Astrogeology (CC0, doi:10.5066/P9VQTS7V)."""
import json
from functools import lru_cache
from importlib import resources

import numpy as np
from scipy.ndimage import distance_transform_edt, map_coordinates

from .cog import Cog
from .net import CACHE
from .noise import sample

BASE = "https://astrogeo-ard.s3-us-west-2.amazonaws.com/mars/mro/hirise/controlled/dtm/"
GRID = {"A": 0.25, "B": 0.5, "C": 1.0, "D": 2.0}   # fifth letter of the product name
RADIUS = 3396190.0                                  # m, sphere used by the map projection


@lru_cache
def catalog():
    """All models as [id, lon_min, lat_min, lon_max, lat_max] (USGS catalogue, December 2026)."""
    return json.loads(resources.files("marsterrain").joinpath("data/hirise_models.json").read_text())


def grid_spacing(product):
    return GRID.get(product[4])


@lru_cache
def open_model(product):
    """The catalogue path lacks the subfolder for some models, so the known variants are tried."""
    if product not in {f[0] for f in catalog()}:
        raise ValueError(f"unknown HiRISE model: {product}")
    p = product.split("_")
    names = [f"{BASE}{a}_{p[1]}_{p[2]}_{b}_{p[3]}_{p[4]}/{product}.tif" for a in ("ESP", "PSP") for b in ("ESP", "PSP")]
    for name in (*names, f"{BASE}{product}.tif"):
        try:
            return Cog(name)
        except FileNotFoundError:
            continue
    raise FileNotFoundError(f"no file found for {product}")


def read_window(product, col, row, width, height):
    """Heights in m, kept on disk so that nothing is downloaded twice."""
    size = width if width == height else f"{width}x{height}"
    path = CACHE / "windows" / f"{product}_{col}_{row}_{size}.npy"
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        np.save(path, open_model(product).read(col, row, width, height))
    return np.load(path).astype(float)


def random_windows(product, size_m, count, rng, tries=8):
    """Yields up to count gap-free square windows (heights in m, grid spacing in m, column, row)."""
    ds = open_model(product)
    n = int(round(size_m / ds.res))
    found = 0
    for _ in range(count * tries):
        if found == count:
            return
        col, row = int(rng.integers(0, ds.width - n)), int(rng.integers(0, ds.height - n))
        z = read_window(product, col, row, n, n)
        if np.isnan(z).any():
            continue
        found += 1
        yield z, ds.res, col, row


def centre(product):
    _, west, south, east, north = next(f for f in catalog() if f[0] == product)
    return (west + east) / 2, (south + north) / 2


def place(product, lon, lat, size_m, cell=1.0):
    """Square window around a point: heights in m (row 0 south, column 0 west) and a mask of closed gaps.

    The map projection stretches east-west by 1/cos(latitude). This is undone here, so one cell is cell x cell metres on the ground.
    """
    ds = open_model(product)
    n = int(np.ceil(size_m / cell)) + 1
    along = (np.arange(n) - (n - 1) / 2) * cell
    x = np.radians(lon) * RADIUS + along / np.cos(np.radians(lat))
    y = np.radians(lat) * RADIUS + along
    col, row = (x - ds.left) / ds.res - 0.5, (ds.top - y) / ds.res - 0.5
    c0, r0 = int(np.floor(col[0])) - 3, int(np.floor(row[-1])) - 3
    z = read_window(product, c0, r0, int(np.ceil(col[-1])) + 4 - c0, int(np.ceil(row[0])) + 4 - r0)
    gaps = np.isnan(z)
    if gaps.mean() > 0.02:
        raise ValueError("no-data")
    if gaps.any():
        z = z[tuple(distance_transform_edt(gaps, return_distances=False, return_indices=True))]
    at = np.meshgrid(row - r0, col - c0, indexing="ij")
    return map_coordinates(z, at, order=3, mode="nearest"), map_coordinates(gaps.astype(float), at, order=1, mode="nearest") > 0.01


def heights(product, lon, lat, cell=1.0):
    """Heights in m at points given in degrees, from the level of the file that suits the grid spacing. NaN in gaps and outside."""
    ds = open_model(product)
    across = [ds.res * ds.width / t[256][0] for t in ds.levels]
    if cell > 4 * max(across):          # the whole model is only a few points wide
        return np.full(np.shape(lon), np.nan)
    level = max(i for i, c in enumerate(across) if i == 0 or c <= 1.05 * cell)
    u = (np.radians(lon) * RADIUS - ds.left) / across[level] - 0.5
    v = (ds.top - np.radians(lat) * RADIUS) / across[level] - 0.5
    c0, r0 = int(np.floor(u.min())) - 1, int(np.floor(v.min())) - 1
    return sample(ds.read(c0, r0, int(np.floor(u.max())) + 3 - c0, int(np.floor(v.max())) + 3 - r0, level).astype(float), v - r0, u - c0)


def random_place(size_m, rng, tries=40):
    """A random gap-free place in one of the models with a 1 m grid."""
    models = [f[0] for f in catalog() if grid_spacing(f[0]) == 1.0]
    for _ in range(tries):
        product = models[rng.integers(len(models))]
        _, west, south, east, north = next(f for f in catalog() if f[0] == product)
        lon, lat = rng.uniform(west, east), rng.uniform(south, north)
        try:
            place(product, lon, lat, size_m)
        except (ValueError, FileNotFoundError):
            continue
        return product, round(float(lon), 5), round(float(lat), 5)
    raise ValueError("no place found, please try again")


def shade(z, dx, dy):
    """Relief lit from the northwest as RGBA, first row north, gaps transparent."""
    gy, gx = np.gradient(z, dy, dx)
    light = (0.5 * -gx + 0.5 * gy + 0.71) / np.sqrt(1 + gx**2 + gy**2)
    seen = np.isfinite(light)
    lo, hi = np.percentile(light[seen], [1, 99]) if seen.any() else (0, 1)
    grey = np.clip((np.nan_to_num(light) - lo) / (hi - lo + 1e-9), 0, 1)
    out = np.empty((*z.shape, 4), np.uint8)
    out[..., :3] = grey[..., None] * [255, 226, 190]
    out[..., 3] = 255 * seen
    return out


def detail(product, west, south, east, north, side):
    """Shaded picture of a part of a model, about side pixels wide."""
    ds, m = open_model(product), np.radians(RADIUS)
    across = [ds.res * ds.width / t[256][0] for t in ds.levels]
    fine = [i for i, c in enumerate(across) if c <= 1.4 * (east - west) * m / side]
    level = fine[-1] if fine else 0
    cell = across[level]
    z = ds.read(round((west * m - ds.left) / cell), round((ds.top - north * m) / cell), max(2, round((east - west) * m / cell)), max(2, round((north - south) * m / cell)), level)
    return shade(z, cell * np.cos(np.radians((south + north) / 2)), cell)


def overview(product, side=600):
    """Shaded picture of a whole model (RGBA, first row north) and its bounds in degrees."""
    ds = open_model(product)
    level = next((i for i, t in enumerate(ds.levels) if max(t[256][0], t[257][0]) <= 2.2 * side), len(ds.levels) - 1)
    w, h = ds.levels[level][256][0], ds.levels[level][257][0]
    z = ds.read(0, 0, w, h, level)
    cell = ds.res * ds.width / w
    out = shade(z, cell, cell)
    deg = np.degrees(1 / RADIUS)
    return out, [ds.left * deg, (ds.top - ds.height * ds.res) * deg, (ds.left + ds.width * ds.res) * deg, ds.top * deg]