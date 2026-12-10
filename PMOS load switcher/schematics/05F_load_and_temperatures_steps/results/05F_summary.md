# 05F load x temperature matrix

156 transient points: 0.5-3.0 A in 100 mA steps x 25, 40, 50, 75, 85, 95 C.

First-order Tj = Tamb + 125 C/W * P(FET), D1 = 45 C/W (SMC). Fixed current sink; rail floor 2.7 V.  Self-heating feedback is not included, so Tj is optimistic.

## Q4 junction temperature vs load and ambient

| load | 25 C | 40 C | 50 C | 75 C | 85 C | 95 C |
|---:|---:|---:|---:|---:|---:|---:|
| 0.5 A | 27 | 42 | 52 | 80 | 122 | 159 |
| 1.0 A | 33 | 49 | 60 | 98 | 197 | 242 |
| 1.5 A | 44 | 61 | 74 | 136 | 290 | 337 |
| 2.0 A | 60 | 79 | 93 | 209 | 395 | 441 |
| 2.5 A | 81 | 102 | 120 | 339 | 510 | 554 |
| 3.0 A | 108 | 133 | 156 | 493 | 634 | 674 |

Values in degrees C.

## Battery-path efficiency (4.2 V cell)

| load | 25 C | 40 C | 50 C | 75 C | 85 C | 95 C |
|---:|---:|---:|---:|---:|---:|---:|
| 0.5 A | 95.5 | 95.3 | 95.0 | 93.1 | 83.0 | 70.0 |
| 1.0 A | 92.5 | 92.1 | 91.7 | 87.7 | 70.3 | 63.0 |
| 1.5 A | 89.0 | 88.5 | 87.9 | 80.8 | 62.1 | 57.1 |
| 2.0 A | 85.4 | 84.7 | 83.8 | 72.5 | 55.4 | 51.7 |
| 2.5 A | 81.7 | 80.7 | 79.6 | 62.2 | 49.4 | 46.6 |
| 3.0 A | 77.8 | 76.6 | 75.1 | 52.6 | 43.9 | 41.8 |

Values in percent.

## Load voltage at 31 ms

| load | 25 C | 40 C | 50 C | 75 C | 85 C | 95 C |
|---:|---:|---:|---:|---:|---:|---:|
| 0.5 A | 4.05 | 4.04 | 4.04 | 3.96 | 3.38 | 2.95 |
| 1.0 A | 3.90 | 3.89 | 3.87 | 3.70 | 2.94 | 2.65 |
| 1.5 A | 3.75 | 3.73 | 3.70 | 3.40 | 2.60 | 2.40 |
| 2.0 A | 3.59 | 3.56 | 3.53 | 3.04 | 2.33 | 2.18 |
| 2.5 A | 3.44 | 3.40 | 3.35 | 2.60 | 2.08 | 1.96 |
| 3.0 A | 3.27 | 3.22 | 3.16 | 2.20 | 1.85 | 1.76 |

Values in volts.

## D1 (SS34) junction temperature on USB

| load | 25 C | 40 C | 50 C | 75 C | 85 C | 95 C |
|---:|---:|---:|---:|---:|---:|---:|
| 0.5 A | 34 | 48 | 57 | 81 | 90 | 100 |
| 1.0 A | 44 | 58 | 66 | 88 | 97 | 106 |
| 1.5 A | 56 | 68 | 76 | 97 | 105 | 113 |
| 2.0 A | 68 | 80 | 87 | 106 | 114 | 122 |
| 2.5 A | 81 | 92 | 99 | 117 | 124 | 131 |
| 3.0 A | 95 | 105 | 112 | 128 | 134 | 141 |

Values in degrees C.

## Maximum load that stays inside each limit

| ambient | Tj<=100 C | Tj<=125 C | Tj<=150 C | Vload>=2.7 V | D1 Tj<=150 C | safe | rated |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 25 C | 2.87 A | 3.00 A | 3.00 A | 3.00 A | 3.00 A | 2.87 A | 3.00 A |
| 40 C | 2.46 A | 2.88 A | 3.00 A | 3.00 A | 3.00 A | 2.46 A | 3.00 A |
| 50 C | 2.14 A | 2.57 A | 2.92 A | 3.00 A | 3.00 A | 2.14 A | 2.92 A |
| 75 C | 1.04 A | 1.39 A | 1.63 A | 2.38 A | 3.00 A | 1.04 A | 1.63 A |
| 85 C | 0.00 A | 0.52 A | 0.71 A | 1.35 A | 3.00 A | 0.00 A | 0.71 A |
| 95 C | 0.00 A | 0.00 A | 0.00 A | 0.92 A | 3.00 A | 0.00 A | 0.00 A |

`safe` = Tj<=100 C and Vload>=2.7 V and D1 Tj<=150 C; `rated` uses the 150 C FET limit instead. Loads above 3.0 A are outside the sweep.

## 3 A ambient crossings

- Tj(max) = 100 C at < 25 C ambient
- Tj(max) = 125 C at 35.3 C ambient
- Tj(max) = 150 C at 47.3 C ambient

## Pass map

`+` safe (Tj<=100 C, Vload>=2.7 V, D1<=150 C); `~` rated only (Tj<=150 C); `x` outside rating or rail collapsed.

| load | 25 C | 40 C | 50 C | 75 C | 85 C | 95 C |
|---:|---:|---:|---:|---:|---:|---:|
| 0.5 A | + | + | + | + | ~ | x |
| 1.0 A | + | + | + | + | x | x |
| 1.5 A | + | + | + | ~ | x | x |
| 2.0 A | + | + | + | x | x | x |
| 2.5 A | + | ~ | ~ | x | x | x |
| 3.0 A | ~ | ~ | x | x | x | x |

