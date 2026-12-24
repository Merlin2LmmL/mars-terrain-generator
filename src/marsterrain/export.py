"""Writes a terrain for Gazebo and other simulators, with truth map and report."""
import io
import json
import math
import struct
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates

from . import look
from .hazards import KINDS, SAFE, safe_spot
from .params import FIELDS
from .sources import ASSUMPTION, SOURCES
from .terrain import INTERPOLATED, MEASURED, MODELLED

MAX_NODES = 1001        # per side; 2 million triangles load in Gazebo in about 8 s on a laptop
EARTH, MARS = 9.81, 3.72


def write_stl(path, vertices, faces):
    tri = vertices[faces].astype("<f4")
    nrm = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-12)
    rec = np.zeros(len(faces), dtype=[("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    rec["n"], rec["v"] = nrm, tri
    with open(path, "wb") as f:
        f.write(b"mars terrain".ljust(80, b" ") + np.uint32(len(faces)).tobytes() + rec.tobytes())


def write_obj(path, vertices, faces, uv, texture):
    name = Path(path).stem
    Path(path).with_suffix(".mtl").write_text(f"newmtl {name}\nKa 1 1 1\nKd 1 1 1\nKs 0 0 0\nmap_Kd {texture}\n")
    with open(path, "w") as f:
        f.write(f"mtllib {name}.mtl\no {name}\n")
        np.savetxt(f, vertices, "v %.4f %.4f %.4f")
        np.savetxt(f, uv, "vt %.5f %.5f")
        f.write(f"usemtl {name}\n")
        g = faces + 1
        np.savetxt(f, np.c_[g[:, 0], g[:, 0], g[:, 1], g[:, 1], g[:, 2], g[:, 2]], "f %d/%d %d/%d %d/%d")


def write_glb(path, parts):
    """Binary glTF. parts: dicts with vertices, faces, colour and optionally uv and texture (RGB array). glTF is y-up."""
    blob, views, accessors, meshes, nodes, materials, images = bytearray(), [], [], [], [], [], []

    def add(data, target=None):
        blob.extend(b"\0" * (-len(blob) % 4))
        views.append(dict(buffer=0, byteOffset=len(blob), byteLength=len(data)) | (dict(target=target) if target else {}))
        blob.extend(data)
        return len(views) - 1

    def accessor(a, kind, code, target, **extra):
        accessors.append(dict(bufferView=add(a.tobytes(), target), componentType=code, count=a.size if kind == "SCALAR" else len(a), type=kind) | extra)
        return len(accessors) - 1

    for i, p in enumerate(parts):
        v = p["vertices"]
        v = np.c_[v[:, 0], v[:, 2], -v[:, 1]].astype("<f4")
        f = p["faces"]
        if p.get("flat"):
            v, f = v[f].reshape(-1, 3), np.arange(3 * len(f)).reshape(-1, 3)
        tri = v[f]
        face = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        nrm = np.stack([np.bincount(f.ravel(), np.repeat(face[:, a], 3), len(v)) for a in range(3)], 1)
        nrm = (nrm / np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-12)).astype("<f4")
        uv = p.get("uv")
        if not p.get("flat"):       # own normals for faces at sharp edges, otherwise rock steps look like sand
            unit = face / np.maximum(np.linalg.norm(face, axis=1, keepdims=True), 1e-12)
            sharp = (np.einsum("fvc,fc->fv", nrm[f], unit) < 0.9).any(1)
            extra = f[sharp].ravel()
            f = f.copy()
            f[sharp] = len(v) + np.arange(len(extra)).reshape(-1, 3)
            v, nrm = np.concatenate([v, v[extra]]), np.concatenate([nrm, np.repeat(unit[sharp], 3, 0).astype("<f4")])
            uv = uv if uv is None else np.concatenate([uv, uv[extra]])
        attributes = dict(POSITION=accessor(v, "VEC3", 5126, 34962, min=v.min(0).tolist(), max=v.max(0).tolist()), NORMAL=accessor(nrm, "VEC3", 5126, 34962))
        look_ = dict(metallicFactor=0, roughnessFactor=1, baseColorFactor=[*p.get("colour", (1, 1, 1)), 1])
        if uv is not None:
            uv = np.c_[uv[:, 0], 1 - uv[:, 1]].astype("<f4")
            attributes["TEXCOORD_0"] = accessor(uv, "VEC2", 5126, 34962)
            png = io.BytesIO()
            Image.fromarray(p["texture"]).save(png, "PNG", compress_level=1)
            images.append(dict(bufferView=add(png.getvalue()), mimeType="image/png"))
            look_["baseColorTexture"] = dict(index=len(images) - 1)
        materials.append(dict(name=p["name"], pbrMetallicRoughness=look_))
        meshes.append(dict(name=p["name"], primitives=[dict(attributes=attributes, indices=accessor(f.astype("<u4").ravel(), "SCALAR", 5125, 34963), material=i)]))
        nodes.append(dict(name=p["name"], mesh=i))
    blob.extend(b"\0" * (-len(blob) % 4))
    head = dict(asset=dict(version="2.0", generator="mars-terrain-generator"), scene=0, scenes=[dict(nodes=list(range(len(nodes))))], nodes=nodes,
                meshes=meshes, materials=materials, accessors=accessors, bufferViews=views, buffers=[dict(byteLength=len(blob))])
    if images:
        head |= dict(images=images, textures=[dict(source=i) for i in range(len(images))])
    text = json.dumps(head).encode()
    text += b" " * (-len(text) % 4)
    with open(path, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(blob)))
        f.write(struct.pack("<I4s", len(text), b"JSON") + text + struct.pack("<I4s", len(blob), b"BIN\0"))
        f.write(blob)


def ground_mesh(t, nodes=MAX_NODES):
    """Triangles of the ground without the separate rocks, centred on the origin. Also returns the height error."""
    n = t.ground.shape[0]
    k = min(n, nodes)
    at = np.linspace(0, n - 1, k)
    i, j = np.meshgrid(at, at, indexing="ij")
    z = t.ground if k == n else map_coordinates(t.ground, [i, j], order=1)
    x = at * t.res - t.size / 2
    X, Y = np.meshgrid(x, x)
    v = np.c_[X.ravel(), Y.ravel(), z.ravel()]
    ids = np.arange(k * k).reshape(k, k)
    a, b, c, d = ids[:-1, :-1].ravel(), ids[:-1, 1:].ravel(), ids[1:, 1:].ravel(), ids[1:, :-1].ravel()
    faces = np.stack([np.c_[a, b, c], np.c_[a, c, d]], 1).reshape(-1, 3)
    back = np.arange(n) * (k - 1) / (n - 1)
    error = np.abs(map_coordinates(z, np.meshgrid(back, back, indexing="ij"), order=1) - t.ground)
    mid = np.minimum(((at[:-1] + at[1:]) / 2).round().astype(int), n - 1)
    soft = np.repeat(t.soft[np.ix_(mid, mid)].ravel(), 2)
    uv = np.c_[(X.ravel() / t.size + 0.5), (Y.ravel() / t.size + 0.5)]
    return v, faces, uv, soft, float(np.percentile(error, 99))


def rock_mesh(t):
    if not t.rocks:
        return np.empty((0, 3)), np.empty((0, 3), int)
    vs, fs, start = [], [], 0
    for r in t.rocks:
        vs.append(r.vertices + [r.x - t.size / 2, r.y - t.size / 2, 0])
        fs.append(r.faces + start)
        start += len(r.vertices)
    return np.concatenate(vs), np.concatenate(fs)


def world_sdf(parts, name, gravity, size, friction, friction_soft):
    # No shadows: every camera would draw the whole terrain again for them, and the LiDAR does not see them.
    # Gazebo does not turn y-up glTF files upright by itself
    visual = '<visual name="surface"><pose>0 0 0 1.5707963 0 0</pose><geometry><mesh><uri>meshes/terrain.glb</uri></mesh></geometry></visual>'

    def contact(part):
        mu = friction_soft if part == "soft" else friction
        return (f'<collision name="{part}"><geometry><mesh><uri>meshes/{part}.stl</uri></mesh></geometry>'
                f"<surface><friction><ode><mu>{mu}</mu><mu2>{mu}</mu2></ode></friction></surface></collision>")

    # walls that only stop the wheels: the LiDAR sees visuals, not collisions. Without friction, else a rover climbs up and tips over.
    d = size / 2 + 0.05
    smooth = '<surface><friction><ode><mu>0</mu><mu2>0</mu2></ode></friction></surface>'
    walls = [f'<collision name="edge_{i}"><pose>{x} {y} 0 0 0 0</pose><geometry><box><size>{w} {h} 40</size></box></geometry>{smooth}</collision>'
             for i, (x, y, w, h) in enumerate(((d, 0, 0.1, size), (-d, 0, 0.1, size), (0, d, size, 0.1), (0, -d, size, 0.1)))]
    shapes = "\n      ".join([visual] + [contact(p) for p in parts] + walls)
    return f"""<?xml version="1.0"?>
<sdf version="1.9">
  <world name="{name}">
    <gravity>0 0 -{gravity}</gravity>
    <physics name="1ms" type="ignored"><max_step_size>0.001</max_step_size><real_time_factor>1.0</real_time_factor></physics>
    <plugin filename="gz-sim-physics-system" name="gz::sim::systems::Physics"/>
    <plugin filename="gz-sim-user-commands-system" name="gz::sim::systems::UserCommands"/>
    <plugin filename="gz-sim-scene-broadcaster-system" name="gz::sim::systems::SceneBroadcaster"/>
    <plugin filename="gz-sim-sensors-system" name="gz::sim::systems::Sensors"><render_engine>ogre2</render_engine></plugin>
    <plugin filename="gz-sim-imu-system" name="gz::sim::systems::Imu"/>
    <scene><ambient>0.45 0.38 0.32 1</ambient><background>0.78 0.66 0.52 1</background><shadows>false</shadows></scene>
    <light type="directional" name="sun"><pose>0 0 10 0 0 0</pose><direction>-0.6 0.35 -0.55</direction><diffuse>0.95 0.88 0.80 1</diffuse><cast_shadows>false</cast_shadows></light>
    <model name="terrain"><static>true</static><link name="ground">
      {shapes}
    </link></model>
  </world>
</sdf>
"""


def free_way(t, yaw, far=5, wide=1.3):
    """How far only safe ground, a bit wider than the rover, lies ahead of the start."""
    along, across = np.arange(0, far, t.res)[:, None], np.linspace(-0.5, 0.5, 9) * wide * t.settings.rover_width
    c, s = np.cos(yaw), np.sin(yaw)
    x, y = (((a + b) / t.res).round().astype(int) for a, b in ((t.task.start[0], along * c - across * s), (t.task.start[1], along * s + across * c)))
    n = len(t.z)
    inside = (x >= 0) & (y >= 0) & (x < n) & (y < n)
    free = (inside & (t.found.classes[y.clip(0, n - 1), x.clip(0, n - 1)] == SAFE)).all(1)
    return far if free.all() else float(along[np.argmin(free), 0])


def spawn(t):
    """The own start pose or a safe spot for a rover next to the centre."""
    if own := t.settings.pose("start"):
        return dict(x=own[0], y=own[1], z=round(float(height(t, own[0] + t.size / 2, own[1] + t.size / 2)), 3), yaw=round(math.radians(own[2] or 0), 3))
    i, j = safe_spot(t.found, t.res, t.settings)
    return dict(x=round(j * t.res - t.size / 2, 3), y=round(i * t.res - t.size / 2, 3), z=round(float(t.z[i, j]), 3), yaw=0.0)


def task_dict(t):
    if t.task is None:
        return None
    half = t.size / 2
    place = lambda p: dict(x=round(p[0] - half, 3), y=round(p[1] - half, 3), z=round(float(height(t, *p)), 3))
    a, b = np.array(t.task.start), np.array(t.task.goal)
    # look where the way is free, of several such directions the one closest to the goal
    turns = np.radians(np.arange(0, 180, 10))[:, None] * [1, -1]
    yaw = max(np.arctan2(*(b - a)[::-1]) + turns.ravel(), key=lambda w: round(free_way(t, w), 1))
    own, end = (t.settings.pose(name) for name in ("start", "goal"))
    if own and own[2] is not None:
        yaw = math.radians(own[2])
    turn = {} if not end or end[2] is None else dict(yaw=round(math.radians(end[2]), 3))
    return dict(start=place(a) | dict(yaw=round(float(np.arctan2(np.sin(yaw), np.cos(yaw))), 3)), goal=place(b) | turn,
                safe_path_m=None if t.task.length is None else round(float(t.task.length), 2), straight_line_m=round(float(t.task.direct), 2),
                straight_line_blocked=t.task.direct_blocked,
                path=[[round(float(v), 2) for v in (p[0] - half, p[1] - half, height(t, *p))] for p in t.task.path])


def height(t, x, y):
    return map_coordinates(t.z, [[y / t.res], [x / t.res]], order=1, mode="nearest")[0]


def summary(t):
    c, k, o = t.found.classes, t.found.kinds, t.origin
    return dict(
        safe=round(float(np.mean(c == 0)), 4), risky=round(float(np.mean(c == 1)), 4), impassable=round(float(np.mean(c == 2)), 4),
        kinds={name: round(float(np.mean(k == i)), 4) for i, name in enumerate(KINDS) if i},
        measured=round(float(np.mean(o == MEASURED)), 4), interpolated=round(float(np.mean(o == INTERPOLATED)), 4),
        modelled=round(float(np.mean(o == MODELLED)), 4))


def report(t):
    """Everything needed to repeat and to cite this terrain."""
    used = {f.source for f in FIELDS.values() if f.source != ASSUMPTION} | {"golombek2003", "ruesch2019", "warner2020", "hirise"}
    used |= set(t.info.get("extra_sources", []))
    return dict(info=t.info, settings=t.settings.as_dict(), result=summary(t), spawn=spawn(t), task=task_dict(t),
                assumptions=[k for k, f in FIELDS.items() if f.source == ASSUMPTION],
                sources={k: SOURCES[k] for k in sorted(used)})


def report_text(r):
    s, i, res = r["settings"], r["info"], r["result"]
    pct = lambda v: f"{100 * v:.1f} %"
    lines = [f"# Mars terrain, seed {s['seed']}", "", f"Source: {i['source']} ({i.get('place', i['region'])}), program version {i['version']}",
             f"Size {s['size']} m, scale 1:{s['scale']:g}, grid {s['res'] * 100:g} cm", "",
             "## Measured or modelled", f"- measured: {pct(res['measured'])}{' (shape from about 4 m on Mars, everything smaller is modelled)' if res['measured'] else ''}", f"- interpolated: {pct(res['interpolated'])}", f"- modelled: {pct(res['modelled'])}", "",
             "## Truth map", f"- safe {pct(res['safe'])}, risky {pct(res['risky'])}, impassable {pct(res['impassable'])}"]
    lines += [f"- {k}: {pct(v)}" for k, v in res["kinds"].items()]
    if r["task"]:
        lines += ["", "## Task", f"- safe path {r['task']['safe_path_m'] or 'none,'}{' m,' if r['task']['safe_path_m'] else ''} straight line {r['task']['straight_line_m']} m"]
    lines += [f"- rejected before this one: {len(i['rejected'])}"] if i.get("rejected") else []
    lines += ["", "## Settings", *(f"- {k} = {v}{'  (assumption)' if k in r['assumptions'] else ''}" for k, v in s.items())]
    lines += ["", "## Sources", *(f"- {v}" for v in r["sources"].values()), ""]
    return "\n".join(lines)


def surface_parts(t, v, f, uv, rv, rf):
    parts = [dict(name="ground", vertices=v, faces=f, uv=uv, texture=t.colours[::-1])]
    if len(rf):
        parts.append(dict(name="rocks", vertices=rv, faces=rf, colour=look.STONE_LINEAR, flat=True))
    return parts


def export(t, folder, world_name="mars", gravity=EARTH, support_grid=0.4, light=False, obj=False, nodes=MAX_NODES):
    """Writes all files. light=True leaves out pictures and tables, for large batches. obj=True adds a text mesh (slow)."""
    out = Path(folder)
    (out / "meshes").mkdir(parents=True, exist_ok=True)
    v, f, uv, soft, error = ground_mesh(t, nodes)
    rv, rf = rock_mesh(t)
    parts = {"firm": (v, f[~soft]), "soft": (v, f[soft]), "rocks": (rv, rf)}
    parts = {k: p for k, p in parts.items() if len(p[1])}
    for old in (out / "meshes").glob("*.stl"):
        old.unlink()
    for name, (vs, fs) in parts.items():
        write_stl(out / "meshes" / f"{name}.stl", vs, fs)
    surface = surface_parts(t, v, f, uv, rv, rf)
    write_glb(out / "meshes" / "terrain.glb", surface)
    if obj:
        Image.fromarray(surface[0]["texture"]).save(out / "meshes" / "colour.png")
        write_obj(out / "meshes" / "ground.obj", v, f, uv, "colour.png")
    (out / "world.sdf").write_text(world_sdf(parts, world_name, gravity, t.size, t.settings.friction, t.settings.friction_soft))

    t.info["mesh_error_p99_m"] = round(error, 4)
    np.savez_compressed(out / "truth.npz", height=t.z, material=t.material, slope=t.found.slope, step=t.found.step,
                        classes=t.found.classes, kinds=t.found.kinds, origin=t.origin, soft=t.soft, res=t.res)
    span = float(np.ptp(t.z)) or 1.0
    Image.fromarray(np.round((t.z[::-1] - t.z.min()) / span * 65535).astype(np.uint16)).save(out / "height.png")
    r = report(t)
    r["heightmap"] = dict(file="height.png", metres_per_65535=round(span, 4), size_m=t.size, first_row="north (largest y)")
    (out / "report.json").write_text(json.dumps(r, indent=1))
    (out / "report.md").write_text(report_text(r))
    if not light:
        save_pictures(t, out)
        save_supports(t, out / "supports.csv", support_grid)
    np.savetxt(out / "rocks.csv", [[q.x - t.size / 2, q.y - t.size / 2, q.d, np.ptp(q.vertices[:, 2])] for q in t.rocks] or np.empty((0, 4)),
               "%.3f", ",", header="x_m,y_m,diameter_m,height_m", comments="")
    return r


CLASS_COLOURS = np.array([[86, 150, 96], [226, 178, 70], [196, 70, 60]], np.uint8)


def class_picture(t):
    shade = 0.45 + 0.55 * look.hillshade(t.z, t.res)[..., None]
    return (CLASS_COLOURS[t.found.classes] * shade).astype(np.uint8)


def save_pictures(t, out):
    shade = look.hillshade(t.z, t.res)[..., None]
    Image.fromarray((t.colours * (0.25 + 0.95 * shade)).clip(0, 255).astype(np.uint8)[::-1]).save(out / "view.png")
    Image.fromarray(class_picture(t)[::-1]).save(out / "classes.png")


def save_supports(t, path, grid):
    """Heights for building the terrain on a grid of posts."""
    k = np.arange(0, t.size + 1e-9, grid)
    with open(path, "w") as f:
        f.write("x_m,y_m,height_mm\n")
        for y in k:
            for x in k:
                f.write(f"{x:.2f},{y:.2f},{1000 * height(t, x, y):.0f}\n")
