# Parameters

Lengths of natural features are in metres on Mars, sizes of the terrain and the rover in metres of the model.

## Terrain

| Option | Name | Range | Default | Unit | Description | Source |
|---|---|---|---|---|---|---|
| `size` | Size | 3 to 200 | 30 | m | Edge length of the model terrain. | assumption |
| `rocks` | Rocks | 0 to 0.3 | 0.07 | 1 | Area share covered by rocks and rock edges (k*). | [1] |
| `relief` | Relief | 0 to 3 | 1 | × | 1 = height differences as in the real reference. | [2] |
| `sand` | Sand | 0 to 0.9 | 0.15 | 1 | Share of the area covered by sand. | [3] |
| `hazards` | Hazards | 0 to 1 | 0.5 | 1 | Height and frequency of ledges and soft sand. | assumption |

## Rocks

| Option | Name | Range | Default | Unit | Description | Source |
|---|---|---|---|---|---|---|
| `rock_min` | Smallest rock | 0.1 to 1 | 0.1 | m | Smaller rocks are only shown as colour. | assumption |
| `rock_max` | Largest rock | 0.5 to 6 | 3 | m | Upper end of the size distribution. | [4] |
| `angular` | Angularity | 0 to 1 | 0.55 | 1 | 0 = rounded, 1 = sharp-edged. | [5] |
| `burial` | Burial | 0 to 0.8 | 0.2 | 1 | Mean share of the rock height below ground. | [5] |
| `clustering` | Clustering | 0 to 1 | 0.6 | 1 | How strongly rocks gather at ledges and crater rims. | [6] |

## Craters

| Option | Name | Range | Default | Unit | Description | Source |
|---|---|---|---|---|---|---|
| `craters` | Craters | 0 to 20 | 7 | /ha | Craters above 5 m diameter per hectare on Mars. | [7] |
| `big_crater` | Large crater | 0 to 200 | 0 | m | Diameter of one extra crater whose rim crosses the terrain. 0 = none. | assumption |
| `crater_wear` | Degradation | 0 to 1 | 0.75 | 1 | 0 = fresh (depth 0.2 × diameter), 1 = almost levelled. | [8] |

## Sand

| Option | Name | Range | Default | Unit | Description | Source |
|---|---|---|---|---|---|---|
| `wind` | Wind direction | 0 to 360 | 340 | ° | Direction the wind blows towards. | [9] |
| `ripple_length` | Ripple spacing | 0.8 to 15 | 2.6 | m | Crest spacing. None exist on Mars between 0.2 and 0.8 m. | [10] |
| `ripple_height` | Ripple height | 0 to 0.15 | 0.065 | 1 | Height divided by spacing. | [11] |
| `soft` | Soft sand | 0 to 1 | 1 | 1 | Share of the sand on which wheels slip. | [12] |

## Bedrock

| Option | Name | Range | Default | Unit | Description | Source |
|---|---|---|---|---|---|---|
| `bedrock` | Exposed bedrock | 0 to 0.8 | 0.5 | 1 | Share of the sand-free area with rock slabs. | [3] |
| `slab_size` | Slab size | 0.4 to 4 | 1.3 | m | Mean spacing of the cracks. | [13] |
| `ledge` | Ledge height | 0 to 4 | 1 | m | Thickness of the rock layers on Mars. | [14] |

## Friction

| Option | Name | Range | Default | Unit | Description | Source |
|---|---|---|---|---|---|---|
| `friction` | Firm ground, rock | 0.1 to 1.5 | 0.6 | 1 | Coefficient of friction between wheel and regolith, bedrock and rocks. | [15] |
| `friction_soft` | Soft sand | 0.05 to 1.5 | 0.31 | 1 | Coefficient of friction between wheel and soft sand. | [16] |

## Rover

| Option | Name | Range | Default | Unit | Description | Source |
|---|---|---|---|---|---|---|
| `step_limit` | Highest step | 0.01 to 0.5 | 0.07 | m | Higher steps count as impassable. | [17] |
| `slope_limit` | Steepest slope | 5 to 45 | 20 | ° | Steeper slopes count as impassable. | [18] |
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
| `scale` | Scale 1 : | 1 to 10 | 5 | 1 | 5 matches Perseverance's wheels (52.5 cm) to 11.2 cm. | [19] |
| `res` | Grid spacing | 0.01 to 0.1 | 0.02 | m | Spacing of height points in the model. | assumption |

## Sources

