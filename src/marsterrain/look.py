"""Surface colours. Only for the eye: the LiDAR does not see them."""
import numpy as np
from scipy.ndimage import gaussian_filter

from .hazards import ROCK, SAND
from .noise import lattice, smooth

DUST, SANDY, SLAB, STONE = (np.array(c) for c in ((0.67, 0.50, 0.35), (0.47, 0.36, 0.27), (0.72, 0.58, 0.43), (0.40, 0.32, 0.26)))
STONE_LINEAR = tuple(float(c)**2.2 for c in STONE)      # glTF colour factors are linear
COVERED = 0.55                                           # largest share of dust


def average(shares):
    """Mean colour for the given shares of regolith, sand and bedrock, for the view from afar."""
    c = sum(share * colour for share, colour in zip(shares, (DUST, SANDY, SLAB)))
    return c * (1 - 0.5 * COVERED) + DUST * 0.5 * COVERED


def colours(key, x, y, dx, z, material, mean=None):
    """RGB image (0..1) on the grid x, y. mean: one colour for grids that are too wide for sand and rocks."""
    noise = lambda name, wavelength, octaves: smooth(key, name, x, y, wavelength, octaves)
    if mean is not None:
        return np.clip(mean * (1 + 0.04 * noise("tone", max(60.0, 6 * dx), 3))[..., None], 0, 1)
    c = np.array([DUST, SANDY, SLAB, STONE])[material]      # same order as in hazards
    c = np.stack([gaussian_filter(c[..., i], 0.7, truncate=3) for i in range(3)], -1)
    rough = gaussian_filter(z, 2, truncate=3) - gaussian_filter(z, 6, truncate=3)
    dusty = np.clip(0.5 + 0.22 * noise("dust", 12.0, 3) - 0.05 * rough / dx, 0, 1)[..., None]
    dusty = dusty * np.where(material == ROCK, 0.35, COVERED)[..., None]
    c = c * (1 - dusty) + DUST * dusty
    grain = lattice(key, "grain", round(y[0] / dx), round(x[0] / dx), len(y), len(x))
    c = c * (1 + 0.035 * grain + 0.03 * noise("tone", 3.0, 3))[..., None]
    c[(grain > 2.2) & (material != SAND) & (material != ROCK)] *= 0.82
    return np.clip(c, 0, 1)


def hillshade(z, res, azimuth=315, altitude=30):
    gy, gx = np.gradient(z, res)
    a, e = np.radians(azimuth), np.radians(altitude)
    sun = np.array([np.cos(e) * np.sin(a), np.cos(e) * np.cos(a), np.sin(e)])
    return np.clip((-gx * sun[0] - gy * sun[1] + sun[2]) / np.sqrt(1 + gx**2 + gy**2), 0, 1)
