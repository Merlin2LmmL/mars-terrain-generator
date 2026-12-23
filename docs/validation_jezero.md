# Generated terrain against real terrain: jezero

60 generated terrains (preset `mixed`, 256 x 256 m on Mars) against 80 real windows from 2 HiRISE models that were not used for fitting (160 windows from 4 models were). 0 terrains were rejected because no suitable task was found.

Columns: median and 5-95 % range. *Inside*: share of generated terrains within the 2.5-97.5 % range of all real windows (95 % would be perfect).

| Quantity | real, used for fitting | real, held out | generated | inside |
|---|---|---|---|---|
| height difference over 4 m (m) | 0.33 (0.14 to 0.74) | 0.24 (0.13 to 0.41) | 0.25 (0.17 to 0.64) | 97 % |
| height difference over 8 m (m) | 0.57 (0.24 to 1.41) | 0.43 (0.23 to 0.77) | 0.40 (0.25 to 1.23) | 97 % |
| height difference over 16 m (m) | 0.93 (0.37 to 2.78) | 0.74 (0.38 to 1.45) | 0.69 (0.36 to 2.34) | 95 % |
| height difference over 32 m (m) | 1.53 (0.57 to 5.54) | 1.24 (0.59 to 2.65) | 1.19 (0.57 to 4.16) | 95 % |
| height difference over 64 m (m) | 2.49 (0.90 to 10.95) | 1.83 (0.92 to 4.71) | 2.04 (0.87 to 6.83) | 95 % |
| relief of the window (m) | 14.38 (5.70 to 57.97) | 9.91 (4.83 to 24.27) | 12.62 (6.18 to 49.38) | 97 % |
| skewness | 0.31 (-0.80 to 1.32) | 0.12 (-0.92 to 1.20) | 0.23 (-0.17 to 0.58) | 100 % |

Real places differ from each other: compare the two real columns before judging the generated one. Shapes smaller than 4 m are not tested here.
