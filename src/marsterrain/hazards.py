"""The truth map: what the rover can cross, why not, and a task with a known safe path. Model metres."""
from dataclasses import dataclass

import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter, label, maximum_filter, minimum_filter
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra

SAFE, RISKY, IMPASSABLE = 0, 1, 2
NONE, OBSTACLE, EDGE, SLOPE, SOFT_SAND = range(5)
REGOLITH, SAND, BEDROCK, ROCK = range(4)
KINDS = ("none", "obstacle", "edge", "slope", "soft_sand")


@dataclass
class Assessment:
    slope: np.ndarray       # degrees, over about half the rover length
    step: np.ndarray        # largest height difference within half a wheel, metres
    classes: np.ndarray
    kinds: np.ndarray


def assess(z, res, s, material, soft):
    smooth = gaussian_filter(z, s.rover_length / 4 / res, mode="nearest")
    gy, gx = np.gradient(smooth, res)
    slope = np.degrees(np.arctan(np.hypot(gx, gy)))
    w = 2 * max(1, int(round(s.wheel / 4 / res))) + 1
    step = maximum_filter(z, w, mode="nearest") - minimum_filter(z, w, mode="nearest")
    high, steep = step > s.step_limit, slope > s.slope_limit
    classes = np.zeros(z.shape, np.uint8)
    classes[(step > 0.6 * s.step_limit) | (slope > 0.7 * s.slope_limit) | soft] = RISKY
    classes[high | steep] = IMPASSABLE
    rocky = maximum_filter(material == ROCK, w)
    kinds = np.zeros(z.shape, np.uint8)
    kinds[soft] = SOFT_SAND
    kinds[steep] = SLOPE
    kinds[high & ~rocky] = EDGE
    kinds[high & rocky] = OBSTACLE
    return Assessment(slope.astype(np.float32), step.astype(np.float32), classes, kinds)


@dataclass
class Task:
    start: tuple            # x, y in metres from the lower left corner
    goal: tuple
    path: np.ndarray        # m x 2
    length: float
    direct: float
    direct_blocked: bool


def block_max(a, k):
    n = a.shape[0] // k
    return a[:n * k, :n * k].reshape(n, k, n, k).max((1, 3))


def grid_graph(cost, cell):
    """8-connected graph over the cells with finite cost."""
    n, m = cost.shape
    ids = np.arange(n * m).reshape(n, m)
    rows, cols, vals = [], [], []
    for di, dj in ((0, 1), (1, 0), (1, 1), (1, -1)):
        a = (slice(0, n - di), slice(max(0, -dj), m - max(0, dj)))
        b = (slice(di, n), slice(max(0, dj), m + min(0, dj)))
        w = (cost[a] + cost[b]) / 2 * cell * np.hypot(di, dj)
        ok = np.isfinite(w)
        rows.append(ids[a][ok]), cols.append(ids[b][ok]), vals.append(w[ok])
    return coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), (n * m, n * m)).tocsr()


def line_cells(a, b):
    k = int(max(abs(a[0] - b[0]), abs(a[1] - b[1]))) + 1
    return np.linspace(a[0], b[0], k).round().astype(int), np.linspace(a[1], b[1], k).round().astype(int)


def safe_spot(found, res, s):
    """Row and column of a safe place for the rover next to the centre."""
    n = len(found.classes)
    room = distance_transform_edt(np.pad(found.classes == SAFE, 1))[1:-1, 1:-1] * res
    i, j = np.indices((n, n)) - n // 2
    free = room > 0.6 * np.hypot(s.rover_length, s.rover_width)
    return divmod(int(np.where(free, np.hypot(i, j), n + n * (room.max() - room)).argmin()), n)


