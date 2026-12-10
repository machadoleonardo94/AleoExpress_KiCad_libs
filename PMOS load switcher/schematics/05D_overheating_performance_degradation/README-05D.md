# Circuit 05D — overheating and performance degradation at 2 A

`05D_overheating_performance_degradation.asc` is the single-channel power path:

    battery -> Q1 -> Q3/Q4 (common source) -> Load,   USB -> D1 -> Load

**One** SS34 (D1). **No R13.** **R1 = 1 kΩ** is the only gate bleed. The load is
**2 A** and the ambient is swept 0–85 °C.

The one-line answer: **at 2 A, 50 °C is comfortable and 70 °C is the rating
ceiling.** At 50 °C Q4 is 346 mW / first-order Tj **93 °C** (62 % of the
150 °C rating); at 70 °C it is 638 mW / **150 °C**; at 85 °C it collapses
(2.48 W / 395 °C). The 150 °C crossing is **70.0 °C**, and a 100 °C junction
limit is reached at 53.9 °C.

R1 = 1 kΩ is the adopted default. It replaced the original 2.2 kΩ, which
crossed at 51.5 °C and ran 132 °C at 50 °C. The extra 10 mW of USB-present
static loss is negligible against the ~1.4 W the original burned at 50 °C
(0.94 W now) and the 300 mW MCU load.

## Method

Each case is a self-contained `.cir` generated from the 05D netlist:

- temperature sweep 0, 10, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 85 °C;
- 2 A **fixed** sink (`I=Iload*loaden1(time)`), so the rail is allowed to
  collapse at 85 °C instead of the interactive `IloadUV` foldback hiding it;
- battery path sampled at 31 ms (load on 30–70 ms), USB/D1 path at 56 ms
  (USB plugged 50–60 ms);
- `Tj = Tamb + RthJA · P`, RthJA = 125 °C/W for the AO3401A SOT-23 (1 in²,
  2 oz Cu), 45 °C/W for the SS34 in D_SMC. This is a first-order projection
  and it **ignores self-heating feedback**, so it is optimistic.

Two families:

- `05D_stiff_*` — Q3/Q4 gates held at 0 V by an ideal source (VGS = −V(Q1S)).
  Diagnostic only: separates temperature-only loss from the leakage bias.
- `05D_r1_<ohms>_<T>C` — R1 swept from 470 Ω to 4.7 kΩ at 25–85 °C. The 1 kΩ
  point is the default; 2.2 kΩ is the original value for comparison.

## The 2 A temperature sweep (R1 = 1 k)

| T | V(Load) | V(VUSB) | VGS(Q3/Q4) | Q1 | Q3 | Q4 | pair | Tj(Q4) | cell→load | D1 (USB) | Tj(D1) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 °C | 3.622 V | 0.205 V | −3.55 V | 244 mW | 252 mW | 256 mW | 508 mW | 32 °C | 86.1 % | 1087 mW | 49 °C |
| 10 °C | 3.613 V | 0.301 V | −3.44 V | 247 | 259 | 264 | 523 | 43 °C | 85.8 % | 1035 | 57 °C |
| 20 °C | 3.602 V | 0.438 V | −3.30 V | 251 | 269 | 274 | 542 | 54 °C | 85.6 % | 984 | 64 °C |
| 25 °C | 3.595 V | 0.524 V | −3.21 V | 253 | 274 | 280 | 555 | 60 °C | 85.4 % | 958 | 68 °C |
| 30 °C | 3.586 V | 0.625 V | −3.11 V | 255 | 281 | 288 | 569 | 66 °C | 85.2 % | 932 | 72 °C |
| 35 °C | 3.577 V | 0.740 V | −2.98 V | 256 | 290 | 298 | 587 | 72 °C | 85.0 % | 906 | 76 °C |
| 40 °C | 3.565 V | 0.871 V | −2.85 V | 258 | 300 | 310 | 610 | 79 °C | 84.7 % | 880 | 80 °C |
| 45 °C | 3.549 V | 1.019 V | −2.69 V | 260 | 313 | 325 | 638 | 86 °C | 84.3 % | 854 | 83 °C |
| **50 °C** | **3.530 V** | **1.184 V** | **−2.52 V** | **262** | **329** | **346** | **675** | **93 °C** | **83.8 %** | **828** | **87 °C** |
| 55 °C | 3.504 V | 1.366 V | −2.32 V | 264 | 352 | 375 | 726 | 102 °C | 83.2 % | 802 | 91 °C |
| 60 °C | 3.466 V | 1.563 V | −2.11 V | 266 | 382 | 418 | 800 | 112 °C | 82.3 % | 776 | 95 °C |
| 65 °C | 3.406 V | 1.772 V | −1.88 V | 268 | 427 | 491 | 918 | 126 °C | 80.9 % | 750 | 99 °C |
| **70 °C** | **3.298 V** | **1.982 V** | **−1.63 V** | **269** | **495** | **638** | **1133** | **150 °C** | **78.4 %** | **724** | **103 °C** |
| 85 °C | 2.325 V | 2.141 V | −1.43 V | 274 | 590 | 2482 | 3071 | 395 °C | 55.4 % | 645 | 114 °C |

