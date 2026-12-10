# Circuit 05C — split-load comparison

Two source-selector channels fed from the same Q1 / battery, loaded **one at a
time** so each sample point isolates a single load. `Rfb = 100 k`, single run,
25 °C, 1 A per node, 100 ms.

| | Reference — `Load` | Alternative — `Load2` |
|---|---|---|
| pair | Q3 (D = Q1S, S = MID1), Q4 (D = Load, S = MID1) | Q5 (D = MID2, S = Q1S), Q6 (D = MID2, S = Load2) |
| orientation | **common source** — the PCB arrangement | **common drain** — reversed |
| diode / cap | D1 SS34, Cout1 220 µF + 160 mΩ | D9 SS34, Cout2 220 µF + 160 mΩ |
| dummy | R2 **1 k, always on** | B3 **1 k gated with `loaden2`** |
| driven by | B1, 30 → 70 ms | B2, 35 → 55 ms |

`Load2`'s 1 k dummy is a behavioural source (`I = V(Load2)/1k · loaden2(t)`) so it
only loads the rail while that channel is driven; `Load`'s dummy stays a plain
resistor. Without the gate, the inactive `Load2` node was being fed through D9
(9.4 mW and 4.35 mA) and padded every USB-side number.

## Sequence

| t | event | window |
|---|---|---|
| 0 | standby | 0–10 |
| 10 | button, Q1 on | 10–20 |
| 20 | GPIO high, latched | 20–30 |
| 30 | **Load** on (1 A) | 30–35 |
| 35 | **Load2** on (1 A) | 35–50 |
| 40 | button released | |
| 50 | USB plugged | 50–55 |
| 55 | **Load2** off | 55–60 |
| 60 | USB removed | 60–70 |
| 70 | **Load** off | 70–75 |
| 75 | GPIO low, shutdown | 75–100 |
| 100 | end | |

The 5 ms offset makes the comparison fair: at 31 ms only `Load` is on, and at
56 ms `Load2` has been off for 1 ms, so both points carry **one load** through
the same battery path.

## Semiconductor loss at the five sample points (mW)

| state | Q1 | Q2 | Q3 | Q4 | D1 | **ref total** | Q5 | Q6 | D9 | alt total |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 standby | 0 | 0 | 0 | 0 | 0 | **0** | 0 | 0 | 0 | 0 |
| 21 latched (no load) | 0.0017 | 0.1151 | 0.0016 | 0.0016 | 1.5203 | **1.640** | 0 | 0 | 1.5207 | 1.521 |
| 31 Load battery | 62.65 | 0.1123 | 73.41 | 74.53 | 1.33 | **212.03** | 0 | 0 | 1.43 | 1.43 |
| 56 Load USB | 0.0000 | 0.1127 | 0.0000 | 0.0000 | 432.23 | **432.34** | 0 | 0 | 4.54 | 4.54 |
| 71 latched (no load) | 0.0020 | 0.1126 | 0.0018 | 0.0018 | 1.5203 | **1.638** | 0 | 0 | 1.5207 | 1.521 |

Q2 is 0.113 mW in every powered state — **0.05 %** of the battery-state total, so
your guess was right: it is real but irrelevant when summed.

## Power delivered by each source

Instantaneous at the sample points:

| state | P battery | P USB | delivered to Load | efficiency |
|---|---|---|---|---|
| 1 standby | 0 | 0 | 0 | — |
| 21 latched (no load) | **23.93 mW** | 0 | 0 | — |
| 31 Load battery | **4117.9 mW** | 0 | 3.889 W | **94.9 %** |
| 56 Load USB | 0.18 mW | **4825.8 mW** | 4.210 W | **87.2 %** |
| 71 latched (no load) | 24.29 mW | 0 | 0 | — |

Window averages (mW):

