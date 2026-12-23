# Mars Terrain Generator

Generates Mars-like terrain for rover simulation. Every terrain contains a traversability map for a given rover, a start, a goal and a safe path between them.

Web version: https://merlin2lmml.github.io/mars-terrain-generator/

![Web interface](docs/images/ui.jpg)

## Installation

Python 3.10 or newer.

```
git clone https://github.com/Merlin2LmmL/mars-terrain-generator
cd mars-terrain-generator
python3 -m venv .venv && .venv/bin/pip install -e .
```

## Usage

```
.venv/bin/mars-terrain ui
.venv/bin/mars-terrain generate --seed 1 --out my_terrain
.venv/bin/mars-terrain generate --preset crater --size 20 --rocks 0.1 --out crater
.venv/bin/mars-terrain generate --place DTEEC_002387_1985_003798_1985_A01,77.405,18.49 --out jezero_delta
.venv/bin/mars-terrain batch --count 1000 --out runs
```

`ui` opens the web interface locally. Presets are `mixed`, `plain`, `slabs`, `dunes`, `crater` and `boulders`.
All options with ranges, defaults and sources are listed in [docs/parameters.md](docs/parameters.md).
The same version, seed and options produce the same terrain.

## Output

| File | Content |
|---|---|
| `world.sdf` | world for Gazebo Sim (tested with Harmonic) |
| `meshes/terrain.glb` | textured surface, glTF |
| `meshes/*.stl` | collision meshes for firm ground, soft sand and rocks |
| `height.png` | 16-bit height map, scale in `report.json` |
| `truth.npz` | height, slope, step height, class, hazard type, material, origin (measured, interpolated or modelled) |
| `rocks.csv` | position and size of the rocks |
| `supports.csv` | heights on a 40 cm grid |
| `report.json`, `report.md` | options, sources, assumptions, start, goal and path |

## Method

Terrain is computed at Mars scale and then reduced, by default 1:5. At this scale the wheels of Perseverance (52.5 cm) correspond to wheels of about 11 cm.

| Component | Basis |
|---|---|
| Relief above 4 m | roughness spectrum and slope of HiRISE elevation models from Jezero and Gale |
| Rock sizes | exponential distribution after Golombek and Rapp (1997), 7 % area by default after Ruesch et al. (2021) |
| Craters, ripples | published depth, diameter and wavelength ranges |
| Rock shape, ledges, ripple height, sand cover | assumptions |

The relief was compared with HiRISE windows that were not used for fitting: [Jezero](docs/validation_jezero.md), [Gale](docs/validation_gale.md).
Rocks, ledges and ripples have not been compared with surface data yet.

At real places (1262 HiRISE models) the shape above about 4 m is measured. Smaller features are modelled and do not match the actual position of rocks.

Traversability follows from step height, slope and soft sand for the configured rover. Soft sand is modelled as low friction without sinkage.

## Test drive

![Test drive](docs/images/drive.jpg)

The web interface contains a six-wheeled rover (1:5) with spring suspension, simulated at 480 Hz, and a LiDAR with a field of view of -52° to 7°.
Suspension and masses are taken from the Gazebo model. Motor torque and friction are assumptions.

| Key | Function |
|---|---|
| W, A, S, D or arrow keys | drive |
| Shift | faster |
| C | camera |
| L | LiDAR view |
| R | set upright |
| Esc | exit |

## Gazebo and ROS 2

`gz sim my_terrain/world.sdf` opens the world. The start pose is `task.start` in `report.json`.
[examples/luemmelbot.launch.py](examples/luemmelbot.launch.py) loads a terrain together with a robot, 3D SLAM (RTAB-Map) and RViz.
`python scripts/check_gazebo.py my_terrain` compares a simulated LiDAR scan with the truth map.

## Citation

See [CITATION.cff](CITATION.cff). Sources of the individual parameters are listed in the report of each terrain.

HiRISE elevation models: NASA/JPL/University of Arizona/USGS, [doi:10.5066/P9VQTS7V](https://doi.org/10.5066/P9VQTS7V). Map: NASA/JPL Mars Trek.

## License

MIT. Includes three.js (MIT) and Leaflet (BSD-2-Clause).