1. Ruesch, O. et al. (2021). Synthetic topography from the decameter to the centimeter scale on Mars for scientific and rover operations of the ESA-Roscosmos ExoMars mission. Planetary and Space Science 205, 105301. https://doi.org/10.1016/j.pss.2021.105301
2. NASA / USGS Released HiRISE Digital Terrain Models. https://doi.org/10.5066/P9VQTS7V (CC0)
3. Swan, R. M. et al. (2021). AI4MARS: A dataset for terrain-aware autonomous driving on Mars. IEEE/CVF Conference on Computer Vision and Pattern Recognition Workshops, 1982-1991. https://doi.org/10.1109/CVPRW53098.2021.00226
4. Golombek, M. & Rapp, D. (1997). Size-frequency distributions of rocks on Mars and Earth analog sites. Journal of Geophysical Research 102(E2), 4117-4129. https://doi.org/10.1029/96JE03319
5. Golombek, M. P., Haldemann, A., DiMaggio, E. et al. (2003). Probability of impacting and accessing rocks at the MER landing sites. Talk, Fourth MER Landing Site Workshop. https://marsoweb.nas.nasa.gov/landingsites/mer2003/doc/arcadia_03/talks/Golombek/Golombek_Rock_Prob_4th.pdf
6. Golombek, M. P. et al. (2021). Rock size-frequency distributions at the InSight landing site, Mars. Earth and Space Science 8. https://doi.org/10.1029/2021EA001959
7. Golombek, M. et al. (2020). Geology of the InSight landing site on Mars. Nature Communications 11, 1014. https://doi.org/10.1038/s41467-020-14679-1
8. Warner, N. H. et al. (2020). An impact origin for hollows and craters at the InSight landing site. Journal of Geophysical Research: Planets 125, e2019JE006333. https://doi.org/10.1029/2019JE006333
9. Martin, N. D. et al. (2026). Overview and SuperCam results of the Kerrlaguna megaripples on the rim of Jezero crater, Mars. 57th Lunar and Planetary Science Conference, abstract 1307. https://www.hou.usra.edu/meetings/lpsc2026/pdf/1307.pdf
10. Lapotre, M. G. A. et al. (2018). Morphologic diversity of Martian ripples. Geophysical Research Letters 45(19). https://doi.org/10.1029/2018GL079029
11. Kozakiewicz, J. et al. (2024). Coarse-grained ripples investigated by the Opportunity rover on Meridiani Planum, Mars. Journal of Geophysical Research: Planets 129(3), e2023JE008225. https://doi.org/10.1029/2023JE008225
12. Arvidson, R. E. et al. (2017). Mars Science Laboratory Curiosity rover megaripple crossings up to sol 710 in Gale crater. Journal of Field Robotics 34(3), 495-518. https://doi.org/10.1002/rob.21647
13. Jhoti, E. et al. (2024). Formation of polygonal fractures on Earth and Mars: Subsurface insights from ground-penetrating radar. 55th Lunar and Planetary Science Conference, abstract 2308. https://www.hou.usra.edu/meetings/lpsc2024/pdf/2308.pdf
14. Stack, K. M., Grotzinger, J. P. & Milliken, R. E. (2010). Statistical analysis of bed thickness distributions in layered deposits on Mars. First International Conference on Mars Sedimentology and Stratigraphy, abstract 6013. https://www.lpi.usra.edu/meetings/marssed2010/pdf/6013.pdf
15. Sullivan, R. et al. (2011). Cohesions, friction angles, and other physical properties of Martian regolith from Mars Exploration Rover wheel trenches and wheel scuffs. Journal of Geophysical Research 116, E02006. https://doi.org/10.1029/2010JE003625
16. Heverly, M. et al. (2013). Traverse performance characterization for the Mars Science Laboratory rover. Journal of Field Robotics 30(6), 835-846. https://doi.org/10.1002/rob.21481
17. NASA/JPL-Caltech (2023). Perseverance AutoNav avoids a boulder, PIA26073 (35 cm wheel drop limit). https://www.jpl.nasa.gov/images/pia26073-perseverance-autonav-avoids-a-boulder
18. Maimone, M. et al. (2026). Roving on the edge: Robotic operations power Perseverance's ascent of Jezero crater rim. AAS Guidance, Navigation and Control Conference. https://www-robotics.jpl.nasa.gov/media/documents/2026_RO_AAS_final.pdf
19. NASA, Perseverance rover components: wheels, 52.5 cm diameter. https://science.nasa.gov/mission/mars-2020-perseverance/rover-components/