The battery path loses **2.3 efficiency points by 50 °C** (86.1 → 83.8 % over
0–50 °C) and 31 points by 85 °C. Q1 is nearly flat (244 → 274 mW, +12 %); the
pair carries the rest (508 → 3071 mW). At 50 °C Q4 is 346 mW — 62 % of the
150 °C rating; at 70 °C it is exactly at 150 °C.

## Why it fails: D1 leakage, not D1 forward loss

The Q3/Q4 gates are tied to the `VUSB` node, held down by **R1 (1 k) alone**.
When USB is absent, the only current into that node is **D1's reverse leakage**
from the output; it pulls the gate *up* and reduces the PMOS drive:

| T | D1 reverse current into gate | V(VUSB) | VGS | Q4 |
|---:|---:|---:|---:|---:|
| 25 °C | ≈0.52 mA | 0.524 V | −3.21 V | 280 mW |
| 50 °C | ≈1.18 mA | 1.184 V | −2.52 V | 346 mW |
| 70 °C | ≈1.98 mA | 1.982 V | −1.63 V | 638 mW |
| 85 °C | ≈2.14 mA | 2.141 V | −1.43 V | 2482 mW |

The self-limiting behaviour is instructive: as V(VUSB) rises the pair turns
off, V(Load) falls, D1's reverse voltage shrinks and the leakage saturates near
2 mA. That is also why the rail **collapses** at 85 °C rather than settling:
the gate node has reached the same voltage as the source, so the pair can no
longer pass 2 A and Q4 absorbs the difference.

The **stiff-gate** reference (VGS held at −3.7 V) proves the point: the pair is
516 mW at 25 °C, 537 mW at 50 °C and only 568 mW at 85 °C (Q4 287 mW,
Tj 121 °C). Temperature alone costs ~10 %; the leakage-driven bias costs the
rest.

## How hot can we go?

First-order Q4 junction crossings (ambient where Tj reaches the limit):

| configuration | Tj = 150 °C | Tj = 125 °C | Tj = 100 °C | Q4 at 50 °C |
|---|---:|---:|---:|---:|
| **05D nominal, R1 = 1 k** | **70.0 °C** | 64.5 °C | 53.9 °C | 346 mW / 93 °C |
| stiff gate (diagnostic, not a build) | >85 °C | >85 °C | 65.3 °C | 270 mW / 84 °C |

- **At 50 °C the junction is 93 °C — 62 % of the rating,** 57 °C below 150 °C
  and 7 °C below a conservative 100 °C design limit.
- **The 150 °C crossing is 70.0 °C**; at 70 °C the junction is exactly at the
  rating, and 85 °C is a hard collapse (395 °C).
- **The 100 °C design limit is 53.9 °C**, so 50 °C is the last ambient with
  derating margin; 70 °C is the absolute rating ceiling.
- The original 2.2 kΩ R1 crossed at 51.5 °C and ran 132 °C at 50 °C — the 1 kΩ
  change is what moved the ceiling.

## R1 trade-off: 1 kΩ is the default

R1 is the only gate bleed. Lower R1 holds the gate node down harder (larger
|VGS|, cooler Q4), but it draws `V²/R1` from the USB rail whenever USB is
present (VUSB ≈ 4.3 V in this sequence) and a smaller current from the gate node
when the board runs on battery.

