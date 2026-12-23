"""Downloads that work with normal Python and inside the browser."""
import hashlib
import http.client
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlsplit

CACHE = Path(os.environ.get("MARS_TERRAIN_CACHE", Path.home() / ".cache" / "mars-terrain"))
BROWSER = sys.platform == "emscripten"
store = {}              # in the browser: what the page has fetched so far
_local = threading.local()


class Wanted(Exception):
    """Raised in the browser: the page fetches these parts at the same time and calls again."""

    def __init__(self, parts):
        super().__init__("download needed")
        self.parts = parts


def _once(url, start, end):
    u = urlsplit(url)
    if getattr(_local, "host", None) != u.netloc:
        _local.host, _local.line = u.netloc, http.client.HTTPSConnection(u.netloc, timeout=60)
    headers = {} if start is None else {"Range": f"bytes={start}-{end - 1}"}
    _local.line.request("GET", u.path, headers=headers)
    r = _local.line.getresponse()
    data = r.read()
    if r.status in (403, 404):
        raise FileNotFoundError(url)
    if r.status not in (200, 206):
        raise OSError(f"{url}: status {r.status}")
    return data


def get(url, start=None, end=None, tries=5):
    """Content of a file, or its bytes from start up to end. Raises FileNotFoundError if it does not exist."""
    if BROWSER:
        return get_many([(url, start, end)])[0]
    for i in range(tries):
        try:
            return _once(url, start, end)
        except FileNotFoundError:
            raise
        except (OSError, http.client.HTTPException):
            _local.host = None
            if i == tries - 1:
                raise
        time.sleep(1.5 * i)


def _kept(part):
    path = CACHE / "parts" / hashlib.sha1(repr(part).encode()).hexdigest()
    if path.exists():
        return path.read_bytes()
    data = get(*part)
    path.parent.mkdir(parents=True, exist_ok=True)
    fresh = path.with_suffix(f".{threading.get_ident()}")
    fresh.write_bytes(data)
    fresh.replace(path)
    return data


def get_many(parts):
    """Several (url, start, end) at the same time, kept on disk."""
    if BROWSER:
        missing = [p for p in parts if p not in store]
        if missing:
            raise Wanted(missing)
        for p in parts:
            if store[p] is None:
                raise FileNotFoundError(p[0])
        return [store[p] for p in parts]
    if len(parts) < 2:
        return [_kept(p) for p in parts]
    with ThreadPoolExecutor(16) as pool:
        return list(pool.map(_kept, parts))