| window | P battery | P USB | ref-channel semis | alt-channel semis |
|---|---|---|---|---|
| idle 0–10 | 0 | 0 | 0.00 | 0.00 |
| latched 20–30 | 23.99 | 0 | 1.64 | 1.52 |
| Load batt 30–35 | **4036.2** | 0 | 206.56 | 1.53 |
| both batt 35–50 | **8001.0** | 0 | 405.14 | 152.33 |
| both USB 50–55 | 96.88 | **8785.7** | 433.17 | 429.96 |
| Load USB 55–60 | 0.18 | **4910.9** | 437.97 | 8.58 |
| Load batt 60–70 | **4028.4** | 28.45 | 210.22 | 1.90 |
| latched 70–75 | 108.62 | 0 | 2.73 | 1.62 |
| off 75–100 | 0.14 | 0 | 1.44 | 1.44 |

Power balance at 31 ms, checked term by term: battery delivers **4.1179 W**, and
Load 3.8888 + R2 0.0151 + Q1 0.0627 + Q3 0.0734 + Q4 0.0745 + Q2 0.0001 +
D1 0.0013 + D9 0.0014 + L1 ESR 0.0010 = **4.1171 W**. The gate network is only
78 µW (28 µA through Rfb).

**The comparison that matters:** one 1 A load costs **4.118 W from the battery**
(213 mW of semiconductor loss, 94.9 % efficient at the output) but **4.826 W from
USB** (432 mW in D1 alone, 87.2 % efficient) — the SS34 and the cable together
burn about 0.62 W where the battery path burns 0.21 W.

## Events

| event | value |
|---|---|
| 10 ms button surge | 9.80 A peak, 1.855 mC, 0.837 mJ in the cap ESR |
| 50 ms USB in | 2.328 A peak I(V2), Ibatt min −0.065 A |
| 60 ms USB out | 1.005 A peak Ibatt, −0.168 A back-charge, V(Load) min 3.8887 V |
| 75–100 ms decay | 4.1985 → 3.9128 V, **11.43 mV/ms** (τ ≈ 0.35 s) |
| battery energy 0–100 ms | **0.1887 J** (52.4 µWh) |

## Notes

- **Rfb is a model-only element**, not on the BOM: 100 k from the output to the
  `VUSB` gate node. At 100 k it injects 27 µA against ≈0.95 mA of D1/D9 reverse
  leakage, so the gate sits at 1.05 V (Vgs ≈ −2.7 V). 1 MΩ changes the channel
  loss by 0.5 %; omitting it changes nothing measurable.
- **Parasitics**: battery 100 nH / 100 mΩ (30Q + 15 cm wires), USB 1 µH /
  300 mΩ (1.5 m cable), Cout 220 µF + 160 mΩ each (KNSCHA 189RV0019, C7471881).
- **The schematic carries 75 `.meas` lines** covering the five states and the
  per-device powers; the analyser derives everything else from the `.raw`.

## Caveats

1. At 56 ms **D9 still charges Cout2** (16 mA, because `Load2` was left low at
   55 ms), which inflates the USB power by ~70 mW at that instant. It decays
   within a few ms; the 57–60 ms slice is the settled value.
2. The **latched-state 1.6 mW is model leakage** (1.52 mW in D1 + 1.52 mW in D9
   = the SS34 `Isr = 0.2m` floor). A real SS34 leaks less at 25 °C.
3. The decay is now set by the single `Load` dummy (1 k) sharing charge with
   both 220 µF, hence 11.4 mV/ms rather than the 20 mV/ms of the two-dummy run.

## 05C report 11 Nov 2026 — 1 A/25 °C, 2 A/50 °C, 2 A/85 °C, boundaries and order

The v9 deck is the 1 A / 25 °C baseline with 100 mΩ/100 nH cell and
300 mΩ/1 µH cable. The update keeps those nominal values, adds the
50–150 mΩ / 100–300 nH cell band and the 150–450 mΩ / 0.5–1.5 µH cable
band, and adds a stiff-gate variant so the PMOS order can be compared
without the leakage-sensitive VUSB bias. Full sequence cases now use a
fixed current sink so a 2 A test still carries 2 A when the rail
collapses.

