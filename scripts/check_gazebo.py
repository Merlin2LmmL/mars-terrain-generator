"""Loads an exported terrain in Gazebo, compares a LiDAR scan with the truth map and drops boxes on it.

python scripts/check_gazebo.py <terrain folder>      (needs gz sim, e.g. after sourcing ROS 2 Jazzy)
"""
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from scipy.ndimage import map_coordinates

folder = Path(sys.argv[1]).resolve()
truth, report = np.load(folder / "truth.npz"), json.loads((folder / "report.json").read_text())
z, res, half = truth["height"].astype(float), float(truth["res"]), report["settings"]["size"] / 2
height = lambda x, y: map_coordinates(z, [(np.asarray(y) + half) / res, (np.asarray(x) + half) / res], order=1, mode="nearest")
start = (report["task"] or {}).get("start", dict(x=0.0, y=0.0))
eye = np.array([start["x"], start["y"], float(height([start["x"]], [start["y"]])[0]) + 0.5])
rng = np.random.default_rng(0)
spots = rng.uniform(-0.8 * half, 0.8 * half, (8, 2))

LIDAR = f"""<model name="probe"><static>true</static><pose>{eye[0]} {eye[1]} {eye[2]} 0 0 0</pose><link name="l"><sensor name="lidar" type="gpu_lidar"><topic>probe</topic>
<update_rate>10</update_rate><always_on>1</always_on><lidar><scan><horizontal><samples>360</samples><min_angle>-3.14159265</min_angle><max_angle>3.14159265</max_angle></horizontal>
<vertical><samples>16</samples><min_angle>-0.8</min_angle><max_angle>-0.02</max_angle></vertical></scan><range><min>0.1</min><max>40</max></range></lidar></sensor></link></model>"""
BOX = """<model name="box{i}"><pose>{x} {y} {z} 0 0 0</pose><link name="l"><inertial><mass>1</mass><inertia><ixx>.002</ixx><iyy>.002</iyy><izz>.002</izz></inertia></inertial>
<collision name="c"><geometry><box><size>.1 .1 .1</size></box></geometry></collision></link></model>"""
boxes = "".join(BOX.format(i=i, x=x, y=y, z=float(height([x], [y])[0]) + 0.25) for i, (x, y) in enumerate(spots))
world = (folder / "world.sdf").read_text().replace("</world>", LIDAR + boxes + "</world>").replace("<real_time_factor>1.0<", "<real_time_factor>0<")
test = folder / "check.sdf"
test.write_text(world)
name = world.split('<world name="')[1].split('"')[0]

begin = time.time()
sim = subprocess.Popen(["gz", "sim", "-s", "-r", "--headless-rendering", "-v", "2", str(test)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, preexec_fn=os.setsid,
                       env=os.environ | {"GZ_PARTITION": "mars_terrain_check"})


def topic(which):
    r = subprocess.run(["gz", "topic", "-e", "-t", which, "-n", "1", "--json-output"], capture_output=True, text=True, timeout=120, env=os.environ | {"GZ_PARTITION": "mars_terrain_check"})
    return json.loads(r.stdout.splitlines()[0])


def sim_time():
    t = topic("/stats")["simTime"]
    return int(t.get("sec", 0)) + t.get("nsec", 0) / 1e9


try:
    scan = topic("/probe")
    loaded = time.time() - begin
    time.sleep(3)
    before, clock = sim_time(), time.time()
    time.sleep(8)
    speed = (sim_time() - before) / (time.time() - clock)
    poses = topic(f"/world/{name}/pose/info")
finally:
    os.killpg(sim.pid, signal.SIGKILL)
    test.unlink()

seen = np.array([float(v) for v in scan["ranges"]]).reshape(16, 360)
v, h = np.meshgrid(np.linspace(-0.8, -0.02, 16), np.linspace(-np.pi, np.pi, 360), indexing="ij")
s = np.arange(0.1, 1.5 * half, 0.01)
want = np.full(v.shape, np.inf)
for i in range(16):
    d = np.stack([np.cos(v[i]) * np.cos(h[i]), np.cos(v[i]) * np.sin(h[i]), np.sin(v[i])], 1)
    p = eye + d[:, None] * s[None, :, None]
    inside = (np.abs(p[..., 0]) < half) & (np.abs(p[..., 1]) < half)
    hit = inside & (p[..., 2] <= height(p[..., 0].ravel(), p[..., 1].ravel()).reshape(p.shape[:2]))
    any_ = hit.any(1)
    want[i, any_] = s[hit.argmax(1)[any_]]
both = np.isfinite(seen) & np.isfinite(want)
error = np.abs(seen[both] - want[both])
rest = {p["name"]: p["position"] for p in poses["pose"] if p.get("name", "").startswith("box")}
gap = np.array([rest[f"box{i}"].get("z", 0) - height([rest[f"box{i}"].get("x", 0)], [rest[f"box{i}"].get("y", 0)])[0] for i in range(len(spots))])
print(f"first scan after {loaded:.1f} s, then {speed:.1f} x real time")
print(f"LiDAR: {both.sum()} of {np.isfinite(want).sum()} expected hits, error median {1000 * np.median(error):.0f} mm, 90 % below {1000 * np.percentile(error, 90):.0f} mm")
print("box centres above ground (cm, 5 expected):", (100 * gap).round(1).tolist())
ok = both.sum() > 0.97 * np.isfinite(want).sum() and np.median(error) < 0.03 and np.all(gap > 0)
print("passed" if ok else "FAILED")
sys.exit(not ok)
