"""Drives the LümmelBot (package luemmelbot_sim) on an exported terrain.

ros2 launch examples/luemmelbot.launch.py                              newest folder in ~/mars-terrains
ros2 launch examples/luemmelbot.launch.py terrain:=<folder> slam:=false
ros2 launch examples/luemmelbot.launch.py cameras:=true                with both cameras, clearly slower
All arguments of luemmelbot_sim's sim.launch.py work here too.

RViz follows the rover and shows the 3D map while it grows. Drive with: ros2 run teleop_twist_keyboard teleop_twist_keyboard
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


HERE = Path(__file__).resolve().parent


def argument(name):
    return next((a.split(':=', 1)[1] for a in sys.argv if a.startswith(name + ':=')), None)


def chosen_terrain():
    if argument('terrain'):
        return Path(argument('terrain')).expanduser().resolve()
    exports = sorted(Path('~/mars-terrains').expanduser().glob('*/world.sdf'), key=lambda p: p.stat().st_mtime)
    if not exports:
        raise SystemExit('no terrain in ~/mars-terrains, export one first or pass terrain:=<folder>')
    return exports[-1].parent


# RTAB-Map with all six degrees of freedom. The settings in luemmelbot_sim are made for flat floors with walls.
SCAN = dict(use_sim_time=True, frame_id='base_link', subscribe_scan_cloud=True, wait_for_transform=0.3, scan_cloud_max_points=0, scan_range_min=0.5)
REGISTRATION = {'Reg/Strategy': '1', 'Reg/Force3DoF': 'false', 'Icp/PointToPlane': 'true', 'Icp/PointToPlaneK': '20', 'Icp/VoxelSize': '0.1',
                'Icp/Epsilon': '0.001', 'Icp/OutlierRatio': '0.7'}
ODOMETRY = {**SCAN, **REGISTRATION, 'odom_frame_id': 'odom', 'guess_frame_id': 'wheel_odom', 'wait_imu_to_init': True, 'expected_update_rate': 20.0,
            'Icp/Iterations': '10', 'Icp/MaxTranslation': '0.5', 'Icp/MaxCorrespondenceDistance': '0.5', 'Icp/CorrespondenceRatio': '0.1',
            'Odom/ScanKeyFrameThr': '0.6', 'OdomF2M/ScanSubtractRadius': '0.1', 'OdomF2M/ScanMaxSize': '8000', 'OdomF2M/BundleAdjustment': 'false'}
MAPPING = {**SCAN, **REGISTRATION, 'subscribe_depth': False, 'subscribe_rgb': False, 'subscribe_odom_info': True, 'approx_sync': True,
           'Icp/Iterations': '10', 'Icp/MaxTranslation': '2', 'Icp/MaxCorrespondenceDistance': '0.5', 'Icp/CorrespondenceRatio': '0.2',
           'RGBD/ProximityBySpace': 'true', 'RGBD/ProximityMaxGraphDepth': '0', 'RGBD/ProximityPathMaxNeighbors': '1',
           'RGBD/AngularUpdate': '0.1', 'RGBD/LinearUpdate': '0.2', 'Mem/NotLinkedNodesKept': 'false', 'Mem/STMSize': '30', 'Mem/LaserScanNormalK': '20',
           'Optimizer/GravitySigma': '0.3', 'RGBD/CreateOccupancyGrid': 'true', 'Grid/Sensor': '0', 'Grid/3D': 'true', 'Grid/CellSize': '0.05',
           'Grid/RangeMin': '0.5', 'Grid/RangeMax': '12', 'Grid/NormalsSegmentation': 'false', 'Grid/MaxGroundHeight': '0', 'Grid/RayTracing': 'false',
           'cloud_output_voxelized': True}


# Motion guess for the scan matcher: speed from the wheels, turning and tilt from the IMU. Wheels alone are far off when the rover turns
# on the spot, because all six slip sideways.
GUESS = dict(use_sim_time=True, frequency=50.0, two_d_mode=False, publish_tf=True, world_frame='wheel_odom', odom_frame='wheel_odom',
             base_link_frame='base_link', odom0='/odom', odom0_config=[False] * 6 + [True] * 3 + [False] * 6,
             imu0='/imu', imu0_config=[False] * 3 + [True, True, False] + [False] * 3 + [True] * 3 + [False] * 3, imu0_queue_size=20)


def bridge(share, lidar, keep):
    """The bridge of luemmelbot_sim with some of its topics."""
    topics = yaml.safe_load((share / 'config' / f'bridge_{lidar}.yaml').read_text())
    config = Path(tempfile.mkdtemp(prefix='mars_terrain_')) / 'bridge.yaml'
    config.write_text(yaml.safe_dump([t for t in topics if keep(t)]))
    return Node(package='ros_gz_bridge', executable='parameter_bridge', output='screen', parameters=[dict(config_file=str(config))])


def for_mars(setup, share, cameras):
    """Swaps the flat-floor SLAM for one in 3D and opens RViz with a view that follows the rover."""
    def changed(context):
        lidar, slam, rviz = (context.launch_configurations[k] for k in ('lidar', 'slam', 'rviz'))
        actions = setup(context)
        if lidar != 'mid360s':
            return actions
        ours = ['parameter_bridge', 'wall_scan.py', 'icp_odometry', 'rtabmap', 'rviz2'] + ([] if cameras else ['cam_compress.py'])
        actions = [a for a in actions if not (isinstance(a, Node) and a.node_executable in ours)]
        # Gazebo renders a camera only while somebody listens, so it is enough not to pass the pictures on
        actions.append(bridge(share, lidar, lambda t: t['ros_topic_name'] != '/tf' and (cameras or 'cam' not in t['gz_topic_name'])))
        actions.append(Node(package='robot_localization', executable='ekf_node', name='motion_guess', parameters=[GUESS]))
        if slam.lower() == 'true':
            topics = [('scan_cloud', '/lidar/points'), ('imu', '/imu'), ('odom', '/icp_odom'), ('odom_info', '/icp_odom_info')]
            actions += [Node(package='rtabmap_odom', executable='icp_odometry', output='screen', parameters=[ODOMETRY], remappings=topics),
                        Node(package='rtabmap_slam', executable='rtabmap', output='screen', arguments=['-d'], parameters=[MAPPING], remappings=topics)]
        if rviz.lower() == 'true':
            actions.append(Node(package='rviz2', executable='rviz2', arguments=['-d', str(HERE / 'mars.rviz')], parameters=[dict(use_sim_time=True)]))
        return actions
    return changed


def start_pose(report):
    return (report['task'] or {}).get('start') or report.get('spawn') or dict(x=0.0, y=0.0, z=0.5, yaw=0.0)


def generate_launch_description():
    folder = chosen_terrain()
    start = start_pose(json.loads((folder / 'report.json').read_text()))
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
    sim.setup = for_mars(sim.setup, share, (argument('cameras') or 'false').lower() == 'true')
    return sim.generate_launch_description()
