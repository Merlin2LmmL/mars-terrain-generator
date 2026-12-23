# Mars Terrain Generator

Mars-like terrain for testing rover navigation and SLAM in simulation. Every terrain comes with a **truth map**: which spots
a given rover can cross, which are risky, which are impassable, and why. Each one also comes with a start, a goal and a known safe path.

**[Try it in your browser](https://merlin2lmml.github.io/mars-terrain-generator/)**, no installation needed. The same seed gives the same terrain there as on your computer.

![Rover view of a generated terrain](docs/images/rover.jpg)

| Colours | Truth map |
|---|---|
| ![Terrain from above](docs/images/view.jpg) | ![Truth map](docs/images/classes.jpg) |

*Green: safe. Yellow: risky. Red: impassable. The white line in the web view is the shortest safe path, computed from the whole map. The rover does not know it, it is the yardstick for its own route.*

## What makes it realistic

- **Large shape:** roughness and tilt are measured on real windows of HiRISE elevation models (Jezero and Gale crater), and each terrain
  draws its own values from them. Models left out of the fitting serve as a test: [Jezero](docs/validation_jezero.md), [Gale](docs/validation_gale.md).
- **Rocks:** sizes follow the exponential law of Golombek & Rapp (1997). The default share of the area, 7 %, is the value Ruesch et al. (2021) found for Oxia Planum.
- **Craters, ripples, bedrock:** shapes and sizes follow published measurements where these exist.
- **Honest about gaps:** every setting has a source or is marked as an assumption, in the program and in the report of each terrain.

All laws are computed at Mars size. The result is then scaled down, by default 1:5, which matches a small rover with 11 cm wheels to Perseverance.

## Install

```
git clone https://github.com/Merlin2LmmL/mars-terrain-generator
cd mars-terrain-generator
python3 -m venv .venv && .venv/bin/pip install -e .
```

## Use

```
.venv/bin/mars-terrain ui
```

opens a view in the browser (English and German). Five sliders cover most needs, everything else is under "More settings".

![Web view](docs/images/ui.jpg)

### Real places

Under "Real place" you choose a spot on a map of Mars, or take a random one. There are 1262 areas with a HiRISE elevation model.
Shapes from about 4 m on Mars are measured and stay as they are. Everything smaller (rocks, ripples, cracks) is modelled, so single rocks are not where they are on Mars.
The report and `truth.npz` say for each point which of the two it is.

![Map with the river delta in Jezero](docs/images/map.jpg)

### Test drive

"Test drive" puts a simple rover at the start. Drive with W A S D, the arrow keys or a gamepad. It stops at steps that are too high for your rover,
slides on slopes that are too steep and slips in soft sand. This is for looking at a terrain and its truth map. For measurements use a physics simulation.

The small picture shows what a LiDAR mounted upside down (field of view -52° to 7°) has mapped so far. L switches between this inset, the point cloud alone and
the terrain alone.

![Test drive](docs/images/drive.jpg)

Without the browser:

```
.venv/bin/mars-terrain generate --seed 1 --out my_terrain
.venv/bin/mars-terrain generate --preset crater --size 20 --rocks 0.1 --out crater
.venv/bin/mars-terrain generate --place DTEEC_002387_1985_003798_1985_A01,77.405,18.49 --out jezero_delta
.venv/bin/mars-terrain batch --count 1000 --out runs
```

The same seed and settings always give the same terrain. `mars-terrain generate --help` lists all settings.
Presets: `mixed`, `plain`, `slabs`, `dunes`, `crater`, `boulders`.

## What you get

| File | Content |
|---|---|
| `world.sdf` | world for Gazebo Sim, tested with Gazebo Harmonic |
| `meshes/terrain.glb` | textured surface as glTF, tested with Gazebo and Blender, readable by most 3D programs and engines |
| `meshes/*.stl` | collision meshes: firm ground, soft sand, rocks |
| `height.png` | 16-bit height map, scale in `report.json` |
| `truth.npz` | height, slope, step height, class, kind of hazard, material, measured or modelled |
| `rocks.csv` | position and size of every separate rock |
| `supports.csv` | heights on a 40 cm grid, for building the terrain for real |
| `report.json`, `report.md` | all settings, sources, assumptions, task and path |

### Drive in Gazebo

`gz sim my_terrain/world.sdf` opens the world. Spawn your robot at `task.start` from `report.json`, for example with `ros2 run ros_gz_sim create`.
[examples/luemmelbot.launch.py](examples/luemmelbot.launch.py) shows how to put a terrain into an existing ROS 2 launch file.

If it runs slowly, look at the cameras first: on a laptop with integrated graphics, two wide-angle cameras cost far more than the terrain.
Shadows are off for the same reason. Invisible walls keep the robot from driving over the edge.

`python scripts/check_gazebo.py my_terrain` loads a terrain in Gazebo and compares a LiDAR scan with the truth map.

## How accurate is it

| Part | Status |
|---|---|
| Hills and slopes from 4 m on Mars | tested against real windows that were not used for fitting |
| Single hills and hollows | too even: real terrain more often has one that stands out (see skewness in the tests) |
| Number and size of rocks | published law, not measured again here |
| Rock shape, ledges, ripple height | plausible, mostly assumptions, not yet compared with data from the ground |
| Hazard classes | follow exactly from the terrain and the rover limits you set |

Generated terrains are typical for Mars, but they are not real places. At a real place the large shape is measured and the small shapes are typical.

## Limits

- "Safe" and "impassable" follow from step height, slope and soft sand for the rover size you enter. They are computed, not driven.
- HiRISE shows no detail below about 4 m. Smaller shapes are modelled, not measured.
- Soft sand is a surface with low friction. Wheels do not sink in.
- Colours are for the eye only.

## Cite

See [CITATION.cff](CITATION.cff), or use "Cite this repository" on GitHub. Please also cite the sources named in the report of your terrain.

Data: HiRISE elevation models by NASA/JPL/University of Arizona/USGS, [doi:10.5066/P9VQTS7V](https://doi.org/10.5066/P9VQTS7V). Map: NASA/JPL Mars Trek.
Code: MIT. The web view contains three.js (MIT) and Leaflet (BSD-2-Clause).
