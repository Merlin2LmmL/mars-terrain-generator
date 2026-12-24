# Mars Terrain Generator

Generates Mars-like terrain for rover simulation. Every terrain contains a traversability map for a given rover, on request also a start, a goal and a safe path between them.

Web version: https://merlin2lmml.github.io/mars-terrain-generator/

![Web interface](docs/images/ui.jpg)

![Choosing a place on Mars](docs/images/globe.jpg)

![Victoria crater](docs/images/landscape.jpg)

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
.venv/bin/mars-terrain generate --place global,-69.5,-13.2 --out valles
.venv/bin/mars-terrain generate --seed 9 --start=-8,-7,40 --goal 10,0 --out own_task
.venv/bin/mars-terrain batch --count 1000 --task --out runs
```

`ui` opens the web interface locally. Real places are chosen there on a globe or a flat map that shows images, elevation, slope, rock abundance, thermal inertia, dust cover index and albedo. Presets are `mixed`, `plain`, `slabs`, `dunes`, `crater` and `boulders`.
`--task` adds start, goal and safe path. Terrains without a safe path or with a free straight line are then rejected and the next variant of the seed is used.
`--start` and `--goal` take own poses instead: x and y in metres from the centre of the terrain and, optionally, the heading in degrees. `--east` and `--north` move the terrain on its surface.
All options with ranges, defaults and sources are listed in [docs/parameters.md](docs/parameters.md).
The same version, seed and options produce the same terrain. The address of the web version contains them and can be shared as a link.

### Landscape

*Landscape* shows the land around the terrain. *Move* puts the terrain at another place of this land, *Start* and *Goal* set the poses: press at the position and drag towards the heading.

| Key | Function |
|---|---|
| W, A, S, D | move the camera |
| Q, E | down, up |
| Shift | faster |
| Esc | leave the tool |

### Python

```python
from marsterrain import export, terrain
from marsterrain.params import Settings

t = terrain.generate(Settings(seed=1, size=20, task=True))
print(t.z.shape, t.res)              # heights in model metres, row = y, column = x
print((t.found.classes == 0).mean()) # share of safe ground
export.export(t, "my_terrain")
```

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
| `report.json`, `report.md` | options, sources, assumptions, a safe spawn point, start, goal and path |

## Method

[docs/method.md](docs/method.md) describes the model, the data, the validation and the limits.
[docs/oberflaeche.md](docs/oberflaeche.md) (German) lists every property of the surface with its value, its origin and how well it matches Mars.

Terrain is computed at Mars scale and then reduced, by default 1:5. The surface is a function of position, so it continues beyond the exported area and can be drawn from single rocks up to a whole volcano.

| Source | Coverage | Measured | Modelled |
|---|---|---|---|
| Generated | | roughness spectrum and slope of HiRISE windows from Jezero and Gale | everything |
| HiRISE elevation models | 1262 areas | shape above about 4 m | smaller features, position of rocks |
| `global`, MOLA and HRSC (200 m grid) | whole planet | elevation and slope | everything else, roughness chosen to match the slope |

The relief was compared with HiRISE windows that were not used for fitting: [Jezero](docs/validation_jezero.md), [Gale](docs/validation_gale.md).
Below 4 m only the rock heights and the ripple slopes were compared with published measurements: rocks rise less above the ground and ripples are flatter than on Mars.

Traversability follows from step height, slope and soft sand for the configured rover. Soft sand is modelled as low friction without sinkage.

## Test drive

![Test drive](docs/images/drive.jpg)

The drive is not limited to the exported area. New ground is computed on the way, at real places from the elevation models.

The web interface contains a six-wheeled rover (1:5) with spring suspension, simulated at 480 Hz, and a LiDAR with a field of view of -52° to 7°.
Sizes and masses are taken from the Gazebo model, the spring rate from the dampers of the real robot (80 g/mm). Damping, motor torque and friction are assumptions.

| Key | Function |
|---|---|
| W, A, S, D or arrow keys | drive |
| Shift | faster |
| C | camera |
| L | LiDAR view |
| R | set upright |
| Esc | exit |

## Gazebo and ROS 2

`gz sim my_terrain/world.sdf` opens the world. The start pose is `task.start` in `report.json`, without a task `spawn`.
[examples/luemmelbot.launch.py](examples/luemmelbot.launch.py) loads a terrain together with a robot, 3D SLAM (RTAB-Map) and RViz.
`python scripts/check_gazebo.py my_terrain` compares a simulated LiDAR scan with the truth map.

## Citation

See [CITATION.cff](CITATION.cff). Sources of the individual parameters are listed in the report of each terrain.

HiRISE elevation models: NASA/JPL/University of Arizona/USGS, [doi:10.5066/P9VQTS7V](https://doi.org/10.5066/P9VQTS7V). Global elevation model: [Fergason et al. (2018)](https://astrogeology.usgs.gov/search/map/mars_mgs_mola_mex_hrsc_blended_dem_global_200m). 

| Map | Source |
|---|---|
| Elevation, slope | MOLA, [Smith et al. (2001)](https://doi.org/10.1029/2000JE001364) |
| Rock abundance | TES, [Nowicki and Christensen (2007)](https://doi.org/10.1029/2006JE002798) |
| Thermal inertia, albedo | TES, [Christensen et al. (2001)](https://doi.org/10.1029/2000JE001370) |
| Dust cover index | TES, [Ruff and Christensen (2002)](https://doi.org/10.1029/2001JE001580) |
| Images | Viking: NASA/JPL Mars Trek. THEMIS, shaded relief: NASA/JPL/ASU, USGS |
| Names | [Gazetteer of Planetary Nomenclature](https://planetarynames.wr.usgs.gov), IAU and USGS |

The numeric maps were obtained from the [Mars Space Flight Facility](https://www.mars.asu.edu/data/), Arizona State University.

## License

MIT. Includes three.js (MIT) and Leaflet (BSD-2-Clause). The rover model `web/lib/rover.bin` is derived from the LümmelBot CAD of DBG-Robots (GPL-2.0).