| Case | Path | V(Load) | PMOS | D1 | Total semi. | Efficiency |
|---|---|---:|---:|---:|---:|---:|
| 1 A / 25 °C | battery | 3.889 V | 210.7 mW | 1.3 mW | 212.0 mW | 92.2 % cell |
| 1 A / 25 °C | USB | 4.210 V | 0.1 mW | 432.2 mW | 432.3 mW | 81.9 % 5 V |
| 2 A / 25 °C | battery | 3.563 V | 870.1 mW | 1.1 mW | 871.2 mW | 84.7 % cell |
| 2 A / 25 °C | USB | 3.807 V | 0.1 mW | 961.6 mW | 961.7 mW | 74.8 % 5 V |
| 2 A / 50 °C | battery | 3.214 V | 1565.4 mW | 1.0 mW | 1566.4 mW | 76.8 % cell |
| 2 A / 50 °C | USB | 3.872 V | 0.1 mW | 831.5 mW | 831.6 mW | 76.1 % 5 V |
| 1 A / 85 °C | battery | 2.570 V | 1525.4 mW | 0.0 mW | 1525.4 mW | 61.3 % cell |
| 1 A / 85 °C | USB | 4.370 V | 0.1 mW | 270.9 mW | 271.0 mW | 84.8 % 5 V |
| 2 A / 85 °C | battery | 2.106 V | 3778.7 mW | 0.1 mW | 3778.8 mW | 50.2 % cell |
| 2 A / 85 °C | USB | 3.963 V | 0.1 mW | 647.8 mW | 647.9 mW | 77.8 % 5 V |

The accepted ambient limit is 50 °C. At 2 A / 50 °C Q4 is 784 mW and its
first-order Tj is 148 °C against the 150 °C rating; D1 on USB is 832 mW,
87 °C in the SMC footprint (45 °C/W) or 112–133 °C in SMA (75–100 °C/W).
2 A / 50 °C is therefore a thermal risk and is not qualified; 1 A / 50 °C is
safe (Q4 67 °C, D1 66–87 °C).

**Bench note.** The model's SS34 reverse leakage is a floor. The 05C deck
reverse-biases both D1 and D9, but the production board holds only D1; the
VUSB divider and the Q4/Q5 gate bias are therefore different. Bench VUSB at
50 °C is expected to be higher than simulated, so the 50 °C failure will be
worse; treat the 148 °C Q4 and 87–133 °C D1 estimates as optimistic.

At 2 A / 85 °C — above the limit — the passive VUSB gate bias collapses:
VUSB rises to 2.14 V, Q3/Q4's VGS is −1.43 V, Q4 drops 1.46 V and dissipates
2.92 W. The first-order Q4 junction temperature is ≈450 °C (RθJA = 125 °C/W);
the point is a registered failure mode, not a usable operating point. The USB
path is better (648 mW in D1, 1.46 W in the 300 mΩ cable) but still hot.

**Order comparison.** With a stiff gate the two orders are identical:
126.5 mW vs 126.5 mW at 1 A / 25 °C and 566.2 mW vs 566.2 mW at
2 A / 85 °C. With the real gate at 85 °C the common-drain pair is
21–22 % lower (1 A: 1197.9 → 944.2 mW; 2 A: 3162.4 → 2453.6 mW) because
Q6's forward body diode takes over; it is still not acceptable. At 50 °C the two
orders still match (165.3 mW at 1 A, 696.2 mW at 2 A), so the 21–22 % gain is an
85 °C post-collapse effect, not a general high-temperature advantage. Keep the
PCB common-source order for 1 A / 25 °C and 1 A / 50 °C and fix the gate drive
above 50 °C.

