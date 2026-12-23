"""Downloads that work with normal Python and inside the browser."""
import hashlib
import http.client
import json
import os
import pickle
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit

CACHE = Path(os.environ.get("MARS_TERRAIN_CACHE", Path.home() / ".cache" / "mars-terrain"))
BROWSER = sys.platform == "emscripten"
store = {}              # in the browser: what the page has fetched so far
helpers = 0             # in the browser: how many more workers there are
_guard = threading.Lock()
_idle = {}              # open connections that nobody uses at the moment, by host
_parts = {}


@lru_cache
def _trust():
    import ssl              # missing in the browser
    return ssl.create_default_context()


class Wanted(Exception):
    """Raised in the browser: the page fetches these parts at the same time and calls again."""

    def __init__(self, parts):
        super().__init__("download needed")
        self.parts = parts


def _once(url, start, end):
    u = urlsplit(url)
    with _guard:
        waiting = _idle.setdefault(u.netloc, [])
        line = waiting.pop() if waiting else http.client.HTTPSConnection(u.netloc, timeout=60, context=_trust())
    headers = {} if start is None else {"Range": f"bytes={start}-{end - 1}"}
    try:
        line.request("GET", u.path, headers=headers)
        r = line.getresponse()
        data = r.read()
    except (OSError, http.client.HTTPException):
        with _guard:
            waiting.clear()         # servers close idle connections, the others are just as old
        raise
    with _guard:
        waiting.append(line)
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
            if i == tries - 1:
                raise
        time.sleep(1.5 * i)


def computed(name, jobs):
    """In the browser: results of App.name(*job) from the helpers. They arrive like downloads."""
    parts = [(f"compute:{name}", json.dumps(job), None) for job in jobs]
    get_many(parts)
    return [pickle.loads(store.pop(p)) for p in parts]


def _kept(part):
    path = CACHE / "parts" / hashlib.sha1(repr(part).encode()).hexdigest()
    with _guard:
        under_way = _parts.setdefault(part, threading.Lock())
    with under_way:                 # several threads may want the same part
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
