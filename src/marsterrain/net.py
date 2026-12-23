"""Downloads that work with normal Python and inside the browser."""
import sys
import time
import urllib.error
import urllib.request


def get(url, start=None, end=None, tries=5):
    """Content of a file, or its bytes from start up to end. Raises FileNotFoundError if it does not exist."""
    headers = {} if start is None else {"Range": f"bytes={start}-{end - 1}"}
    if sys.platform == "emscripten":
        return _browser_get(url, headers)
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (403, 404):
                raise FileNotFoundError(url) from e
            if i == tries - 1:
                raise
        except OSError:
            if i == tries - 1:
                raise
        time.sleep(1.5 * (i + 1))


def _browser_get(url, headers):
    from js import XMLHttpRequest
    r = XMLHttpRequest.new()
    r.open("GET", url, False)
    r.responseType = "arraybuffer"
    for name, value in headers.items():
        r.setRequestHeader(name, value)
    r.send(None)
    if r.status in (403, 404):
        raise FileNotFoundError(url)
    if r.status not in (200, 206):
        raise OSError(f"{url}: status {r.status}")
    return r.response.to_py().tobytes()
