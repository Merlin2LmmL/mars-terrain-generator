# Generated terrain against real terrain: gale

60 generated terrains (preset `mixed`, 256 x 256 m on Mars) against 160 real windows from 4 HiRISE models that were not used for fitting (320 windows from 8 models were). 3 terrains were rejected because no suitable task was found.

Columns: median and 5-95 % range. *Inside*: share of generated terrains within the 2.5-97.5 % range of all real windows (95 % would be perfect).

| Quantity | real, used for fitting | real, held out | generated | inside |
|---|---|---|---|---|
| height difference over 4 m (m) | 0.31 (0.16 to 1.51) | 0.42 (0.20 to 1.54) | 0.30 (0.17 to 0.94) | 98 % |
| height difference over 8 m (m) | 0.54 (0.27 to 2.92) | 0.74 (0.35 to 2.94) | 0.51 (0.25 to 1.84) | 93 % |
| height difference over 16 m (m) | 0.92 (0.41 to 5.69) | 1.29 (0.57 to 5.56) | 0.88 (0.39 to 3.59) | 92 % |
| height difference over 32 m (m) | 1.58 (0.63 to 10.51) | 2.09 (0.88 to 9.48) | 1.45 (0.60 to 6.90) | 93 % |
| height difference over 64 m (m) | 2.58 (0.93 to 18.38) | 3.82 (1.20 to 17.46) | 2.38 (0.84 to 12.64) | 95 % |
| relief of the window (m) | 14.59 (5.52 to 109.72) | 21.71 (6.49 to 92.80) | 14.37 (5.23 to 79.55) | 98 % |
| skewness | 0.16 (-1.13 to 1.29) | 0.27 (-0.75 to 1.33) | 0.20 (-0.16 to 0.55) | 100 % |

Real places differ from each other: compare the two real columns before judging the generated one. Shapes smaller than 4 m are not tested here.
