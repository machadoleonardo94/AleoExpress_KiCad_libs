# Circuit 05F — load × temperature matrix (0.5–3 A, 25–95 °C)

`05F_load_and_temperatures_steps.asc` is the single-channel 05D power path:

    battery -> Q1 -> Q3/Q4 (common source) -> Load,   USB -> D1 -> Load

**One** SS34 (D1), **no R13**, **R1 = 1 kΩ** as the only gate bleed. The matrix is
**156 transient points**: 0.5–3.0 A in 100 mA steps × 25, 40, 50, 75, 85, 95 °C.

The one-line answer: **at 25 °C this is a ~2.8 A switch against a 100 °C
junction target, not a 3 A switch.** 3 A reaches 108 °C at 25 °C and 156 °C at
50 °C. The passive R1 gate holds 2 A at 50 °C (93 °C) but not at 75 °C
(209 °C), and at 85–95 °C even 0.5 A is outside a 100 °C target. The SS34 is
not the first limiter, but at 3 A it is at its 3 A rating and reaches 141 °C at
95 °C.

## Method

Each point is a self-contained `.cir` generated from the 05F netlist:

- the same 100 ms transient as 05D — button 10 ms, GPIO latch 20 ms, load on
  30–70 ms, USB plugged 50–60 ms, shutdown 75 ms;
- `.temp` set to the ambient under test;
- `.param Iload` set to the load under test;
- the interactive `IloadUV` 2.7 V foldback replaced by a **fixed** sink, so a
  rail collapse is measured instead of being hidden;
- battery path sampled at **31 ms**, USB/D1 path at **56 ms**;
- first-order junctions: `Tj = Tamb + RthJA · P`, with **125 °C/W** for the
  AO3401A SOT-23 (1 in², 2 oz Cu) and **45 °C/W** for the SS34 in D_SMC.
  This ignores self-heating feedback, so it is optimistic;
- thresholds: **100 °C** conservative design target, **125 °C** intermediate,
  **150 °C** absolute rating; rail floor **2.7 V** (the deck's own load-UV
  knee). The CSV keeps every raw value so another limit can be applied.

The 05D checkpoints reproduce exactly: 2 A / 25 °C → Q4 280 mW, Tj 60 °C;
2 A / 50 °C → 346 mW, 93 °C; 2 A / 85 °C → 2.48 W, 395 °C. That validates the
matrix against the earlier single-temperature study.

## The map

Q4 junction temperature (first-order, °C):

| load | 25 °C | 40 °C | 50 °C | 75 °C | 85 °C | 95 °C |
|---:|---:|---:|---:|---:|---:|---:|
| 0.5 A | 27 | 42 | 52 | 80 | 122 | **159** |
| 1.0 A | 33 | 49 | 60 | 98 | 197 | 242 |
| 1.5 A | 44 | 61 | 74 | 136 | 290 | 337 |
| 2.0 A | 60 | 79 | 93 | 209 | 395 | 441 |
| 2.5 A | 81 | 102 | 120 | 339 | 510 | 554 |
| **3.0 A** | **108** | **133** | **156** | 493 | 634 | 674 |

Battery-path efficiency (4.2 V cell to load, %):

| load | 25 °C | 40 °C | 50 °C | 75 °C | 85 °C | 95 °C |
|---:|---:|---:|---:|---:|---:|---:|
| 0.5 A | 95.5 | 95.3 | 95.0 | 93.1 | 83.0 | 70.0 |
| 1.0 A | 92.5 | 92.1 | 91.7 | 87.7 | 70.3 | 63.0 |
| 2.0 A | 85.4 | 84.7 | 83.8 | 72.5 | 55.4 | 51.7 |
| 3.0 A | 77.8 | 76.6 | 75.1 | 52.6 | 43.9 | 41.8 |

Load voltage at 31 ms (V):

| load | 25 °C | 40 °C | 50 °C | 75 °C | 85 °C | 95 °C |
|---:|---:|---:|---:|---:|---:|---:|
| 0.5 A | 4.05 | 4.04 | 4.04 | 3.96 | 3.38 | 2.95 |
| 1.0 A | 3.90 | 3.89 | 3.87 | 3.70 | 2.94 | 2.65 |
| 2.0 A | 3.59 | 3.56 | 3.53 | 3.04 | 2.33 | 2.18 |
| 3.0 A | 3.27 | 3.22 | 3.16 | 2.20 | 1.85 | 1.76 |

D1 (SS34) junction temperature on USB (45 °C/W, °C):