def plan_task(found, res, s, rng, starts=10, start=None, goal=None):
    """Start and goal with a safe path whose straight line is blocked. None if the terrain offers no such pair.

    A given start or goal is kept. If both are given the path is empty when there is no safe one.
    """
    k = max(1, int(round(min(0.1, s.rover_width / 3) / res)))
    cell = k * res
    bad = block_max((found.classes == IMPASSABLE) | (found.kinds == SOFT_SAND), k)
    risky = block_max(found.classes == RISKY, k)
    n = bad.shape[0]
    room = distance_transform_edt(~np.pad(bad, 1, constant_values=True))[1:-1, 1:-1] * cell
    free = room > s.rover_width / 2
    parts, count = label(free, np.ones((3, 3)))

    def closest(p):
        """Free cell next to a given point, at most a rover length away."""
        at = np.argwhere(free)
        away = np.hypot(*((at + 0.5) * cell - p[::-1]).T) if len(at) else np.array([np.inf])
        return tuple(at[away.argmin()]) if away.min() <= s.rover_length else None

    first, last = (p and closest(p) for p in (start, goal))
    if start and goal:
        straight = float(np.hypot(goal[0] - start[0], goal[1] - start[1]))
        blocked = bool(bad[line_cells(*((np.array(p[::-1]) / cell).astype(int).clip(0, n - 1) for p in (start, goal)))].any())
        if not first or not last or parts[first] != parts[last]:
            return Task(start, goal, np.empty((0, 2)), None, straight, blocked)
    elif (start or goal) and not (first or last):
        return None
    if count == 0:
        return None
    free &= parts == (parts[first or last] if start or goal else np.bincount(parts.ravel())[1:].argmax() + 1)
    cost = np.where(free, np.where(risky, 2.0, 1.0), np.inf)
    graph = grid_graph(cost, cell)

    def way(prev, b):
        node, path = b[0] * n + b[1], []
        while node >= 0:
            path.append(node)
            node = prev[node]
        path = np.array(path[::-1])
        p = np.c_[path % n + 0.5, path // n + 0.5] * cell
        return p, np.hypot(*np.diff(p, axis=0).T).sum()

    if start and goal:
        p, length = way(dijkstra(graph, directed=False, indices=first[0] * n + first[1], return_predecessors=True)[1], last)
        return Task(start, goal, np.r_[[start], p, [goal]], length, straight, blocked)
    calm = np.argwhere(free & (room > max(s.rover_width, s.rover_length) * 0.75))
    if len(calm) == 0:
        return None
    ii, jj = np.indices((n, n))
    want = s.distance * s.size
    options = []
    edge = np.minimum(calm, n - 1 - calm).min(1)
    near_edge = calm[edge < 0.25 * n]
    pool = near_edge if len(near_edge) else calm
    ok_goal = np.zeros((n, n), bool)
    ok_goal[tuple(calm.T)] = True
    if start or goal:
        pool = np.array([first or last])
    for a in pool[rng.choice(len(pool), min(starts, len(pool)), replace=False)]:
        direct = np.hypot(ii - a[0], jj - a[1]) * cell
        ring = ok_goal & (np.abs(direct - want) < 0.05 * s.size)
        if not ring.any():
            continue
        dist, prev = dijkstra(graph, directed=False, indices=a[0] * n + a[1], return_predecessors=True)
        goals = np.argwhere(ring & np.isfinite(dist.reshape(n, n)))
        for b in goals[rng.permutation(len(goals))[:25]]:
            p, length = way(prev, b)
            straight = np.hypot(*(b - a)) * cell
            if s.detour_min <= length / straight <= s.detour_max:
                options.append((bool(bad[line_cells(a, b)].any()), length / straight, Task(tuple(p[0]), tuple(p[-1]), p, length, straight, False)))
    if not options:
        return None
    blocked = [o for o in options if o[0]]
    hit, _, task = (blocked or options)[rng.integers(len(blocked or options))]
    task.direct_blocked = hit
    if goal:
        task.start, task.goal, task.path = task.goal, goal, task.path[::-1]
    elif start:
        task.start = start
    return task