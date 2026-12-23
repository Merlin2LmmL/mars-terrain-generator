"""Drives the LümmelBot (package luemmelbot_sim) on an exported terrain.

ros2 launch examples/luemmelbot.launch.py                              newest folder in ~/mars-terrains
ros2 launch examples/luemmelbot.launch.py terrain:=<folder> slam:=false
ros2 launch examples/luemmelbot.launch.py cameras:=true                with both cameras, clearly slower
All arguments of luemmelbot_sim's sim.launch.py work here too.
"""
import importlib.util
import json
import re
import sys
import tempfile
from pathlib import Path

import yaml
from ament_index_python.packages import get_package_share_directory
from launch_ros.actions import Node


def argument(name):
    return next((a.split(':=', 1)[1] for a in sys.argv if a.startswith(name + ':=')), None)


def chosen_terrain():
    if argument('terrain'):
        return Path(argument('terrain')).expanduser().resolve()
    exports = sorted(Path('~/mars-terrains').expanduser().glob('*/world.sdf'), key=lambda p: p.stat().st_mtime)
    if not exports:
        raise SystemExit('no terrain in ~/mars-terrains, export one first or pass terrain:=<folder>')
    return exports[-1].parent


def without_cameras(setup, share):
    """Gazebo renders a camera only while somebody listens, so it is enough not to pass the pictures on."""
    def changed(context):
        lidar, fuse = (context.launch_configurations[k] for k in ('lidar', 'fuse'))
        bridge = yaml.safe_load((share / 'config' / f'bridge_{lidar}.yaml').read_text())
        config = Path(tempfile.mkdtemp(prefix='mars_terrain_')) / 'bridge.yaml'
        config.write_text(yaml.safe_dump([b for b in bridge if 'cam' not in b['gz_topic_name']]))
        actions = [a for a in setup(context) if not (isinstance(a, Node) and a.node_executable in ('cam_compress.py', 'parameter_bridge'))]
        remap = [('/tf', '/wheel_tf')] if lidar == 'a1' and fuse.lower() == 'true' else []
        return actions + [Node(package='ros_gz_bridge', executable='parameter_bridge', output='screen',
                               parameters=[dict(config_file=str(config))], remappings=remap)]
    return changed


def generate_launch_description():
    folder = chosen_terrain()
    start = (json.loads((folder / 'report.json').read_text())['task'] or {}).get('start', dict(x=0.0, y=0.0, z=0.5, yaw=0.0))
    # the simulation package expects this world name
    world = folder / 'world_luemmelbot.sdf'
    world.write_text(re.sub(r'<world name="[^"]*">', '<world name="dbg_world">', (folder / 'world.sdf').read_text()))

    share = Path(get_package_share_directory('luemmelbot_sim'))
    path = share / 'launch' / 'sim.launch.py'
    spec = importlib.util.spec_from_file_location('luemmelbot_sim_launch', path)
    sim = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sim)
    sim.BUILT_IN['terrain'] = dict(world=str(world), wheels='sphere',
                                   spawn=dict(x=start['x'], y=start['y'], z=start['z'] + sim.SPAWN_Z + 0.03, roll=0.0, pitch=0.0, yaw=start['yaw']))
    if (argument('cameras') or 'false').lower() != 'true':
        sim.setup = without_cameras(sim.setup, share)
    return sim.generate_launch_description()