| R1 | Tj = 150 °C crossing | Tj @50 °C | Q4 @50 °C | battery semis @50 °C | R1 on USB |
|---:|---:|---:|---:|---:|---:|
| 470 Ω | **83.4 °C** | 87 °C | 298 mW | 851 mW | 39.2 mW |
| **1 kΩ (default)** | **70.0 °C** | **93 °C** | **346 mW** | **937 mW** | **18.5 mW** |
| 1.5 kΩ | 60.7 °C | 102 °C | 420 mW | 1.06 W | 12.3 mW |
| 2.2 kΩ (original) | 51.5 °C | 132 °C | 655 mW | 1.41 W | 8.4 mW |
| 3.3 kΩ | 41.6 °C | 296 °C | 1.97 W | 2.78 W | 5.6 mW |
| 4.7 kΩ | 30.1 °C | 361 °C | 2.49 W | 3.31 W | 3.9 mW |

- **1 kΩ is the knee.** At 50 °C it saves 309 mW in Q4 (655 → 346 mW) and
  39 °C of junction (132 → 93 °C) for +10 mW of USB-present static loss.
  That 10 mW is negligible against the 1.41 W the original 2.2 k burned at
  50 °C (0.94 W now) and the 300 mW MCU load.
- **470 Ω** buys another 6 °C at 50 °C and pushes the ceiling to 83.4 °C, but
  costs 39.2 mW on USB. It is the choice if the ambient can reach 70–80 °C.
- **1.5 kΩ** is the low-static compromise (12.3 mW) but only reaches 60.7 °C.
- **Above 2.2 kΩ is worse, not safer:** 3.3 kΩ crosses at 41.6 °C and 4.7 kΩ at
  30.1 °C, because the leakage lifts the gate too far.
- **85 °C / 2 A is still not covered.** Even 470 Ω is 4 °C short (Tj 154 °C at
  85 °C); a passive R1 cannot fix that case. Use the selector IC or an active
  gate pull-down.
- R1 is an 0805 (125 mW class), so 39 mW at 470 Ω is within rating. The limit
  is the static budget, not the resistor package.

## The USB/D1 path is not the failure driver

D1's forward loss *falls* with temperature (1087 mW at 0 °C → 828 mW at 50 °C →
645 mW at 85 °C) because the Schottky Vf has a negative temperature coefficient.
In the SMC footprint (45 °C/W) its first-order junction is 87 °C at 50 °C
ambient and 114 °C at 85 °C — hot but far from 150 °C. USB efficiency actually
*improves* with temperature (74.8 % at 0 °C → 77.3 % at 50 °C → 79.1 % at 85 °C)
while the battery path degrades.

The hot-plug inrush is the one thing that gets worse: the 50 ms USB plug pulls
**2.25 A at 0 °C, 2.62 A at 50 °C and 4.82 A at 85 °C**, because the collapsed
load rail lets the port capacitor charge harder. The 10 ms button surge falls
from 7.64 A to 6.47 A over the same range.

## Load-selector note: LM66200 or TPS2121 instead of Q3/Q4 + D1

Both TI parts are dual-input ideal-diode / power-mux devices that replace the
Q3/Q4 pair, D1, Rfb and the whole leakage-sensitive `VUSB` gate node. They keep
the battery reverse-protection Q1 and the button latch; the selector sits after
Q1 and on the USB input.

| | discrete Q3/Q4 + D1 | TPS2121 | LM66200 |
|---|---|---|---|
| Vin | 4.2 V battery / 5 V USB | **2.7–22 V** | 1.6–5.5 V |
| Imax | 2 A load (3 A diode) | **4.5 A** | 2.5 A |
| RDS(on) (typ) | ~69 mΩ per FET at 25 °C, rising with T | **56 mΩ** | **40 mΩ** |
| Selector loss at 2 A | 555 mW (25 °C), 675 mW (50 °C), 3071 mW (85 °C) | **224 mW** | **160 mW** |
| Quiescent | 0 | 300 µA (≈1.5 mW) | **1.32 µA (≈0.007 mW)** |
| Reverse blocking | D1 | yes | yes |
| Current limit / OV / priority | no | **adjustable 1–4.5 A, OV, PR1** | automatic highest-V only |
| Temperature | FET Tj 150 °C | −40…125 °C | −40…125 °C |
| Package | 2 × SOT-23 + SMC | VQFN-HR 2.5 × 2 mm | SOT-5X3 2.1 × 1.6 mm |
| LCSC | — | C485916 | C3235556 (≈ half the price) |

- **TPS2121 wins on voltage range, current headroom and protection features.**
  22 V input, 4.5 A, adjustable current limit, OV supervisor and priority pin
  make it the safe choice for a 2 A rail and for any 12 V re-target. 2 A is 44 %
  of its rating; 224 mW at 2 A is 2.5× better than the discrete pair at 25 °C
  and **13.7× better at 85 °C**.
