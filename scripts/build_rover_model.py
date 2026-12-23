"""Packs the rover's meshes into one small file for the web view.

python scripts/build_rover_model.py <luemmelbot_sim/meshes/...> <luemmelbot_sim/models/...sdf>
Needs trimesh and fast-simplification. Output: src/marsterrain/web/lib/rover.bin
Layout: uint32 length of the JSON head, head, then for each part positions (int16 x 3, 0.02 mm x scale), normals (int8 x 3), colour index (uint8), triangles (uint16 x 3).
"""
import json
import re
import sys
from pathlib import Path

import fast_simplification
import numpy as np
import trimesh

meshes, sdf = Path(sys.argv[1]), Path(sys.argv[2]).read_text()
out = Path(__file__).parent.parent / "src/marsterrain/web/lib/rover.bin"
MOVING = ("lower_arm", "upper_arm", "upright", "wheel", "shock_a_body", "shock_a_rod", "shock_b_body", "shock_b_rod")
# triangles kept per mesh, thin black parts need more to stay in shape
KEEP = dict(chassis_black=12000, chassis_steel=4500, chassis_dark=3000, chassis_white=2500, chassis_red=2500, camera_red=5000, camera_black=4000,
            lidar_black=5000, lidar_silver=5000, kamera_black=1500, tof_black=1500, tof_dark=1500)

colour = {}
for uri, diffuse in re.findall(r"/meshes/(?:[^/<]*/)*([^/<]+)\.stl</uri>.*?<diffuse>([^<]*)</diffuse>", sdf, re.S):
    colour.setdefault(uri.rsplit("_", 1)[1], [round(float(v), 3) for v in diffuse.split()[:3]])
palette = sorted(colour)


def load(path):
    m = trimesh.load(path)
    m.merge_vertices()
    moving = path.stem.startswith(MOVING)
    keep = min(len(m.faces), KEEP.get(path.stem, 450 if moving else 1200))
    if path.stem.startswith("wheel"):
        keep = min(len(m.faces), 2600)
    if keep < len(m.faces):
        v, f = fast_simplification.simplify(m.vertices.astype("f4"), m.faces.astype("i4"), 1 - keep / len(m.faces), agg=3)
        m = trimesh.Trimesh(v, f)
    m = trimesh.graph.smooth_shade(m, angle=np.radians(32))
    return m, palette.index(path.stem.rsplit("_", 1)[1])


def parts():
    files = sorted(meshes.glob("*.stl"))
    body = [f for f in files if not f.stem.startswith(MOVING)]
    for group in ("chassis_black", "chassis_steel", "chassis_", "lidar", ""):       # in pieces, 16 bit indices reach 65536 points
        piece = [f for f in body if f.stem.startswith(group)]
        body = [f for f in body if f not in piece]
        yield "body", piece
    for side in ("left", "right"):
        for name in MOVING:
            yield f"{name}_{side}", [f for f in files if f.stem.startswith(f"{name}_{side}_")]


head, blocks, total = dict(palette=[colour[c] for c in palette], parts=[]), [], 0
for name, files in parts():
    pos, nrm, col, tri, n = [], [], [], [], 0
    for m, c in map(load, files):
        pos.append(m.vertices), nrm.append(m.vertex_normals), col.append(np.full(len(m.vertices), c)), tri.append(m.faces + n)
        n += len(m.vertices)
    pos, tri = np.concatenate(pos), np.concatenate(tri)
    assert n < 65536, name
    scale = float(np.abs(pos).max() / 32000)
    blocks += [(pos / scale).round().astype("<i2").tobytes(), (np.concatenate(nrm) * 127).round().astype("i1").tobytes(), np.concatenate(col).astype("u1").tobytes(),
               tri.astype("<u2").tobytes()]
    head["parts"].append(dict(name=name, vertices=n, triangles=len(tri), scale=scale))
    total += len(tri)
text = json.dumps(head).encode()
text += b" " * (-(len(text) + 4) % 8)
out.write_bytes(np.uint32(len(text)).tobytes() + text + b"".join(b + b"\0" * (-len(b) % 4) for b in blocks))
print(out, f"{out.stat().st_size / 1e6:.2f} MB, {total} triangles", {p["name"]: p["triangles"] for p in head["parts"]})
