"""Global maps for the choice of a place: python scripts/build_globe.py <folder for the downloads>

Reads the numeric maps of the Mars Space Flight Facility, Arizona State University (https://www.mars.asu.edu/data/) and writes
them with 8 values per degree to src/marsterrain/web/globe. Differences along each row, 8 or 16 bit, deflate.
"""
import json
import re
import sys
import time
import urllib.request
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

SERVER = "http://ms-mars.mars.asu.edu/{0}?SERVICE=WMS&REQUEST=GetMap&FORMAT=image/vicar&WIDTH=2880&HEIGHT=1440&SRS=JMARS:4&BBOX={1}&STYLES=&VERSION=1.1.1&LAYERS={0}"
KINDS = {"BYTE": "u1", "HALF": "<i2", "FULL": "<i4", "REAL": "<f4"}

root = Path(__file__).parents[1] / "src/marsterrain"
folder = Path(sys.argv[1])
folder.mkdir(parents=True, exist_ok=True)


def fetch(layer, west=0.0, south=-90.0, wide=360.0):
    """2880 x 1440 values of a window that is twice as wide as high."""
    path = folder / f"{layer}_{west:g}_{south:g}_{wide:g}.vic"
    for tries in range(8):
        if path.exists():
            raw = path.read_bytes()
            head = raw[:int(re.search(rb"LBLSIZE=(\d+)", raw)[1])].decode("latin1") if raw[:8] == b"LBLSIZE=" else ""
            kind = KINDS.get((re.search(r"FORMAT='([A-Z]+)", head) or [0, 0])[1])
            if kind and len(raw) == len(head) + 1440 * 2880 * np.dtype(kind).itemsize:
                z = np.frombuffer(raw[len(head):], kind).reshape(1440, 2880).astype(float)
                if z.any():
                    return z
        time.sleep(15 * (tries > 0))       # the server sometimes answers with half a map or an error
        box = f"{west},{south},{west + wide},{south + wide / 2}"
        with urllib.request.urlopen(SERVER.format(layer, box), timeout=300) as r:
            path.write_bytes(r.read())
    raise OSError(f"{layer}: incomplete download")


def whole(layer):
    return np.roll(fetch(layer), 1440, axis=1)      # starts at 180 W


def slope(z):
    """Slope in degrees between points 3.7 km apart. Near the poles the columns are closer together, so more of them are skipped."""
    rows, columns = z.shape
    cos = np.cos(np.radians(90 - (np.arange(rows) + 0.5) * 180 / rows))
    cell, skip, j = np.radians(180 / rows) * 3396190, np.maximum(1, np.round(1 / cos)).astype(int), np.arange(columns)
    east = np.stack([(z[i, (j + k) % columns] - z[i, j - k]) / (2 * k * cell * c) for i, (k, c) in enumerate(zip(skip, cos))])
    return np.degrees(np.arctan(np.hypot(east, np.gradient(z, cell, axis=0))))


def shrink(z):
    return z.reshape(1440, 4, 2880, 4).mean((1, 3))


with ThreadPoolExecutor(4) as pool:
    parts = [list(pool.map(lambda west: fetch("MOLA_128ppd_topo", west, south, 90), (180, 270, 0, 90))) for south in (45, 0, -45, -90)]
fine = np.block(parts)          # 32 per degree
rocks, inertia = whole("tes_rock_abundance_numeric"), whole("TES_Thermal_Inertia_numeric")
dust, albedo = whole("TES_dust_index_16ppd_numeric"), whole("TES_Lambert_Albedo_numeric")
maps = {
    "elevation": (shrink(fine), "<i2", 1, 0, -32768, dict(unit="m", low=-8000, high=12000, source="mola", de="Höhe", en="Elevation")),
    "slope": (shrink(slope(fine)), "u1", 0.2, 0, 255, dict(unit="°", low=0, high=15, source="mola", de="Neigung über 3,7 km", en="Slope over 3.7 km")),
    "rocks": (np.where(rocks > 0, rocks, np.nan), "u1", 1, 0, 0, dict(unit="%", low=0, high=30, source="nowicki2007", de="Steinhäufigkeit", en="Rock abundance")),
    "inertia": (np.where(inertia > 25, inertia, np.nan), "u1", 3, 0, 0, dict(unit="J m⁻² K⁻¹ s⁻½", low=30, high=450, source="christensen2001", de="Thermische Trägheit", en="Thermal inertia")),
    "dust": (np.where(dust > 0.8501, dust, np.nan), "u1", 0.001, 0.8, 0, dict(unit="", low=0.92, high=0.98, source="ruff2002", de="Staubindex", en="Dust cover index")),
    "albedo": (np.where(albedo > 0.0801, albedo, np.nan), "u1", 0.002, 0, 0, dict(unit="", low=0.1, high=0.3, source="christensen2001", de="Albedo", en="Albedo")),
}
about = {}
(root / "web/globe").mkdir(exist_ok=True)
for name, (z, kind, factor, offset, empty, extra) in maps.items():
    raw = np.where(np.isnan(z), empty, np.clip(np.round((np.nan_to_num(z) - offset) / factor), *((-32767, 32767) if kind == "<i2" else (1 if empty == 0 else 0, 254))))
    raw = raw.astype(np.int64).astype(kind)
    steps = np.diff(raw, axis=1, prepend=np.zeros((1440, 1), raw.dtype)).astype(kind)
    data = zlib.compress(steps.tobytes(), 9)
    (root / f"web/globe/{name}.z").write_bytes(data)
    about[name] = dict(type=kind, factor=factor, offset=offset, empty=empty) | extra
    print(f"{name:10} {len(data) / 1e6:5.2f} MB  {np.nanmin(z):8.2f} to {np.nanmax(z):8.2f}, median {np.nanmedian(z):.2f}, empty {np.isnan(z).mean():.0%}")
(root / "data/globe.json").write_text(json.dumps(about, ensure_ascii=False, indent=1) + "\n")