**Boundary sensitivity.** 50 → 150 mΩ cell costs 2.3 efficiency points at
1 A / 25 °C (93.3 → 91.0 %) and 4.6 points at 2 A / 85 °C (52.5 → 47.9 %);
the PMOS loss at 2 A / 85 °C stays at 3.77–3.78 W because the collapse
sets it. 150 → 450 mΩ cable costs 7.9 points at 1 A / 25 °C
(85.5 → 77.6 %) and 13.6 points at 2 A / 85 °C (84.4 → 70.8 %). The 10 ms
surge falls from 12.1 A to 8.2 A over the cell band; the 50 ms inrush at
2 A / 85 °C falls from 9.1 A to 4.5 A over the cable band.

Report: [`../../Load decoupler and voltage source selector circuit - combined report.PDF`](../../Load%20decoupler%20and%20voltage%20source%20selector%20circuit%20-%20combined%20report.PDF)

Files: [`results/05C_update_summary.json`](results/05C_update_summary.json),
[`results/05C_update_benchmark.csv`](results/05C_update_benchmark.csv),
[`results/05C_update_order.csv`](results/05C_update_order.csv),
[`sim/cases (archived)`](../../archive/cases_05C_sim.zip),
[`../../tools/gen_05C_cases.py`](../../tools/gen_05C_cases.py),
[`../../tools/analyze_05C_update.py`](../../tools/analyze_05C_update.py),
[`../../tools/make_05C_update_plots.py`](../../tools/make_05C_update_plots.py),
[`../../tools/build_05C_report.py`](../../tools/build_05C_report.py).

The 2 A / 85 °C result assumes the SS34 model's reverse-leakage floor
(Isr = 0.2 mA, Nr = 4); it is conservative. Verify the hot leakage and
VUSB on the bench before treating the 85 °C numbers as sign-off data.

## Revision history

- **v1** GPIO off before USB off; 70–100 ms was a brownout.
- **v2** 0.5 ms tanh load enable → 2 µs edge.
- **v3** sequence reordered, dummy loads added.
- **v4** 10 nH cable inductance, Rfb fixed at 100 k.
- **v5** physical cable model (1 µH USB) with matching resistances.
- **v6** L1 = 100 nH / 100 mΩ; surge analysis and A/B loss comparison.
- **v7** 160 mΩ ESR on both output caps.
- **v8** split-load sequence; reference redefined as Q3/Q4 + D1 on `Load`.
- **v9** `Load2`'s dummy gated with its load, source-power accounting
  added to the state and window tables.
- **v10 (11 Nov 2026)** boundary bands, stiff-gate order comparison,
  fixed-sink 55/70/85 °C and 2 A stress cases.
- **v11** restored the two schematic notes lost by the v8 rebuild — the
  cell/cable block at `TEXT 480 560` and the step list at `TEXT -160 -336`
  (rewritten for the 12-step split-load sequence). The v8 rebuild truncated the
  `.asc` at the first `TEXT -1216 -160`, which is where those notes sat.

## Files

- Deck: [`05C_drain_source_benchmark.asc`](05C_drain_source_benchmark.asc)
- Measurements: [`results/05C_drain_source_benchmark.log`](results/05C_drain_source_benchmark.log)
- Analysis dump: [`results/05C_analysis.txt`](results/05C_analysis.txt)
- State / loss / power CSV: [`results/05C_states.csv`](results/05C_states.csv)
- Sequence currents: [`results/05C_battery_current.png`](results/05C_battery_current.png)
- Both swaps: [`results/05C_mode_swap.png`](results/05C_mode_swap.png)
- Shutdown and decay: [`results/05C_shutdown_decay.png`](results/05C_shutdown_decay.png)
- Channel loss comparison: [`results/05C_pmos_loss_AB.png`](results/05C_pmos_loss_AB.png)
- Raw waveform: deleted at publication; rerun the 05C `.asc` to regenerate it.
- Analyser: [`../../tools/analyze_05C.py`](../../tools/analyze_05C.py)

Reproduce:

```powershell
& "$env:LOCALAPPDATA\Programs\ADI\LTspice\LTspice.exe" -b .\05C_drain_source_benchmark.asc
python ..\..\tools\analyze_05C.py
```
