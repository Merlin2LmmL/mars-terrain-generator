"""Perspective picture of an exported terrain with Blender.

blender -b -P scripts/render.py -- <terrain folder> <picture.png> [rover|high] [width] [samples]
"""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1:]
folder, picture, view = Path(args[0]), args[1], (args[2:] or ["rover"])[0]
width, samples = int((args[3:] or [1280])[0]), int((args[4:] or [48])[0])
report = json.loads((folder / "report.json").read_text())
size = report["settings"]["size"]

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=str(folder / "meshes/terrain.glb"))
for o in list(bpy.context.selected_objects):
    n, l = o.active_material.node_tree.nodes, o.active_material.node_tree.links
    n["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.1
    if o.name.startswith("rocks"):
        noise, ramp = n.new("ShaderNodeTexNoise"), n.new("ShaderNodeValToRGB")
        noise.inputs["Scale"].default_value = 9
        noise.inputs["Detail"].default_value = 8
        ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (0.07, 0.045, 0.03, 1), (0.26, 0.16, 0.09, 1)
        l.new(noise.outputs["Fac"], ramp.inputs["Fac"])
        l.new(ramp.outputs["Color"], n["Principled BSDF"].inputs["Base Color"])

world = bpy.data.worlds.new("sky")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.66, 0.53, 0.38, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.75
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy, sun.data.angle, sun.data.color = 3.6, 0.01, (1, 0.94, 0.86)
sun.rotation_euler = (math.radians(58), 0, math.radians(125))
scene.collection.objects.link(sun)

camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
scene.collection.objects.link(camera)
scene.camera = camera
task = report["task"]
if view == "rover" and task:
    a, b = task["start"], task["goal"]
    eye, target = Vector((a["x"], a["y"], a["z"] + 0.55)), Vector((b["x"], b["y"], b["z"] + 0.1))
    eye -= (target - eye).normalized() * 0.4
    target = eye + (target - eye).normalized() * 6 + Vector((0, 0, -1.1))
    camera.data.lens = 24
else:
    eye, target = Vector((-0.55 * size, -0.62 * size, 0.36 * size)), Vector((0.02 * size, 0.02 * size, 0))
    camera.data.lens = 34
camera.location = eye
camera.rotation_euler = (target - eye).to_track_quat("-Z", "Y").to_euler()
camera.data.clip_start = 0.02

scene.render.engine = "CYCLES"
scene.cycles.samples = samples
scene.cycles.use_denoising = False
scene.view_settings.view_transform = "Standard"
scene.render.resolution_x, scene.render.resolution_y = width, width * 9 // 16
scene.render.filepath = str(Path(picture).resolve())
bpy.ops.render.render(write_still=True)
