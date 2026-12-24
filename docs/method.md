# Method

The generator describes the Martian surface as a function of position. For a seed, a set of options and, if wanted, a real place, every point has one height, one material and one colour, no matter which part of the surface is computed or how fine the grid is. A terrain for the simulator is a square cut from this surface.

![Olympus Mons at four scales](images/scales.png)

One real place (133.30° W, 17.32° N, rim of the crater Pangboche on Olympus Mons) in four windows of the same surface. The marked square is the previous window. 150 m: rocks, ripples and slabs are modelled on a HiRISE model. 6 km: HiRISE on the left, estimated from the global model on the right. 100 km and 1000 km: global model.

## 1. Scale

All laws are evaluated in metres on Mars. The result is divided by the scale, by default 5. At 1:5 the wheels of Perseverance (52.5 cm) correspond to wheels of 10.5 cm, so a small rover meets obstacles in the same proportion to its size. Time, gravity and soil strength are not scaled.

## 2. Data

| Data set | Grid | Used for |
|---|---|---|
| HiRISE elevation models (USGS, 1262 models) | 0.25 to 2 m | shape above about 4 m at places that they cover |
| HRSC and MOLA blend (USGS) | 200 m | elevation and slope everywhere |
| MOLA | 7.4 km | distant parts of the landscape |
| 720 windows of 256 x 256 m from 18 HiRISE models in Jezero and Gale | 1 m | roughness of generated relief |
| TES rock abundance | 7.4 km | share of rocks proposed in the map |

240 of the 720 windows, taken from 6 separate models, were not used for fitting.

## 3. Large shape

**Generated terrain.** The relief is a sum of smooth random layers. The random numbers of the coarsest layer are 128 m apart, those of each further layer half as far, down to 5 cm. The height of each layer follows from a power spectral density. It is drawn from the spectra of the real windows: their mean plus their three main variations with random weights. Below a wavelength of 5 m, where the HiRISE models are smoothed, the spectrum continues as a power law. A mean slope comes from a real window that is about as rough.

**Place with a HiRISE model.** The measured heights are kept. Waves that a 1 m grid cannot show are added. Their strength continues the power law that the place itself follows between 5 m and 30 m. Gaps are filled from the global model over a transition of 16 m.

**Any other place.** The global model supplies elevation and slope. The relief below its resolution is estimated: in the real windows the roughness increases with the slope, log P = a + b log s. This fit gives the spectrum for the slope at the place, with the scatter of the windows. The result is one possible surface with the right slope and a plausible roughness. It is not a reconstruction of the real ground. This also applies to places that are in shadow in the images, because the elevations are not derived from their brightness.

**Edge of a HiRISE model.** Both elevation models can differ by tens of metres. The difference is determined on a 40 m grid over the whole HiRISE model and continued beyond its edges, where it fades away over 3 km. The estimated ground takes its roughness from the HiRISE model as well: close to it from the bumps up to about 100 m wide near the edge, farther away from their mean over the whole model. Along its outer edge the measured shape changes into the estimated one within 250 m. The terrain at the chosen place always keeps the measured shape.

## 4. Landforms

They are added in this order.

| Step | Model | Basis |
|---|---|---|
| Ledges | hillsides turn into steps as thick as the rock layers, 1 m by default | thickness: Stack et al. (2010), Banham et al. (2018), share of the hillsides: assumption |
| Craters | diameters 3 to 720 m, number above D proportional to D⁻², above 100 m to D⁻³·², depth 0.2 D when fresh and 0.01 D when worn down, rim 0.036 D and 0.014 D | number: Golombek et al. (2020), shape: Warner et al. (2020), Watters et al. (2015) |
| Bedrock | exposed where it rises above a smoothed cover, broken into tilted slabs | share: Swan et al. (2021), size: Jhoti et al. (2024), Chan et al. (2007) |
| Sand | fills hollows up to a smoothed level, ripples across the wind with a spacing of 2.6 m, a height of 0.065 of it and a lee side of 30° | share: Swan et al. (2021), spacing: Lapotre et al. (2018), height: Kozakiewicz et al. (2024), lee side: Atwood-Stone and McEwen (2013) |
| Rocks | share of the area covered by rocks larger than D: k exp(-(1.79 + 0.152 / k) D) | Golombek and Rapp (1997) |
| Shape of rocks | visible height 0.5 D on average, 55 % angular, 20 % of the height below ground | Golombek et al. (2003, 2012, 2021) |
| Position of rocks | denser below ledges and on crater rims, sparse on sand | Golombek et al. (2021), strength: assumption |

