# Parameters

Lengths of natural features are in metres on Mars, sizes of the terrain and the rover in metres of the model.

## Terrain

| Option | Name | Range | Default | Unit | Description | Source |
|---|---|---|---|---|---|---|
| `size` | Size | 3 to 200 | 30 | m | Edge length of the model terrain. | assumption |
| `rocks` | Rocks | 0 to 0.3 | 0.07 | 1 | Area share covered by rocks and rock edges (k*). | [1] |
| `relief` | Relief | 0 to 3 | 1 | × | 1 = height differences as in the real reference. | [2] |
| `sand` | Sand | 0 to 0.9 | 0.35 | 1 | Share of the area covered by sand. | assumption |
| `hazards` | Hazards | 0 to 1 | 0.5 | 1 | Height and frequency of ledges and soft sand. | assumption |

## Rocks

| Option | Name | Range | Default | Unit | Description | Source |
|---|---|---|---|---|---|---|
| `rock_min` | Smallest rock | 0.1 to 1 | 0.2 | m | Smaller rocks are only shown as colour. | assumption |
| `rock_max` | Largest rock | 0.5 to 6 | 3 | m | Upper end of the size distribution. | [3] |
| `angular` | Angularity | 0 to 1 | 0.7 | 1 | 0 = rounded, 1 = sharp-edged. | assumption |
| `burial` | Burial | 0 to 0.8 | 0.35 | 1 | Mean share of the rock height below ground. | assumption |
| `clustering` | Clustering | 0 to 1 | 0.6 | 1 | How strongly rocks gather at ledges and crater rims. | [4] |

## Craters

| Option | Name | Range | Default | Unit | Description | Source |
|---|---|---|---|---|---|---|
| `craters` | Craters | 0 to 6 | 1 | /ha | Craters above 5 m diameter per hectare on Mars. | assumption |
| `big_crater` | Large crater | 0 to 200 | 0 | m | Diameter of one extra crater whose rim crosses the terrain. 0 = none. | assumption |
| `crater_wear` | Degradation | 0 to 1 | 0.75 | 1 | 0 = fresh (depth 0.2 × diameter), 1 = almost levelled. | [5] |

## Sand

| Option | Name | Range | Default | Unit | Description | Source |
|---|---|---|---|---|---|---|
| `wind` | Wind direction | 0 to 360 | 60 | ° | Direction the wind blows towards. | assumption |
| `ripple_length` | Ripple spacing | 0.8 to 15 | 2.6 | m | Crest spacing. None exist on Mars between 0.2 and 0.8 m. | [6] |
| `ripple_height` | Ripple height | 0 to 0.15 | 0.06 | 1 | Height divided by spacing. | assumption |
| `soft` | Soft sand | 0 to 1 | 0.3 | 1 | Share of the sand on which wheels slip. | assumption |

## Bedrock

| Option | Name | Range | Default | Unit | Description | Source |
|---|---|---|---|---|---|---|
| `bedrock` | Exposed bedrock | 0 to 0.8 | 0.3 | 1 | Share of the sand-free area with rock slabs. | assumption |
| `slab_size` | Slab size | 0.4 to 4 | 1.3 | m | Mean spacing of the cracks. | assumption |
| `ledge` | Ledge height | 0 to 4 | 1.5 | m | Thickness of the rock layers on Mars. | assumption |

## Rover

| Option | Name | Range | Default | Unit | Description | Source |
|---|---|---|---|---|---|---|
| `step_limit` | Highest step | 0.01 to 0.5 | 0.06 | m | Higher steps count as impassable. | assumption |
| `slope_limit` | Steepest slope | 5 to 45 | 20 | ° | Steeper slopes count as impassable. | assumption |
| `rover_width` | Width | 0.1 to 3 | 0.3 | m | Width across the wheels. | assumption |
| `rover_length` | Length | 0.1 to 3 | 0.4 | m | Length across the wheels. | assumption |
| `wheel` | Wheel diameter | 0.02 to 0.6 | 0.112 | m | Sets the distance over which a step counts. | assumption |

## Task

| Option | Name | Range | Default | Unit | Description | Source |
|---|---|---|---|---|---|---|
| `distance` | Start–goal distance | 0.3 to 0.95 | 0.7 | × | Straight line divided by the terrain size. | assumption |
| `detour_min` | Smallest detour | 1 to 2 | 1.05 | × | Safe path divided by straight line, at least. | assumption |
| `detour_max` | Largest detour | 1.05 to 5 | 2.5 | × | Safe path divided by straight line, at most. | assumption |

## Scale and grid

| Option | Name | Range | Default | Unit | Description | Source |
|---|---|---|---|---|---|---|
| `scale` | Scale 1 : | 1 to 10 | 5 | 1 | 5 matches Perseverance's wheels (52.5 cm) to 11.2 cm. | [7] |
| `res` | Grid spacing | 0.01 to 0.1 | 0.02 | m | Spacing of height points in the model. | assumption |

## Sources

1. Ruesch, O. et al. (2021). Synthetic topography from the decameter to the centimeter scale on Mars for scientific and rover operations of the ESA-Roscosmos ExoMars mission. Planetary and Space Science 205, 105301. https://doi.org/10.1016/j.pss.2021.105301
2. NASA / USGS Released HiRISE Digital Terrain Models. https://doi.org/10.5066/P9VQTS7V (CC0)
3. Golombek, M. & Rapp, D. (1997). Size-frequency distributions of rocks on Mars and Earth analog sites. Journal of Geophysical Research 102(E2), 4117-4129. https://doi.org/10.1029/96JE03319
4. Golombek, M. P. et al. (2021). Rock size-frequency distributions at the InSight landing site, Mars. Earth and Space Science 8. https://doi.org/10.1029/2021EA001959
5. Daubar, I. J. et al. (2014). The morphology of small fresh craters on Mars and the Moon. Journal of Geophysical Research: Planets 119.
6. Lapotre, M. G. A. et al. (2018). Morphologic diversity of Martian ripples. Geophysical Research Letters 45.
7. NASA, Perseverance rover components: wheels, 52.5 cm diameter. https://science.nasa.gov/mission/mars-2020-perseverance/rover-components/