- **But at 2 A the LM66200 is actually the lower-loss part** (40 mΩ → 160 mW vs
  56 mΩ → 224 mW), and its 1.3 µA quiescent current is 200× lower. It is also
  half the price and a smaller package. Its limits are the catch: 2.5 A leaves
  only 0.5 A of headroom at 2 A (80 % of rating), and 5.5 V leaves no margin for
  a 5.25 V USB rail or transients. Both parts share the same −40…125 °C rating,
  so "temperature limits" is not a differentiator.
- **Both are far better than the discrete solution** and both remove the
  failure mechanism entirely: no floating gate, no D1 reverse leakage, no
  temperature-dependent VGS collapse. If the 5.5 V / 2.5 A envelope is
  guaranteed, LM66200 is the cost/efficiency winner; otherwise TPS2121 is the
  robust winner. "TPS2121 is more efficient" is not a datasheet fact — it wins
  on headroom, not on RDS(on).

Datasheets: [TPS2121](https://www.ti.com/lit/ds/symlink/tps2121.pdf) ·
[LM66200](https://www.ti.com/lit/ds/symlink/lm66200.pdf) ·
[LCSC C485916 (TPS2121RUXR)](https://www.lcsc.com/datasheet/C485916.pdf).

If the discrete route must be kept, the fix is an active gate pull-down (do not
rely on the leakage/bleed divider). The stiff-gate result shows the payoff:
568 mW in the pair at 85 °C, Tj 121 °C, no collapse.

## Caveats

1. **The SS34 model's reverse leakage is the dominant uncertainty.** `Isr=0.2m`,
   `Nr=4` is a fitted floor, not a vendor model. At 25 °C it injects ≈0.52 mA
   into the gate, at 50 °C ≈1.18 mA and at 70 °C ≈1.98 mA. Measure V(VUSB) at
   50/70/85 °C on the bench before sign-off.
2. **Tj is first-order** (`Tamb + 125 °C/W · P`) and assumes 1 in² of 2 oz Cu.
   It ignores self-heating feedback, so it is optimistic; the 70 °C Tj 150 °C
   and 85 °C Tj 395 °C are projections at and beyond the rating, not measured
   junctions.
3. **Fixed 2 A sink** is a stress condition. A real regulator would fold back
   below 2.7 V and reduce the current; the 70 °C limit and 85 °C collapse are
   bounds.
4. **R1 is modelled as 1 kΩ to GND.** On the KiCad board R1 feeds the D2 LED,
   so below the LED forward voltage the branch is off and the bleed is R1
   alone — exactly the 05D configuration. Above the LED threshold the real
   bleed would be slightly stronger (better), so the model is conservative at
   high V(VUSB).

## Files and reproduce

- Deck: [`05D_overheating_performance_degradation.asc`](05D_overheating_performance_degradation.asc)
  (one SS34, no R13, R1 = 1 k, 2 A).
- Cases: [`sim/cases (archived)`](../../archive/cases_05D_sim.zip) — 72 generated `.cir` decks (14-point sweep,
  4 stiff, 54 R1).
- Data: [`results/05D_sweep.csv`](results/05D_sweep.csv),
  [`results/05D_summary.json`](results/05D_summary.json),
  [`results/05D_summary.md`](results/05D_summary.md).
- Plots: [`results/05D_gate_bias.png`](results/05D_gate_bias.png),
  [`results/05D_q4_tj.png`](results/05D_q4_tj.png),
  [`results/05D_limits.png`](results/05D_limits.png),
  [`results/05D_loss_breakdown.png`](results/05D_loss_breakdown.png),
  [`results/05D_efficiency.png`](results/05D_efficiency.png),
  [`results/05D_transients.png`](results/05D_transients.png),
  [`results/05D_selector.png`](results/05D_selector.png),
  [`results/05D_r1_tradeoff.png`](results/05D_r1_tradeoff.png).
- Generators: [`../../tools/gen_05D_cases.py`](../../tools/gen_05D_cases.py),
  [`../../tools/analyze_05D.py`](../../tools/analyze_05D.py),
  [`../../tools/make_05D_plots.py`](../../tools/make_05D_plots.py),
  [`../../tools/build_05D_report.py`](../../tools/build_05D_report.py).
- Report: [`../../Load decoupler and voltage source selector circuit - combined report.PDF`](../../Load%20decoupler%20and%20voltage%20source%20selector%20circuit%20-%20combined%20report.PDF).

Reproduce:

```powershell
.\tools\run_05D.ps1
```
