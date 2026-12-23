"""A made-up planet, so that the tests need no internet."""
import numpy as np

from marsterrain import mola


def elevation(url, start, end):
    """Rises 10 m per cell towards the east and falls 20 m per cell towards the north."""
    i = (start - mola.FIRST) // 2 + np.arange((end - start) // 2)
    return (10 * (i % mola.WIDTH - 53347) + 20 * (i // mola.WIDTH - 26673)).astype("<i2").tobytes()


def use(monkeypatch):
    monkeypatch.setattr(mola.net, "get_many", lambda parts: [elevation(*p) for p in parts])
    monkeypatch.setattr(mola, "rows", {})
