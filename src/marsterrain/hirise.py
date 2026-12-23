"""Reads windows from the HiRISE terrain models published by USGS Astrogeology (CC0, doi:10.5066/P9VQTS7V)."""
import json
import os
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np

STAC = "https://stac.astrogeology.usgs.gov/api/collections/mro_hirise_socet_dtms/items?limit=200"
BASE = "https://astrogeo-ard.s3-us-west-2.amazonaws.com/mars/mro/hirise/controlled/dtm/"
CACHE = Path(os.environ.get("MARS_TERRAIN_CACHE", Path.home() / ".cache" / "mars-terrain"))
GRID = {"A": 0.25, "B": 0.5, "C": 1.0, "D": 2.0}   # fifth letter of the product name

for key, value in dict(GDAL_HTTP_TIMEOUT="300", GDAL_HTTP_CONNECTTIMEOUT="10", GDAL_HTTP_LOW_SPEED_TIME="30", GDAL_HTTP_LOW_SPEED_LIMIT="1000",
                       GDAL_HTTP_MAX_RETRY="6", GDAL_HTTP_RETRY_DELAY="1", GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR").items():
    os.environ.setdefault(key, value)

_urls = {}


def catalog():
    """All models as [id, lon_min, lat_min, lon_max, lat_max], cached on disk."""
    path = CACHE / "footprints.json"
    if path.exists():
        return json.loads(path.read_text())
    out, url = [], STAC
    while url:
        with urllib.request.urlopen(url, timeout=60) as r:
            page = json.load(r)
        out += [[f["id"], *(round(v, 4) for v in f["bbox"])] for f in page["features"]]
        url = next((link["href"] for link in page["links"] if link["rel"] == "next"), None)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out))
    return out


def grid_spacing(product):
    return GRID.get(product[4])


def url(product):
    """The catalog path lacks the subfolder for some models, so the known variants are tried."""
    if product not in _urls:
        p = product.split("_")
        names = [f"{BASE}{pre}_{p[1]}_{p[2]}_{pre2}_{p[3]}_{p[4]}/{product}.tif"
                 for pre in ("ESP", "PSP") for pre2 in ("ESP", "PSP")] + [f"{BASE}{product}.tif"]
        for name in names:
            try:
                urllib.request.urlopen(urllib.request.Request(name, method="HEAD"), timeout=20)
            except urllib.error.HTTPError:
                continue
            _urls[product] = name
            break
        else:
            raise FileNotFoundError(f"no file found for {product}")
    return _urls[product]


def open_model(product):
    import rasterio
    return rasterio.open("/vsicurl/" + url(product))


def clean(a):
    z = np.ma.filled(a.astype("float64"), np.nan)
    z[np.abs(z) > 1e6] = np.nan
    return z


def read_window(ds, col, row, size):
    """Square window in metres, kept on disk so that nothing is downloaded twice."""
    from rasterio.windows import Window
    path = CACHE / "windows" / f"{Path(ds.name).stem}_{col}_{row}_{size}.npy"
    if not path.exists():
        z = clean(ds.read(1, window=Window(col, row, size, size), masked=True))
        path.parent.mkdir(parents=True, exist_ok=True)
        np.save(path, z.astype("float32"))
    return np.load(path).astype(float)


def random_windows(product, size_m, count, rng, tries=8):
    """Yields up to count gap-free square windows (heights in m, grid spacing in m, column, row)."""
    with open_model(product) as ds:
        res = ds.res[0]
        n = int(round(size_m / res))
        found = 0
        for _ in range(count * tries):
            if found == count:
                return
            col, row = int(rng.integers(0, ds.width - n)), int(rng.integers(0, ds.height - n))
            z = read_window(ds, col, row, n)
            if np.isnan(z).any():
                continue
            found += 1
            yield z, res, col, row