Where a HiRISE model is used no ledges or craters are added, and the landforms do not shift the measured heights above about 4 m. The shares of bedrock, sand and rocks hold on the exported terrain. The land around it uses the same thresholds, so the shares can differ in a terrain that was moved there. All options are listed in [parameters.md](parameters.md), each with its source or marked as an assumption.

## 5. Independence of window and grid

Random numbers depend only on the seed, the name of the layer and the position on a fixed lattice. Neighbouring windows therefore meet without a seam, and nothing has to be stored to continue a terrain.

The landscape in the web version consists of square tiles with 128 x 128 cells. The cells of the finest level are 2 cm wide (model), those of each further level twice as wide. Up to 17 levels are used, so the view reaches from single rocks to a volcano 600 km wide. Tiles near the rover are computed while it drives. Grids wider than 3.3 m on Mars leave out rocks, ripples, slabs and ledges. At real places the ground falls away with the curvature of Mars.

## 6. Traversability

The truth map is computed from the finished heights for the configured rover.

| Class | Condition |
|---|---|
| impassable | largest height difference within half a wheel above `step_limit`, or slope over half the rover length above `slope_limit` |
| risky | more than 60 % of `step_limit`, more than 70 % of `slope_limit`, or soft sand |
| safe | everything else |

With `--task` the start and the goal are chosen so that the straight line between them is blocked and a safe path exists. Own poses are kept, and a missing path is reported. The path is found with Dijkstra's algorithm on cells of at most 10 cm. Soft sand is avoided and risky ground costs twice as much.

## 7. Validation

![Power spectral density](images/spectrum.png)

Median and 5 to 95 % range over windows of 256 x 256 m. The wavelength is in metres on Mars.

Height differences over 4 to 64 m, relief and skewness of 60 generated terrains per region lie within the 95 % range of the real windows in 92 to 98 % (Jezero) and 93 to 97 % (Gale) of the cases. Tables: [Jezero](validation_jezero.md), [Gale](validation_gale.md). `scripts/validate.py` repeats the comparison, `scripts/plot_figures.py` draws the figures.

## 8. Limits

- Shapes below 4 m follow published sizes and shares from several sites. They were not compared with elevation data of one place.
- Friction is 0.6 on firm ground and 0.31 on soft sand. The first follows from the friction angles of 30 to 37° measured by Spirit and Opportunity (Sullivan et al. 2011), the second from tests in which a rover got stuck on loose sand at 17° (Heverly et al. 2013). For wheels on rock no value was found.
- The shares of sand and bedrock are those of the images Curiosity took on its way. They differ from place to place.
- The roughness was fitted in Jezero and Gale. Elsewhere, for example on young lava or near the poles, it is an extrapolation.
- Generated terrain is less asymmetric than real terrain: its skewness varies less. Valleys, dunes and layered scarps larger than the listed landforms only appear at real places.
- Soft sand has low friction, but wheels do not sink in.
- The rock abundance proposed in the map is a mean over about 7 km. It comes from thermal data, which count exposed bedrock as rock, so it can be too high.
- Colours are for orientation and are not calibrated.

## 9. Reproducing a terrain

The same version, seed and options give the same terrain. `report.json` contains all of them, and so does the address of the web version. For a publication, state the version, the link or the options, and cite the software ([CITATION.cff](../CITATION.cff)) together with the data sets listed in the report.
