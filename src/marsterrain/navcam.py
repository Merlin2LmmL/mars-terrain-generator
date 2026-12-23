"""Reads the terrain meshes that NASA computed from Perseverance's navigation cameras (PDS, mars2020_navcam_ops_mesh)."""
import csv
import json
import re
import time
import urllib.error
import urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from .hirise import CACHE

MESHES = "https://planetarydata.jpl.nasa.gov/img/data/mars2020/mars2020_navcam_ops_mesh/data/sol/"
PLACES = "https://pds-geosciences.wustl.edu/m2020/urn-nasa-pds-mars2020_rover_places/data_localizations/best_interp.csv"
NAME = re.compile(r"(N[LR][A-Z_]{2}\d{4}_(\d{10}M\d{3})\w{3}_N(\d{3})(\d{4})\w+)\.obj\b")


def fetch(url, tries=6):
    for i in range(tries):
        try:
            request = urllib.request.Request(url, headers={"Accept-Encoding": "gzip"})
            with urllib.request.urlopen(request, timeout=90) as r:
                data = r.read()
                if r.headers.get("Content-Encoding") == "gzip":
                    import gzip
                    data = gzip.decompress(data)
                return data
        except urllib.error.HTTPError as e:
            if e.code == 404 or i == tries - 1:
                raise
        except OSError:
            if i == tries - 1:
                raise
        time.sleep(2 * (i + 1))


def stops():
    """All places with meshes: {"site_drive": {sol, lon, lat, elevation, northing, easting, files}}, cached on disk."""
    path = CACHE / "navcam_stops.json"
    if path.exists():
        return json.loads(path.read_text())
    sols = sorted(set(re.findall(r'href="(\d{5})/"', fetch(MESHES).decode())))
    with ThreadPoolExecutor(6) as pool:
        pages = list(pool.map(lambda sol: fetch(f"{MESHES}{sol}/ids/rdr/mesh/").decode(), sols))
    found = defaultdict(dict)
    for sol, page in zip(sols, pages):
        for name, clock, site, drive in NAME.findall(page):
            found[int(site), int(drive)].setdefault(clock, f"{sol}/ids/rdr/mesh/{name}.obj")      # left eye and one version are enough
    where = {(int(r["site"]), int(r["drive"])): r for r in csv.DictReader(fetch(PLACES).decode().splitlines()) if r["frame"] == "ROVER"}
    out = {}
    for (site, drive), files in sorted(found.items()):
        r = where.get((site, drive))
        if r:
            out[f"{site}_{drive}"] = dict(sol=int(r["sol"]), lon=float(r["longitude"]), lat=float(r["planetocentric_latitude"]), elevation=float(r["elevation"]),
                                          northing=float(r["northing"]), easting=float(r["easting"]), landing=[float(r[k]) for k in ("landing_x", "landing_y", "landing_z")],
                                          files=sorted(files.values()))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out))
    return out


def read_points(path, tries=6):
    """Vertices of one mesh in the site frame (north, east, down; metres). They come first in the file, the rest is not loaded."""
    for i in range(tries):
        try:
            with urllib.request.urlopen(MESHES + path, timeout=60) as r:
                data = bytearray()
                while b"\nvt " not in data[-70000:] and (piece := r.read(65536)):
                    data += piece
            text = bytes(data[data.index(b"\nv ") + 1:data.find(b"\nvt ")]).replace(b"v ", b" ")
            return np.array(text.split(), dtype=np.float32).reshape(-1, 3)
        except OSError:
            if i == tries - 1:
                raise
            time.sleep(3 * (i + 1))


def read_stop(key, radius=10.0, cell=0.05, gap=0.3):
    """Height around the rover, merged from all images of one stop.

    Returns height (m, up, relative to the rover; NaN where nothing was seen) and a mask of interpolated cells.
    Rows run north, columns east. Beyond 10 m the points are more than 5 cm apart.
    """
    from scipy.interpolate import LinearNDInterpolator
    from scipy.ndimage import distance_transform_edt
    path = CACHE / "stops" / f"{key}_{radius:g}_{cell:g}.npz"
    if path.exists():
        a = np.load(path)
        return a["z"].astype(float), a["filled"]
    stop, site = stops()[key], site_origins()[int(key.split("_")[0])]
    x0, y0, z0 = np.array(stop["landing"]) - site
    n = int(round(2 * radius / cell))
    with ThreadPoolExecutor(4) as pool:
        p = np.concatenate(list(pool.map(read_points, stop["files"])))
    i, j = np.floor((p[:, 0] - x0 + radius) / cell).astype(int), np.floor((p[:, 1] - y0 + radius) / cell).astype(int)
    ok = (i >= 0) & (i < n) & (j >= 0) & (j < n)
    where, h = i[ok] * n + j[ok], z0 - p[ok, 2]
    order = np.lexsort((h, where))
    cells, first, count = np.unique(where[order], return_index=True, return_counts=True)
    z = np.full(n * n, np.nan)
    z[cells] = h[order][first + count // 2]         # median per cell
    z = z.reshape(n, n)
    seen = np.isfinite(z)
    near = distance_transform_edt(~seen) * cell <= gap / 2
    # only gaps between seen cells are closed, not the outer edge
    near &= distance_transform_edt(near) * cell > gap / 2
    fill = near & ~seen
    if fill.any():
        z[fill] = LinearNDInterpolator(np.argwhere(seen), z[seen])(np.argwhere(fill))
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(path, z=z.astype("float32"), filled=fill)
    return z, fill


def site_origins():
    path = CACHE / "places_sites.json"
    if not path.exists():
        rows = csv.DictReader(fetch(PLACES).decode().splitlines())
        path.write_text(json.dumps({r["site"]: [float(r[k]) for k in ("landing_x", "landing_y", "landing_z")] for r in rows if r["frame"] == "SITE"}))
    return {int(k): np.array(v) for k, v in json.loads(path.read_text()).items()}