| load | 25 °C | 40 °C | 50 °C | 75 °C | 85 °C | 95 °C |
|---:|---:|---:|---:|---:|---:|---:|
| 0.5 A | 34 | 48 | 57 | 81 | 90 | 100 |
| 1.0 A | 44 | 58 | 66 | 88 | 97 | 106 |
| 2.0 A | 68 | 80 | 87 | 106 | 114 | 122 |
| 3.0 A | **95** | 105 | 112 | 128 | 134 | **141** |

## Maximum load that stays inside each limit

| ambient | Tj≤100 °C | Tj≤125 °C | Tj≤150 °C | Vload≥2.7 V | D1 Tj≤150 °C | **safe** | **rated** |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 25 °C | 2.87 A | 3.00 A | 3.00 A | 3.00 A | 3.00 A | **2.87 A** | **3.00 A** |
| 40 °C | 2.46 A | 2.88 A | 3.00 A | 3.00 A | 3.00 A | **2.46 A** | **3.00 A** |
| 50 °C | 2.14 A | 2.57 A | 2.92 A | 3.00 A | 3.00 A | **2.14 A** | **2.92 A** |
| 75 °C | 1.04 A | 1.39 A | 1.63 A | 2.38 A | 3.00 A | **1.04 A** | **1.63 A** |
| 85 °C | none | 0.52 A | 0.71 A | 1.35 A | 3.00 A | **none** | **0.71 A** |
| 95 °C | none | none | none | 0.92 A | 3.00 A | **none** | **none** |

`safe` = Tj ≤ 100 °C and Vload ≥ 2.7 V and D1 Tj ≤ 150 °C; `rated` uses the
150 °C FET limit instead. "none" means even the 0.5 A floor is outside the
limit. Loads above 3.0 A are outside the sweep; 3.00 A in a cell is the sweep
ceiling, not a measured pass above 3 A.

At 3 A the ambient crossings are **<25 °C for Tj 100 °C**, **35.3 °C for
125 °C** and **47.3 °C for 150 °C**. Above ~47 °C ambient, 3 A is outside the
FET's absolute rating in this model.

## Why the high-temperature end collapses

The mechanism is unchanged from 05D: **D1 reverse leakage, not D1 forward
loss.** With USB absent the only current into the Q3/Q4 gate node is D1's
reverse leakage from `Load`, and R1 (1 k) is the only bleed. More temperature
→ more leakage → higher `VUSB` → smaller |VGS| → Q4 leaves triode and absorbs
the load in saturation.

| point | V(VUSB) | VGS | Q4 | Q4 Tj | V(Load) |
|---|---:|---:|---:|---:|---:|
| 1.0 A / 25 °C | 0.55 V | −3.42 V | 68 mW | 33 °C | 3.90 V |
| 2.0 A / 50 °C | 1.18 V | −2.52 V | 346 mW | 93 °C | 3.53 V |
| 1.0 A / 75 °C | 2.41 V | −1.47 V | 182 mW | 98 °C | 3.70 V |
| 0.5 A / 85 °C | 2.89 V | −1.10 V | 295 mW | 122 °C | 3.38 V |
| 0.5 A / 95 °C | 2.88 V | −1.10 V | 516 mW | 159 °C | 2.95 V |
| 3.0 A / 95 °C | 1.73 V | −1.57 V | 4.63 W | 674 °C | 1.76 V |

At 95 °C / 0.5 A the rail is still 2.95 V and the load current is met, but Q4
is in saturation at 1.03 V drain-source and 159 °C junction — a thermal fail
without an obvious rail collapse. At 2 A the leakage bias saturates
`V(VUSB)` near 2.14 V, so 75/85/95 °C all sit at |VGS| ≈ 1.43 V and Q4 runs
1.08/2.48/2.77 W.

The SS34 is **not** the first limiter: its forward loss falls with temperature,
so at 3 A it is 95 °C junction at 25 °C ambient and 141 °C at 95 °C, inside
150 °C but only 9 °C of margin. Its 3 A rating is also exactly the top of this
sweep; there is no current margin at 3 A.

## What this means for the build

- **1–2 A, 25–50 °C:** good. 2 A / 50 °C is 93 °C, the 05D result, with 83.8 %
  cell-to-load efficiency. 1 A / 50 °C is 60 °C.
- **2 A, 75 °C and above:** not acceptable with the passive R1 gate. 2 A / 75 °C
  is 209 °C and 2 A / 85 °C is 395 °C; this is the 05D "70 °C ceiling" seen
  across the load range.
