"""The surface as a function of position.

World(settings) gives the same ground for every window that is cut from it, so a terrain can be continued without end,
built in pieces and drawn coarser in the distance. Metres on Mars, x east, y north, origin at the centre of the terrain.
"""
from dataclasses import dataclass, replace
from functools import cached_property, lru_cache

import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter, label, maximum_filter

from . import hirise, landforms, look, mola, relief, rocks
from .hazards import BEDROCK, REGOLITH, ROCK, SAND
from .landforms import smoothstep
from .noise import layers, resample, rng, sample, smooth

MEASURED, INTERPOLATED, MODELLED = 0, 1, 2
SEPARATE = 0.08         # rocks from this model diameter (m) are exported as their own bodies
COARSE = 0.8            # m; grid for everything that is smoothed over metres
REACH = 36.0            # m; how far the smoothing looks beyond a window
NODE = 12.8             # m; grid on which the 200 m elevation model is evaluated
EDGE = 16.0             # m; transition around gaps of a HiRISE model
BORDER = 250.0          # m; ragged transition along its outer edge
JOIN, FADE = 40.0, 3000.0       # m; grid of the offset between both models, and how far it reaches beyond the HiRISE model
SMALLEST = 3.3          # m; wider grids do not show ledges, slabs, sand and rocks
CRATER_CELL, ROCK_CELL = 64.0, 12.8
CRATERS = 3.0, 45.0, 90.0, 180.0, 360.0, 720.0         # m; classes of diameters that are scattered, the largest suits the 200 m elevation model
SWELL = 400.0           # m; a generated slope turns into hills of this size
STEEPEST = 35.0         # degrees; angle of repose of loose material, steeper ground is rock
CROWDED = 8             # rocks are at most this many times denser than on average


@dataclass
class Window:
    x: np.ndarray
    y: np.ndarray
    z: np.ndarray           # height above the origin, with rocks
    ground: np.ndarray      # without the separate rocks
    material: np.ndarray
    soft: np.ndarray
    origin: np.ndarray      # measured, interpolated or modelled
    groups: list            # separate rocks whose centre lies in the window
    count: int = 0          # all rocks whose centre lies in the window
    colours: np.ndarray = None


class Smoothed:
    """Smoothed layers on the coarse grid, read at any point."""

    def __init__(self, x, y, step, layers):
        self.x0, self.y0, self.step, self.layers = x[0], y[0], step, layers

    def grid(self, name, x, y):
        return resample(self.layers[name], (y - self.y0) / self.step, (x - self.x0) / self.step)

    def at(self, name, x, y):
        return sample(self.layers[name], (y - self.y0) / self.step, (x - self.x0) / self.step)


def _around(x, step, pad):
    """Multiples of step that cover x and pad more on each side."""
    return step * np.arange(int(np.floor(x[0] / step)) - pad, int(np.ceil(x[-1] / step)) + pad + 1)


@lru_cache(4)
def open_world(settings, attempt=0):
    return World(settings, attempt)


