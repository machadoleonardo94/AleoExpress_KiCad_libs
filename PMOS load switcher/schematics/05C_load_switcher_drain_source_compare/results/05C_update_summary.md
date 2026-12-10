# 05C report - benchmark tables

## Full sequence, fixed sinks (one channel loaded at a time)

| case | 31 ms Vload | Ibatt | PMOS Q1+pair | P_cell | eff cell | 56 ms Vload | D1 | P_USB 5 V | eff USB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| seq_1A_25C | 3.889 V | 1.005 A | 210.7 mW | 4.22 W | 92.2 % | 4.210 V | 432 mW | 5.14 W | 81.9 % |
| seq_1A_55C | 3.670 V | 1.001 A | 429.2 mW | 4.20 W | 87.3 % | 4.290 V | 352 mW | 5.15 W | 83.3 % |
| seq_1A_70C | 2.632 V | 0.992 A | 1460.0 mW | 4.16 W | 63.2 % | 4.330 V | 312 mW | 5.15 W | 84.0 % |
| seq_1A_85C | 2.570 V | 0.999 A | 1525.4 mW | 4.19 W | 61.3 % | 4.370 V | 271 mW | 5.15 W | 84.8 % |
| seq_2A_25C | 3.563 V | 2.004 A | 870.1 mW | 8.41 W | 84.7 % | 3.807 V | 962 mW | 10.18 W | 74.8 % |
| seq_1A_50C | 3.778 V | 1.004 A | 321.6 mW | 4.22 W | 89.6 % | 4.276 V | 365 mW | 5.15 W | 83.1 % |
| seq_2A_50C | 3.214 V | 1.994 A | 1565.4 mW | 8.38 W | 76.8 % | 3.872 V | 832 mW | 10.18 W | 76.1 % |
| seq_2A_55C | 2.562 V | 1.946 A | 2816.2 mW | 8.17 W | 62.7 % | 3.885 V | 805 mW | 10.18 W | 76.3 % |
| seq_2A_70C | 2.136 V | 1.995 A | 3718.9 mW | 8.38 W | 51.0 % | 3.924 V | 727 mW | 10.19 W | 77.0 % |
| seq_2A_85C | 2.106 V | 1.998 A | 3778.7 mW | 8.39 W | 50.2 % | 3.963 V | 648 mW | 10.19 W | 77.8 % |

## Isolated PMOS order comparison

