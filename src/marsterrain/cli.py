"""mars-terrain ui | generate | batch"""
import argparse
import csv
import multiprocessing
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from .params import FIELDS, PRESETS, REGIONS, Settings


def add_settings(p):
    p.add_argument("--preset", choices=PRESETS, default="mixed")
    p.add_argument("--region", choices=REGIONS, help="real terrain that sets the roughness")
    p.add_argument("--place", metavar="MODEL,LON,LAT", help="real place from a HiRISE model, or global,LON,LAT for any place with only the slope measured")
    for key, f in FIELDS.items():
        p.add_argument("--" + key.replace("_", "-"), type=float, metavar=f.unit or "N", help=f"{f.en}: {f.help_en} ({f.lo:g} to {f.hi:g})")
    p.add_argument("--start", metavar="X,Y[,DEG]", help="own start pose in metres from the centre")
    p.add_argument("--goal", metavar="X,Y[,DEG]", help="own goal pose, a safe path from the start to it is searched")
    p.add_argument("--east", type=float, metavar="m", help="moves the terrain on the surface it is cut from, metres in the model")
    p.add_argument("--north", type=float, metavar="m", help="the same towards the north")
    p.add_argument("--variant", type=int, help="first variant of the seed that is tried")
    p.add_argument("--task", action="store_true", default=None, help="add start, goal and a safe path, terrains without one are rejected")
    p.add_argument("--world-name", default="mars", help="name of the Gazebo world")
    p.add_argument("--obj", action="store_true", help="also write the ground as OBJ text mesh (slow)")
    p.add_argument("--mars-gravity", action="store_true", help="3.72 instead of 9.81 m/s2")


def settings_from(a, seed):
    changes = {k: v for k in (*FIELDS, "region", "place", "task", "start", "goal", "east", "north", "variant") if (v := getattr(a, k)) is not None}
    return Settings.preset(a.preset, seed=seed, **changes)


def make_one(job):
    from . import export, terrain
    s, folder, world, gravity, light, obj = job
    t = terrain.generate(s)
    r = export.export(t, folder, world, gravity, light=light, obj=obj)
    task = r["task"] or {}
    return dict(seed=s.seed, folder=Path(folder).name, task_ok=t.info.get("task_ok"), rejected=len(t.info.get("rejected", [])), impassable=r["result"]["impassable"],
                risky=r["result"]["risky"], safe_path_m=task.get("safe_path_m"), straight_line_m=task.get("straight_line_m"), rocks=t.info["rocks"])


def pool(jobs=None):
    return ProcessPoolExecutor(jobs or max(1, os.cpu_count() // 2), multiprocessing.get_context("spawn"))


def main(argv=None):
    p = argparse.ArgumentParser(prog="mars-terrain", description="Mars-like terrain for rover simulation")
    sub = p.add_subparsers(dest="command", required=True)
    u = sub.add_parser("ui", help="web view for adjusting and looking")
    u.add_argument("--port", type=int, default=8765)
    u.add_argument("--out", type=Path, default=Path("~/mars-terrains"), help="folder for exports")
    u.add_argument("--world-name", default="mars", help="name of the Gazebo world")
    u.add_argument("--no-browser", action="store_true")
    g = sub.add_parser("generate", help="one terrain")
    b = sub.add_parser("batch", help="many terrains with consecutive seeds")
    for q in (g, b):
        add_settings(q)
        q.add_argument("--seed", type=int, default=1)
        q.add_argument("--out", type=Path, required=True)
    b.add_argument("--count", type=int, required=True)
    b.add_argument("--jobs", type=int, help="processes, default: half of the threads")
    a = p.parse_args(argv)
    if a.command == "ui":
        from .server import serve
        serve(a.port, a.out, a.world_name, not a.no_browser)
        return 0
    from .export import EARTH, MARS
    gravity = MARS if a.mars_gravity else EARTH
    try:
        settings_from(a, a.seed)
    except ValueError as e:
        p.error(str(e))
    start = time.time()
    if a.command == "generate":
        r = make_one((settings_from(a, a.seed), a.out, a.world_name, gravity, False, a.obj))
        path = f"safe path {r['safe_path_m']} m for {r['straight_line_m']} m straight, {r['rejected']} rejected, " if r["safe_path_m"] else ""
        print(f"{a.out}: {100 * r['impassable']:.1f} % impassable, {path}{time.time() - start:.1f} s")
        if (a.task or a.goal) and not r["safe_path_m"]:
            print("warning: no safe path found", file=sys.stderr)
        elif a.task and r["task_ok"] is False:
            print("warning: the straight line from start to goal is free", file=sys.stderr)
        return 0
    jobs = [(settings_from(a, seed), a.out / f"terrain_{seed:05d}", a.world_name, gravity, True, a.obj) for seed in range(a.seed, a.seed + a.count)]
    a.out.mkdir(parents=True, exist_ok=True)
    with pool(a.jobs) as workers, open(a.out / "index.csv", "w", newline="") as f:
        table = None
        for i, row in enumerate(workers.map(make_one, jobs), 1):
            table = table or csv.DictWriter(f, row)
            if i == 1:
                table.writeheader()
            table.writerow(row)
            f.flush()
            print(f"\r{i}/{a.count}  {(time.time() - start) / i:.1f} s each", end="", flush=True)
    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
