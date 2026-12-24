# Generated terrain against real terrain: jezero

60 generated terrains (preset `mixed`, 256 x 256 m on Mars) against 80 real windows from 2 HiRISE models that were not used for fitting (160 windows from 4 models were). 2 terrains were rejected because no suitable task was found.

Columns: median and 5-95 % range. *Inside*: share of generated terrains within the 2.5-97.5 % range of all real windows (95 % would be perfect).

| Quantity | real, used for fitting | real, held out | generated | inside |
|---|---|---|---|---|
| height difference over 4 m (m) | 0.33 (0.14 to 0.74) | 0.24 (0.13 to 0.41) | 0.31 (0.17 to 0.69) | 98 % |
| height difference over 8 m (m) | 0.57 (0.24 to 1.41) | 0.43 (0.23 to 0.77) | 0.57 (0.27 to 1.35) | 98 % |
| height difference over 16 m (m) | 0.93 (0.37 to 2.78) | 0.74 (0.38 to 1.45) | 1.01 (0.43 to 2.62) | 97 % |
| height difference over 32 m (m) | 1.53 (0.57 to 5.54) | 1.24 (0.59 to 2.65) | 1.79 (0.65 to 4.93) | 95 % |
| height difference over 64 m (m) | 2.49 (0.90 to 10.95) | 1.83 (0.92 to 4.71) | 2.89 (1.02 to 8.26) | 95 % |
| relief of the window (m) | 14.38 (5.70 to 57.97) | 9.91 (4.83 to 24.27) | 15.65 (4.81 to 50.18) | 93 % |
| skewness | 0.31 (-0.80 to 1.32) | 0.12 (-0.92 to 1.20) | -0.10 (-1.18 to 0.34) | 92 % |

Real places differ from each other: compare the two real columns before judging the generated one. Shapes smaller than 4 m are not tested here.