| case | order | gate | I | T | Vload | Vusb | Q1 | pair | total | Vgs pair |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| order_alt_1A_25C_real | alt | real | 1 A | 25 C | 3.901 V | 0.597 V | 62.7 mW | 135.9 mW | 198.6 mW | -3.44 / -3.30 V |
| order_alt_1A_25C_stiff | alt | stiff | 1 A | 25 C | 3.910 V | 0.597 V | 62.7 mW | 126.5 mW | 189.2 mW | -4.04 / -3.91 V |
| order_alt_1A_55C_real | alt | real | 1 A | 55 C | 3.856 V | 1.551 V | 65.4 mW | 177.8 mW | 243.3 mW | -2.48 / -2.31 V |
| order_alt_1A_70C_real | alt | real | 1 A | 70 C | 3.755 V | 2.274 V | 66.9 mW | 278.7 mW | 345.6 mW | -1.76 / -1.48 V |
| order_alt_1A_85C_real | alt | real | 1 A | 85 C | 3.092 V | 2.785 V | 68.2 mW | 944.2 mW | 1012.4 mW | -1.25 / -0.31 V |
| order_alt_1A_85C_stiff | alt | stiff | 1 A | 85 C | 3.893 V | 3.309 V | 68.4 mW | 138.4 mW | 206.8 mW | -4.03 / -3.89 V |
| order_alt_2A_25C_real | alt | real | 2 A | 25 C | 3.592 V | 0.572 V | 252.8 mW | 559.3 mW | 812.0 mW | -3.30 / -3.02 V |
| order_alt_2A_25C_stiff | alt | stiff | 2 A | 25 C | 3.614 V | 0.574 V | 252.8 mW | 516.2 mW | 769.0 mW | -3.87 / -3.61 V |
| order_alt_2A_55C_real | alt | real | 2 A | 55 C | 3.488 V | 1.468 V | 264.0 mW | 757.3 mW | 1021.3 mW | -2.40 / -2.02 V |
| order_alt_2A_70C_real | alt | real | 2 A | 70 C | 3.208 V | 2.072 V | 269.7 mW | 1312.8 mW | 1582.5 mW | -1.79 / -1.14 V |
| order_alt_2A_85C_real | alt | real | 2 A | 85 C | 2.636 V | 2.434 V | 275.3 mW | 2453.6 mW | 2728.9 mW | -1.43 / -0.20 V |
| order_alt_2A_85C_stiff | alt | stiff | 2 A | 85 C | 3.578 V | 3.117 V | 275.8 mW | 566.2 mW | 842.0 mW | -3.86 / -3.58 V |
| order_ref_1A_25C_real | ref | real | 1 A | 25 C | 3.901 V | 0.597 V | 62.7 mW | 135.9 mW | 198.6 mW | -3.37 / -3.37 V |
| order_ref_1A_25C_stiff | ref | stiff | 1 A | 25 C | 3.910 V | 0.597 V | 62.7 mW | 126.5 mW | 189.2 mW | -3.97 / -3.97 V |
| order_ref_1A_55C_real | ref | real | 1 A | 55 C | 3.856 V | 1.551 V | 65.4 mW | 177.8 mW | 243.3 mW | -2.40 / -2.40 V |
| order_ref_1A_70C_real | ref | real | 1 A | 70 C | 3.755 V | 2.274 V | 66.9 mW | 278.7 mW | 345.6 mW | -1.63 / -1.63 V |
| order_ref_1A_85C_real | ref | real | 1 A | 85 C | 2.839 V | 2.595 V | 68.2 mW | 1197.9 mW | 1266.0 mW | -1.24 / -1.24 V |
| order_ref_1A_85C_stiff | ref | stiff | 1 A | 85 C | 3.893 V | 3.309 V | 68.4 mW | 138.4 mW | 206.8 mW | -3.96 / -3.96 V |
| order_ref_2A_25C_real | ref | real | 2 A | 25 C | 3.592 V | 0.572 V | 252.8 mW | 559.3 mW | 812.0 mW | -3.16 / -3.16 V |
| order_ref_2A_25C_stiff | ref | stiff | 2 A | 25 C | 3.614 V | 0.574 V | 252.8 mW | 516.2 mW | 769.0 mW | -3.74 / -3.74 V |
| order_ref_2A_55C_real | ref | real | 2 A | 55 C | 3.488 V | 1.468 V | 264.0 mW | 757.3 mW | 1021.3 mW | -2.22 / -2.22 V |
| order_ref_2A_70C_real | ref | real | 2 A | 70 C | 3.208 V | 2.072 V | 269.7 mW | 1312.8 mW | 1582.5 mW | -1.52 / -1.52 V |
| order_ref_2A_85C_real | ref | real | 2 A | 85 C | 2.282 V | 2.139 V | 275.2 mW | 3162.4 mW | 3437.6 mW | -1.43 / -1.43 V |
| order_ref_2A_85C_stiff | ref | stiff | 2 A | 85 C | 3.578 V | 3.117 V | 275.8 mW | 566.2 mW | 842.0 mW | -3.72 / -3.72 V |

## Boundary sensitivity

| case | battery R/L | cable R/L | Vload batt | PMOS batt | P_cell | eff cell | Vload USB | D1 | P_USB 5 V | eff USB |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| bnd_batt_high_1A_25C | 150 mOhm / 300 nH | 300 mOhm / 1 uH | 3.837 V | 212 mW | 4.22 W | 91.0 % | 4.210 V | 432 mW | 5.14 W | 81.9 % |
| bnd_batt_high_2A_85C | 150 mOhm / 300 nH | 300 mOhm / 1 uH | 2.006 V | 3775 mW | 8.37 W | 47.9 % | 3.963 V | 648 mW | 10.19 W | 77.8 % |
| bnd_batt_low_1A_25C | 50 mOhm / 100 nH | 300 mOhm / 1 uH | 3.941 V | 209 mW | 4.22 W | 93.3 % | 4.210 V | 432 mW | 5.14 W | 81.9 % |
| bnd_batt_low_2A_85C | 50 mOhm / 100 nH | 300 mOhm / 1 uH | 2.208 V | 3779 mW | 8.41 W | 52.5 % | 3.963 V | 648 mW | 10.19 W | 77.8 % |
| bnd_cable_high_1A_25C | 100 mOhm / 100 nH | 450 mOhm / 1.5 uH | 3.889 V | 211 mW | 4.22 W | 92.2 % | 4.048 V | 436 mW | 5.22 W | 77.6 % |
| bnd_cable_high_2A_85C | 100 mOhm / 100 nH | 450 mOhm / 1.5 uH | 2.106 V | 3779 mW | 8.39 W | 50.2 % | 3.646 V | 652 mW | 10.29 W | 70.8 % |
| bnd_cable_low_1A_25C | 100 mOhm / 100 nH | 150 mOhm / 0.5 uH | 3.889 V | 211 mW | 4.22 W | 92.2 % | 4.366 V | 431 mW | 5.10 W | 85.5 % |
| bnd_cable_low_2A_85C | 100 mOhm / 100 nH | 150 mOhm / 0.5 uH | 2.106 V | 3779 mW | 8.39 W | 50.2 % | 4.271 V | 646 mW | 10.12 W | 84.4 % |
