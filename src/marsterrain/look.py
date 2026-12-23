"""Surface colours. Only for the eye: the LiDAR does not see them."""
import numpy as np
from scipy.ndimage import gaussian_filter

from .hazards import BEDROCK, ROCK, SAND
from .relief import smooth_noise

DUST, SANDY, SLAB, STONE = (np.array(c) for c in ((0.67, 0.50, 0.35), (0.47, 0.36, 0.27), (0.72, 0.58, 0.43), (0.40, 0.32, 0.26)))
STONE_LINEAR = tuple(float(c)**2.2 for c in STONE)      # glTF colour factors are linear


def colours(t):
    """RGB image (0..1), same grid as the terrain."""
    n = t.z.shape[0]
    dx = t.res * t.settings.scale
    rng = np.random.default_rng([t.settings.seed, 77])
    m = t.material
    c = np.empty((n, n, 3))
    c[:] = DUST
    c[m == SAND], c[m == BEDROCK], c[m == ROCK] = SANDY, SLAB, STONE
    c = np.stack([gaussian_filter(c[..., i], 0.7) for i in range(3)], -1)
    dusty = 0.5 + 0.22 * smooth_noise(n, dx, 12, rng, 3) - 6 * (gaussian_filter(t.z, 2) - gaussian_filter(t.z, 12)) / max(t.res * 25, 1e-6) * 0.1
    dusty = np.clip(dusty, 0, 1)[..., None] * np.where(m == ROCK, 0.35, 0.55)[..., None]
    c = c * (1 - dusty) + DUST * dusty
    grain = rng.standard_normal((n, n))
    gravel = (grain > 2.2) & (m != SAND) & (m != ROCK)
    c *= (1 + 0.035 * grain + 0.05 * smooth_noise(n, dx, 3, rng, 2))[..., None]
    c[gravel] *= 0.82
    return np.clip(c, 0, 1)


def hillshade(z, res, azimuth=315, altitude=30):
    gy, gx = np.gradient(z, res)
    a, e = np.radians(azimuth), np.radians(altitude)
    sun = np.array([np.cos(e) * np.sin(a), np.cos(e) * np.cos(a), np.sin(e)])
    return np.clip((-gx * sun[0] - gy * sun[1] + sun[2]) / np.sqrt(1 + gx**2 + gy**2), 0, 1)
