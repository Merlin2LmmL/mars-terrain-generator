import numpy as np

from marsterrain import stats


def fractal(n, hurst, seed=1):
    rng = np.random.default_rng(seed)
    k = np.fft.fftfreq(n)
    f = np.hypot(*np.meshgrid(k, k))
    f[0, 0] = 1
    amp = f**(-(hurst + 1))
    amp[0, 0] = 0
    return np.fft.ifft2(np.fft.fft2(rng.standard_normal((n, n))) * amp).real


def test_structure_function_recovers_hurst():
    s = stats.structure_function(fractal(1024, 0.6), 1.0, [4, 32])
    assert abs(np.log(s[1] / s[0]) / np.log(8) - 0.6) < 0.08


def test_structure_function_skips_gaps():
    z = np.tile(np.arange(50.0), (50, 1))
    z[10:20, 10:20] = np.nan
    assert np.isclose(stats.structure_function(z, 1.0, [1])[0], np.sqrt(0.5), atol=0.02)


def test_psd_level_of_white_noise():
    z = np.random.default_rng(0).standard_normal((256, 256))
    p = stats.radial_psd(z, 0.5, stats.psd_bins(128, 1.0))
    assert np.allclose(p[7:], 0.25, rtol=0.15)       # variance * cell area; lower bins hold too few waves


def test_slope_of_plane():
    x = np.arange(20) * 0.5
    assert np.allclose(stats.slopes_deg(np.tile(x * np.tan(np.radians(12)), (20, 1)), 0.5), 12)
