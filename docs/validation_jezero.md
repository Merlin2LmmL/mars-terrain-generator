# Generated terrain against real terrain: jezero

60 generated terrains (preset `mixed`, 256 x 256 m on Mars) against 80 real windows from 2 HiRISE models that were not used for fitting (160 windows from 4 models were). 2 terrains were rejected because no suitable task was found.

Columns: median and 5-95 % range. *Inside*: share of generated terrains within the 2.5-97.5 % range of all real windows (95 % would be perfect).

| Quantity | real, used for fitting | real, held out | generated | inside |
|---|---|---|---|---|
| height difference over 4 m (m) | 0.33 (0.14 to 0.74) | 0.24 (0.13 to 0.41) | 0.27 (0.14 to 0.66) | 98 % |
| height difference over 8 m (m) | 0.57 (0.24 to 1.41) | 0.43 (0.23 to 0.77) | 0.49 (0.23 to 1.30) | 97 % |
| height difference over 16 m (m) | 0.93 (0.37 to 2.78) | 0.74 (0.38 to 1.45) | 0.88 (0.36 to 2.54) | 97 % |
| height difference over 32 m (m) | 1.53 (0.57 to 5.54) | 1.24 (0.59 to 2.65) | 1.62 (0.59 to 4.81) | 95 % |
| height difference over 64 m (m) | 2.49 (0.90 to 10.95) | 1.83 (0.92 to 4.71) | 2.77 (0.97 to 8.11) | 93 % |
| relief of the window (m) | 14.38 (5.70 to 57.97) | 9.91 (4.83 to 24.27) | 15.18 (4.74 to 51.09) | 92 % |
| skewness | 0.31 (-0.80 to 1.32) | 0.12 (-0.92 to 1.20) | 0.06 (-0.27 to 0.51) | 98 % |

Real places differ from each other: compare the two real columns before judging the generated one. Shapes smaller than 4 m are not tested here.