class World:
    def __init__(self, s, attempt=0):
        self.asked, self.attempt, self.key = s, attempt, (s.seed, attempt)
        self.product = None
        if s.place:
            self.product, self.lon, self.lat = s.location()
            mola.check(self.lon, self.lat)
            if not s.estimated:
                s = replace(s, relief=1, craters=0, big_crater=0, ledge=0)
        self.crater_rate = self.asked.craters
        self.s, self.dx, self.half = s, s.res * s.scale, s.size * s.scale / 2
        self.levels = {}
        self._rock_cell, self._crater_cell = lru_cache(4096)(self._rock_cell), lru_cache(4096)(self._crater_cell)
        freq, psd = relief.draw_spectrum(s.region, rng(self.key, "spectrum"))
        self.waves = relief.octaves(relief.power_law(freq, psd * max(s.relief, 1e-6)**2))
        self.tilt = np.zeros(2)
        self.start, self.shift, self.fine = 0.0, 0.0, None
        if not s.place:
            self.tilt = s.relief * relief.draw_tilt(s.region, psd, rng(self.key, "tilt"))
        else:
            a, b, scatter, self.slopes = relief.slope_law(s.region)
            a += scatter * np.clip(rng(self.key, "level").standard_normal(), -2, 2) - np.mean(np.log(psd))
            self.law = lambda slope: np.exp((a + b * np.log(np.clip(slope, *self.slopes))) / 2)
            self._anchor()
        self.big = []
        if s.big_crater:
            r = rng(self.key, "big crater")
            self.big = [[*r.uniform(-0.4 * self.half, 0.4 * self.half, 2), s.big_crater, s.crater_wear, *r.uniform(size=11)]]
        self.phase = rng(self.key, "layers").uniform()
        self._survey()

    # large shape

    def _anchor(self):
        """Height, slope and roughness at the origin; for HiRISE models also their offset to the global model."""
        self.typical = self.law(np.hypot(*mola.place(self.lon, self.lat)[1]))
        self.start = float(self._elevation(np.zeros(1), np.zeros(1), self.dx)[0])
        if self.s.estimated:
            return
        side = np.arange(-max(self.half, 75.0) - 10, max(self.half, 75.0) + 11)
        z = self._model(side, side, 1.0)
        middle = np.abs(side) <= self.half
        if np.isnan(z[np.ix_(middle, middle)]).mean() > 0.02:
            raise ValueError("no-data")
        whole = np.where(np.isnan(z), np.nanmean(z), z)
        self.fine = relief.octaves(relief.missing_detail(whole), 4.0)
        u, v = np.meshgrid(side, side)
        self.shift = float(np.nanmedian(z - self._elevation(u, v, self.dx)))
        self.start = float(whole[len(side) // 2, len(side) // 2])

    def _elevation(self, x, y, dx):
        """Global elevation model in the resolution that suits the grid spacing."""
        at = mola.to_degrees(x, y, self.lon, self.lat)
        if dx > 1000:
            return mola.far_heights(*at)
        z = mola.heights(*at, 1 if dx < 60 else 4 if dx < 250 else 16)
        return np.where(np.isnan(z), mola.far_heights(*at), z) if np.isnan(z).any() else z

    def _model(self, x, y, dx):
        """HiRISE model on a grid, NaN outside."""
        u, v = np.meshgrid(x, y)
        return hirise.heights(self.product, *mola.to_degrees(u, v, self.lon, self.lat), dx)

    @cached_property
    def _measured(self):
        """The HiRISE model on a coarse grid that reaches beyond its edges, and how far inside them a point lies (m)."""
        _, west, south, east, north = next(f for f in hirise.catalog() if f[0] == self.product)
        degree, reach = np.radians(mola.RADIUS), 2.5 * FADE
        wide = degree * np.cos(np.radians(min(abs(south), abs(north))))
        x, y = (_around(np.array(ends), JOIN, int(reach / JOIN)) for ends in (((west - self.lon) * wide, (east - self.lon) * wide), ((south - self.lat) * degree, (north - self.lat) * degree)))
        z = self._model(x, y, JOIN)
        parts, _ = label(np.isnan(z))
        return x, y, z, Smoothed(x, y, JOIN, dict(depth=distance_transform_edt(parts != parts[0, 0]) * JOIN))

    @cached_property
    def _offset(self):
        """How much higher the HiRISE model lies than the global one and how much rougher it is than expected.

        Both are continued beyond its edges, so that the models meet without a step.
        """
        x, y, model, depth = self._measured
        known, ground = ~np.isnan(model), self._elevation(*np.meshgrid(x, y), NODE)
        inner = known & (depth.layers["depth"] > 2 * JOIN)          # the outermost points are often wrong
        known = inner if inner.any() else known
        away, near = distance_transform_edt(~known, return_indices=True)
        gap = (model - ground)[tuple(near)]
        far, fade = smoothstep(away * JOIN / 160), np.exp(-(away * JOIN / FADE)**2)
        gap = (1 - far) * gap + far * gaussian_filter(gap, 200 / JOIN)
        calm = self._calm(x, y, known) - np.log(self.law(np.hypot(*np.gradient(ground, JOIN))))
        calm = calm * fade + calm[known].mean() * (1 - fade)
        return Smoothed(x, y, JOIN, dict(offset=self.shift + (gap - self.shift) * fade, rough=np.exp(np.clip(calm, -4, 2))))

    def _calm(self, x, y, known):
        """Logarithm of the height of bumps up to about 100 m wide in the HiRISE model, relative to the noise layers.

        The mean of the logarithm, so that single rims and scarps do not count too much.
        """
        cell = JOIN / 4
        short = lambda a: np.log(np.abs(a - gaussian_filter(a, 3)) + 1e-3)
        rows, columns = (slice(i[0], i[-1] + 1) for i in (np.flatnonzero(known.any(a)) for a in (1, 0)))
        finer = lambda v: (v[:, None] + cell * np.array([-1.5, -0.5, 0.5, 1.5])).ravel()
        z = short(self._model(finer(x[columns]), finer(y[rows]), cell))
        bumps = np.full(known.shape, np.nan)
        bumps[rows, columns] = z.reshape(len(z) // 4, 4, -1, 4).mean((1, 3))
        seen, side = ~np.isnan(bumps), cell * np.arange(200)
        if not seen.any() or not self.waves:
            return np.zeros(known.shape)
        bumps = gaussian_filter(np.where(seen, bumps, 0), 600 / JOIN) / np.maximum(gaussian_filter(seen.astype(float), 600 / JOIN), 1e-9)
        near = distance_transform_edt(~seen, return_distances=False, return_indices=True)
        return gaussian_filter(bumps[tuple(near)], 200 / JOIN) - short(self._noise_sum(side, side, cell, self.waves, "relief")).mean()

    def _noise_sum(self, x, y, dx, waves, name):
        shown = [(spacing, h) for spacing, h in waves if spacing >= 1.5 * dx]
        if not shown:
            return np.zeros((len(y), len(x)))
        return layers(self.key, [f"{name} {spacing:g}" for spacing, _ in shown], x, y, shown[0][0], [h for _, h in shown], bounded=True)

    def base(self, x, y, dx):
        """Height without landforms, roughness relative to the origin, share of measured shape (None if nothing is measured)."""
        waves = self._noise_sum(x, y, dx, self.waves, "relief")
        if self.product is None:
            steep = np.hypot(*self.tilt)
            along = (x[None, :] * self.tilt[0] + y[:, None] * self.tilt[1]) / max(steep, 1e-9)
            return SWELL * steep * np.sin(along / SWELL) + waves, 1.0, None
        if self.s.estimated:
            z, rough = self._estimate(x, y, dx)
            return z + rough * waves, rough / self.typical, None
        step = max(1.0, dx)
        pad = int(np.ceil((EDGE + 4) / step)) + 3
        gx, gy = _around(x, step, pad), _around(y, step, pad)
        real = self._model(gx, gy, step)
        gaps = np.isnan(real)
        depth = self._measured[3].grid("depth", x, y)
        ragged = 0.25 * smooth(self.key, "border", x, y, 260.0, 4) if dx < 60 and 0 < depth.max() and depth.min() < 2 * BORDER else 0
        share = smoothstep((depth + BORDER * (ragged - 0.4)) / BORDER)
        # the terrain at the origin stays measured even if it lies close to the edge
        share = np.maximum(share, smoothstep((1.5 * self.half + JOIN - np.hypot(x[None, :], y[:, None])) / JOIN))
        if gaps.any() or share.min() < 1:
            z, rough = self._estimate(x, y, dx)
            z = z + rough * waves + landforms.craters(x, y, self.craters(x, y, 2 * dx))[0]
            rough = rough / self.typical
        if gaps.all():
            return z, rough, np.zeros_like(z)
        v, u = (y - gy[0]) / step, (x - gx[0]) / step
        if gaps.any():
            away, nearest = distance_transform_edt(~gaps), distance_transform_edt(gaps, return_distances=False, return_indices=True)
            real = real[tuple(nearest)]
            share = share * np.clip(resample(smoothstep((away * step - 1) / EDGE), v, u), 0, 1)
        if dx < 2:
            real = gaussian_filter(real, relief.SMOOTH / step, truncate=3)
        real = resample(real, v, u) - self.start + self._noise_sum(x, y, dx, self.fine, "detail")
        if share.min() == 1:
            return real, 1.0, share
        return share * real + (1 - share) * z, share + (1 - share) * rough, share

    def _estimate(self, x, y, dx):
        step = max(NODE, dx)
        gx, gy = _around(x, step, 3), _around(y, step, 3)
        z = self._elevation(*np.meshgrid(gx, gy), dx)
        north, east = np.gradient(z, step)
        rough = self.law(np.hypot(north, east))
        v, u = (y - gy[0]) / step, (x - gx[0]) / step
        z, rough = resample(z, v, u) - self.start, resample(rough, v, u)
        return (z, rough) if self.s.estimated else (z + self._offset.grid("offset", x, y), rough * self._offset.grid("rough", x, y))

    # landforms

    @property
    def _scattered(self):
        """Around a HiRISE model the craters belong to the estimated ground, see base."""
        return self.product is None or self.s.estimated

    def _crater_cell(self, k, i, j):
        size, name = CRATER_CELL * 2**k, "craters" if k == 0 else f"craters {k}"
        r = rng(self.key, name, i, j)
        t = landforms.draw_craters(size**2, self.crater_rate, self.asked.crater_wear, r, *CRATERS[k:k + 2])
        return np.c_[(j + r.uniform(size=len(t))) * size, (i + r.uniform(size=len(t))) * size, t]

    def craters(self, x, y, smallest=0):
        """All craters that reach into a window."""
        found = [np.array(self.big).reshape(-1, 15)]
        for k, largest in enumerate(CRATERS[1:] if self.crater_rate else ()):
            if smallest > largest:
                continue
            size, reach = CRATER_CELL * 2**k, 1.3 * largest
            i, j = (range(int((v[0] - reach) // size), int((v[-1] + reach) // size) + 1) for v in (y, x))
            found += [self._crater_cell(k, a, b) for a in i for b in j]
        t = np.concatenate(found)
        r = 1.3 * t[:, 2]
        return t[(t[:, 2] >= smallest) & (t[:, 0] > x[0] - r) & (t[:, 0] < x[-1] + r) & (t[:, 1] > y[0] - r) & (t[:, 1] < y[-1] + r)]

    def _level(self, name, a, share, middle, rough=1.0):
        """Threshold that a given share of the surface lies below. Found once on the terrain itself."""
        if middle is not None:
            self.levels[name] = float(np.quantile((a / rough)[middle], np.clip(share, 0, 0.999))) if middle.any() else 0.0
        return self.levels[name] * rough

    def _layers(self, x, y, dx, wide=None, middle=None):
        """The ground without rocks. wide: smoothed layers from a coarse grid; without them this grid must reach far enough itself."""
        s, kept = self.s, {}

        def blur(name, a, width):
            if wide:
                return wide.grid(name, x, y)
            kept[name] = gaussian_filter(a, width / dx, mode="nearest", truncate=3)
            return kept[name]

        noise = lambda name, wavelength, octaves=1: smooth(self.key, name, x, y, wavelength, octaves)
        base, rough, share = self.base(x, y, dx)
        bed, step = landforms.ledges(base, blur("low", base, 3.0), s.ledge * (0.4 + 1.2 * s.hazards), s.hazards, self.phase, noise)
        dz, rim = landforms.craters(x, y, self.craters(x, y, 2 * dx)) if self._scattered else (0, np.zeros_like(base))
        bed = bed + dz
        mean = blur("cover", bed, 2.5)
        cover = mean + self._level("cover", bed - mean, 1 - s.bedrock, middle, rough)
        if s.bedrock > 0:
            bare = bed > cover - 0.1
            if wide:
                bed = landforms.slabs(bed, x, y, s.slab_size, self.key, bare, noise, lambda u, v: wide.at("flat", u, v), self.dx)
            else:
                bed = np.where(bare, blur("flat", bed, s.slab_size), bed)
        ground = landforms.soft_max(bed, cover, 0.05)
        material = np.where(bed > cover, BEDROCK, REGOLITH).astype(np.uint8)
        soft = np.zeros(ground.shape, bool)
        if s.sand > 0:
            mean = blur("level", ground, 9.0)
            level = mean + self._level("sand", ground - mean, s.sand, middle, rough)
            depth = level - ground
            crest = s.ripple_height * s.ripple_length
            wave = landforms.ripples(x, y, s.ripple_length, crest, s.wind, noise)
            thin = 0.05 * noise("sand edge", 6.0, 4)
            ramp = smoothstep((depth + 0.3 * crest) / max(1.5 * crest, 0.05))
            surface = level + wave * ramp + thin * (1 - ramp)
            material[surface > ground] = SAND
            ground = landforms.soft_max(surface, ground, 0.04)
            sandy = material == SAND
            patch = blur("depth", depth, 1.5) / 0.15 + noise("soft sand", 14.0, 3)      # deep sand is soft first
            soft = sandy & (patch > self._level("soft", patch, 1 - s.soft * min(1.0, 2 * s.hazards), None if middle is None else sandy & middle))
        north, east = np.gradient(gaussian_filter(ground, 0.4 / dx, truncate=3), dx)
        steep = np.hypot(north, east) > np.tan(np.radians(STEEPEST))      # loose material would slide off
        material[steep], soft = BEDROCK, soft & ~steep
        if share is not None:       # the small shapes above must not move the measured ones
            ground = ground - gaussian_filter(ground - base, relief.SMOOTH / dx, mode="nearest", truncate=3)
        if not wide:
            if share is not None:   # rocks gather below steep slopes
                north, east = np.gradient(gaussian_filter(base, 1.0 / dx), dx)
                step = np.clip((np.degrees(np.arctan(np.hypot(north, east))) - 18) / 12, 0, 1)
            foot = gaussian_filter(maximum_filter(step * (material != SAND), int(1.5 / dx) | 1), 1.0 / dx, truncate=3)
            weight = np.where(material == SAND, 0.25, 1.0) + s.clustering * (5 * foot + 6 * rim + 0.6 * (material == BEDROCK))
            kept["weight"] = weight * np.exp(0.8 * s.clustering * noise("rock patches", 18.0, 2))
            kept["bedrock"] = (material == BEDROCK).astype(float)
        return ground, material, soft, share, kept

    def _survey(self):
        """Finds the thresholds and the number of rocks on the terrain itself, so that the wanted shares hold there."""
        half = max(self.half, 20.0)
        dx = min(max(2 * half / 375, 0.4), COARSE)
        x = _around(np.array([-half, half]), dx, int(REACH / dx))
        inside = np.abs(x) <= half
        middle = inside[:, None] & inside[None, :]
        ground, material, _, _, kept = self._layers(x, x, dx, middle=middle)
        north, east = np.gradient(ground, dx)
        self.cliffs = float(((np.hypot(north, east) > np.tan(np.radians(40))) & (material == BEDROCK))[middle].mean())
        self.k = max(self.s.rocks - self.cliffs, 0.2 * self.s.rocks)
        weight = kept["weight"][middle]
        self.most = CROWDED * weight.mean()
        self.crowding = self.most / np.minimum(weight, self.most).mean()
        self.mean_colour = look.average([(material == m)[middle].mean() for m in (REGOLITH, SAND, BEDROCK)])

    # rocks

    def _rock_cell(self, i, j):
        """More rocks than needed, evenly spread. Those that are kept follow the density map."""
        r = rng(self.key, "rocks", i, j)
        d = rocks.sample_diameters(self.k, ROCK_CELL**2 * self.crowding, self.s.rock_min, self.s.rock_max, r)
        x, y = (j + r.uniform(size=len(d))) * ROCK_CELL, (i + r.uniform(size=len(d))) * ROCK_CELL
        return np.c_[x, y, d, r.uniform(size=(len(d), 7)), r.standard_normal((len(d), 3))]

    def _rocks(self, x, y, dx, wide, ground):
        s, reach = self.s, 2.3 * self.s.rock_max
        smallest = s.rock_min if dx < 1.01 * self.dx else max(s.rock_min, 2 * dx)
        if self.k <= 0 or smallest >= s.rock_max:
            return []
        i, j = (range(int((v[0] - reach) // ROCK_CELL), int((v[-1] + reach) // ROCK_CELL) + 1) for v in (y, x))
        t = np.concatenate([self._rock_cell(a, b) for a in i for b in j])
        t = t[(t[:, 2] >= smallest) & (t[:, 0] > x[0] - reach) & (t[:, 0] < x[-1] + reach) & (t[:, 1] > y[0] - reach) & (t[:, 1] < y[-1] + reach)]
        t = t[t[:, 3] * self.most < wide.at("weight", t[:, 0], t[:, 1])]
        t = t[rocks.apart(*t[:, :3].T)]
        tail = t[(t[:, 2] > 0.5) & (t[:, 4] < 0.6)]
        tail = tail[wide.at("bedrock", tail[:, 0], tail[:, 1]) < 0.5]
        for px, py, d in tail[:, :3]:
            landforms.drift(ground, x, y, px, py, d, np.radians(s.wind))
        near = 0.75 * s.rock_max
        t = t[(t[:, 0] > x[0] - near) & (t[:, 0] < x[-1] + near) & (t[:, 1] > y[0] - near) & (t[:, 1] < y[-1] + near)]
        if not len(t):
            return []
        at = [np.clip(np.round((p - v[0]) / dx).astype(int), 0, len(v) - 1) for p, v in ((t[:, 1], y), (t[:, 0], x))]
        return rocks.make(*t[:, :3].T, ground[tuple(at)], s.burial, s.angular, t[:, 5:10], t[:, 10:])

    # windows

    def window(self, i, j, rows, columns, dx, colours=False):
        """The surface at the points (j + column) dx, (i + row) dx."""
        plain = dx > SMALLEST
        reach = 2 * dx if plain else REACH if dx >= COARSE else max(0.75 * self.s.rock_max, 3.5, 20 * dx)
        m = int(np.ceil(reach / dx)) + 1
        x, y = (j - m + np.arange(columns + 2 * m)) * dx, (i - m + np.arange(rows + 2 * m)) * dx
        groups, soft = [], np.zeros((len(y), len(x)), bool)
        if plain:
            ground, _, share = self.base(x, y, dx)
            if self._scattered:
                ground = ground + landforms.craters(x, y, self.craters(x, y, 3 * dx))[0]
            material = np.full(ground.shape, REGOLITH, np.uint8)
        else:
            wide = None
            if dx < COARSE:
                cx, cy = (_around(v, COARSE, int(REACH / COARSE)) for v in (x, y))
                wide = Smoothed(cx, cy, COARSE, self._layers(cx, cy, COARSE)[4])
            ground, material, soft, share, kept = self._layers(x, y, dx, wide)
            groups = self._rocks(x, y, dx, wide or Smoothed(x, y, dx, kept), ground)
        large = SEPARATE * self.s.scale
        small, groups = [g.pick(g.d < large) for g in groups], [g.pick(g.d >= large) for g in groups]
        pebbles = rocks.tops(small, x, y, dx)
        stone = pebbles > ground
        ground = np.maximum(ground, pebbles)
        blocks = rocks.tops(groups, x, y, dx)
        stone |= blocks > ground
        z = np.maximum(ground, blocks)
        material[stone] = ROCK
        origin = np.full(z.shape, MODELLED, np.uint8)
        if share is not None:
            origin[share > 0] = INTERPOLATED
            origin[share > 0.999] = MEASURED
            origin[stone] = MODELLED
        cut = slice(m, m + rows), slice(m, m + columns)
        inside = lambda g: (g.x >= x[m]) & (g.x < x[m] + columns * dx) & (g.y >= y[m]) & (g.y < y[m] + rows * dx)
        groups = [g.pick(inside(g)) for g in groups]
        count = sum(len(g.d) for g in groups) + sum(int(inside(g).sum()) for g in small)
        shown = None
        if colours:
            shown = look.colours(self.key, x, y, dx, z, material, self.mean_colour if plain else None)[cut]
        return Window(x[cut[1]], y[cut[0]], z[cut], ground[cut], material[cut], (soft & (material == SAND))[cut], origin[cut], groups, count, shown)