- **3 A:** only at 25 °C and only against the 150 °C rating (108 °C). Against a
  100 °C design target the limit is 2.87 A at 25 °C, 2.46 A at 40 °C, 2.14 A
  at 50 °C. A 3 A continuous load needs a better thermal path (more copper,
  thermal vias) and ideally a lower-loss switch.
- **85–95 °C:** the passive gate cannot hold the FETs on. Even 0.5 A is 122 °C
  at 85 °C and 159 °C at 95 °C. Use an active gate pull-down/stiff gate, or
  remove the leakage-sensitive node with a selector IC.
- **Efficiency:** 95.5 % at 0.5 A / 25 °C falls to 77.8 % at 3 A / 25 °C and
  41.8 % at 3 A / 95 °C. At 3 A the battery path burns 1.87 W (Q1 576 mW,
  Q3 635 mW, Q4 661 mW) while the load gets 9.83 W; the remainder is the cell's
  100 mΩ and the trace parasitics.

For a 3 A / high-ambient design the discrete path is the wrong shape: a
**TPS2121** (2.7–22 V, 4.5 A, 56 mΩ) or, if the 5.5 V / 2.5 A envelope is
guaranteed, an **LM66200** (40 mΩ) removes Q3/Q4, D1 and the leakage-sensitive
gate node. If the discrete board is kept, an active gate pull-down is the
minimum fix; the 05D stiff-gate diagnostic was still 568 mW in the pair at
85 °C / 2 A.

## Caveats

1. **The SS34 reverse-leakage model is the dominant uncertainty.** `Isr=0.2m`,
   `Nr=4` is a fitted floor, not a vendor model. It is what drives the 85/95 °C
   collapse. Measure `V(VUSB)` at 85 °C and 95 °C on the bench before sign-off;
   a lower-leakage diode moves the high-temperature boundary up.
2. **Tj is first-order** (`Tamb + 125 °C/W · P`, 45 °C/W for D1) and ignores
   self-heating feedback, so the projections are optimistic. The 674 °C and
   441 °C entries are "outside the model", not physical temperatures; read them
   as "failed".
3. **Fixed sink is a stress condition.** A real regulator folds back below
   2.7 V, so the 3 A / 85–95 °C collapse is a bound. The 2.7 V rail column is
   the point where that foldback would begin.
4. **The 56 ms USB sample has both sources connected.** D1 current includes the
   battery back-charge, so `eff_usb` in the CSV is not a clean USB-only
   efficiency; D1 Tj is still valid because it uses D1's own loss.
5. **R1 is modelled as 1 kΩ to GND.** On the KiCad board R1 feeds the D2 LED,
   so below the LED threshold the bleed is R1 alone (the 05F configuration);
   above it the real bleed is slightly stronger (better). The model is
   conservative at high `V(VUSB)`.
6. **One channel, one SS34.** The production board and the 05C split-load
   arrangement differ; this study isolates the single-channel path.

## Files and reproduce

- Deck: [`05F_load_and_temperatures_steps.asc`](05F_load_and_temperatures_steps.asc)
  and its [`netlist`](05F_load_and_temperatures_steps.net).
- Cases: `cases/` — 156 generated `.cir` decks and their `.log` measurements.
- Data: [`results/05F_matrix.csv`](results/05F_matrix.csv),
  [`results/05F_summary.json`](results/05F_summary.json),
  [`results/05F_summary.md`](results/05F_summary.md).
- Plots: [`05F_dashboard.png`](results/05F_dashboard.png),
  [`05F_tj_q4.png`](results/05F_tj_q4.png),
  [`05F_efficiency.png`](results/05F_efficiency.png),
  [`05F_vload.png`](results/05F_vload.png),
  [`05F_d1_tj.png`](results/05F_d1_tj.png),
  [`05F_boundary.png`](results/05F_boundary.png),
  [`05F_pass_map.png`](results/05F_pass_map.png),
  [`05F_q4_loss.png`](results/05F_q4_loss.png),
  [`05F_loss_breakdown_25C.png`](results/05F_loss_breakdown_25C.png).
- Generators/analysis:
  [`../../tools/gen_05F_cases.py`](../../tools/gen_05F_cases.py),
  [`../../tools/analyze_05F.py`](../../tools/analyze_05F.py),
  [`../../tools/make_05F_plots.py`](../../tools/make_05F_plots.py).

Reproduce:

```powershell
.\tools\run_05F.ps1
```
