# Readable PMOS decoupler — autonomous, low standby

`Readable PMOS decoupler.asc` is the new clean two-transition bench:
battery first, USB at 1 ms, 150 ms of USB, unplug at 151 ms.
`Readable headroom.asc` is the matching 12-step headroom bench.
The previous layout is kept as `Unreadable PMOS decoupler.asc` for
comparison; it is not the current design.

## Readability

The current sheet is 1400 × 1200 with four clear regions:

- **Power stage** across the top: `V1` -> `M1`/`M2` -> `D1` -> `B1`/`Cout`.
- **USB input** lower left: `S1`, `Cport`, `V2`, `Vplug`.
- **Control** right: `Q1`, `D2`, `Rbase`, `Q2`, `RpdX`, `RpuG`, `Rg`.
- **Notes and SPICE directives** bottom, in a 16 px grid with no overlap.

Every value has an explicit `WINDOW` position outside its symbol body.
`B1` uses `.func IloadUV(x)` so the symbol shows a short expression,
and the long `Vplug` PWL is hidden (its 1 ms / 151 ms timing is in a
note). The KiCad file `kicad_readable_reference.kicad_sch` is the
initial circuit without the BJT/Zener improvement; it guided the
left-to-right power path and adjacent-value style, not the netlist. It
was not modified.

## BOM / topology

| Ref | Part | Note |
|---|---|---|
| M1, M2 | **AO3401A**, P-ch −30 V / −4 A, SOT-23 | LCSC **C15127** (AOS) |
| D1 | SS34, 40 V / 3 A Schottky, SMA | LCSC C8678 |
| Q1 | BC558 PNP, TO-92 | VUSB-loss comparator |
| D2 | **BZX84C4V0**, 4.0 V Zener, SOT-23 | base reference |
| Rbase | 10 kΩ | VUSB -> Q1 base |
| Q2 | 2N7002 NMOS, SOT-23 | gate sink |
| RpdX | 1 kΩ | holds X low when Q1 is off |
| RpuG | **1 MΩ** | holds G high when Q2 is off |
| Rg | **10 MΩ** | G fail-safe / bleed |
| Rfb | 1 kΩ | ties VUSB toward Load after unplug |
| B1 | 1 A sink, 2.7 V knee | firmware UVLO at 3.2 V |
| Cout | 220 µF | strip input capacitance |

### How the control works

```
VUSB --- Rbase 10k --- Q1 base (VBASE) --- D2 4.0V --- GND
  |                       |
  +--- Q1 emitter         +--- Q1 collector --- X --- RpdX 1k --- GND
                              |
                             Q2 gate = VUSB, source/bulk = X, drain = G
                              |
                         RpuG 1M to VUSB; Rg 10M to GND
```

- **USB present.** `D2` clamps the base at 4.0 V; the PNP emitter is at
  VUSB ≈ 4.9 V, so Q1 turns on and pulls X high. Q2's gate-source
  voltage collapses; Q2 turns off, and RpuG holds G high. The main PMOS
  pair is off.
- **USB absent.** Q1 turns off; RpdX pulls X low. Q2's gate is at VUSB
  (the load node through Rfb), so VGS is positive and Q2 turns on,
  pulling G low. The main PMOS pair turns on and the battery supplies
  the load.

The base current comes from **VUSB through Rbase**, not from a Vbatt
divider. At 4.2 V storage the Zener is only at the knee; there is no
200 µA divider.

## Static current draw and shelf life

### Old 1 k / 20 k divider

| Item | At 4.2 V |
|---|---:|
| Rbt/Rbb divider (1 k + 20 k) | 200 µA |
| RpuG 10 k + Q2/RpdX while main is on | ~385 µA |
| **Total** | **~585 µA** |

2000 mAh / 0.585 mA ≈ **3,420 h ≈ 142 days** (~4.7 months) to empty,
before self-discharge. That is not acceptable for a stored pack.

### New Zener bias

| Item | At 4.2 V storage |
|---|---:|
| D2 4.0 V + Rbase 10 k (Zener knee) | ~20 µA |
| RpuG 1 M + Q2/RpdX (G low, main on) | ~8 µA |
| Rg 10 M | ~0.4 µA |
| **Total** | **~28 µA** |

2000 mAh / 0.028 mA ≈ **71,400 h ≈ 8.1 years** (circuit alone). The
battery's own self-discharge (roughly 2 %/month, ~55 µA average) will
dominate; a practical stored shelf is still in the **2–3 year** range,
but the circuit is no longer the limiting factor.

At USB present the Zener/Rbase draw comes from **USB**, not the battery
(~100 µA); the battery current during USB is ~0 in the transition run.

The tradeoff is RpuG = 1 MΩ: the final gate-high level is set by the
1 M / 10 M divider at ~0.91 × VUSB ≈ 4.45 V, so the main PMOS is off.
The Q2 body diode provides a fast gate pull-up at plug-in; the 1 M only
sets the final level, so the observed battery-current handover is still
~1.5 µs. If a faster hard pull-up is preferred, use RpuG = 100 kΩ
(~40 µA, ~3.8 years circuit-only); the Q2 body diode already makes the
edge fast.

## Two transitions

[Readable PMOS decoupler.asc](<Readable PMOS decoupler.asc>) starts with
the battery supplying 1 A, closes `S1` at **1 ms**, holds USB for
**150 ms**, and opens `S1` at **151 ms**. V_Batt = 4.2 V.

| Quantity | 25 °C | 85 °C |
|---|---:|---:|
| Initial V(Load) / I(V1) | 4.0462 V / 1.000022 A | 4.0356 V / 1.000025 A |
| `t_plugin` (I(V1) > −0.05 A) | 1.0015 ms | 1.0014 ms |
| V(Load) during USB | 4.4698 V | 4.6290 V |
| USB current during USB | 1.0202 A | 1.0292 A |
| Battery current during USB | ~0 | ~0 |
| `t_unplug` (I(V1) < −0.05 A) | 151.0386 ms | 151.0534 ms |
| `t_batt` (I(V1) < −0.9 A) | 151.1149 ms | 151.1350 ms |
| V(Load) after unplug | 4.0462 V | 4.0356 V |
| V(VUSB) after unplug | 4.0382 V | 4.0349 V |
| V(G) after unplug | 0.0040 V | 0.0041 V |
| V(Load) minimum at either transition | 4.0462 V | 4.0356 V |

- The battery current is 1 A before plug-in, ~0 during USB, and 1 A
  after unplug.
- The load moves 4.046 → 4.470 V at plug-in and back at unplug. The
  minimum at either edge is the battery level; **no brownout at 1 A**.
- The 150 ms wait is visible; `t_unplug − t_plugin` is ~150.037 ms.
- The USB current is ~1.02 A because the Q1/RpdX/Zener bias is supplied
  from USB, not the battery.

![Two transitions](results/readable_transitions.png)

The `.meas` log is [results/readable_transitions.log](results/readable_transitions.log).

## Battery headroom

[Readable headroom.asc](<Readable headroom.asc>) steps
V_Batt = 3.2 / 3.7 / 4.2 V, I_Load = 1 / 2 A, 25 / 85 °C.

| V_Batt | 1 A, 25 °C | 2 A, 25 °C | 1 A, 85 °C | 2 A, 85 °C |
|---:|---:|---:|---:|---:|
| 3.2 V | **3.030 V / 0.999 A** | 2.866 V / 1.930 A | **3.015 V / 0.998 A** | 2.843 V / 1.892 A |
| 3.7 V | 3.539 V / 1.000 A | 3.375 V / 2.000 A | 3.527 V / 1.000 A | 3.350 V / 2.000 A |
| 4.2 V | **4.046 V / 1.000 A** | **3.890 V / 2.000 A** | **4.036 V / 1.000 A** | **3.868 V / 2.000 A** |

At the **3.2 V firmware UVLO** the 1 A load is full at 3.03 V. The
2 A / 3.2 V point is 2.87 V, below the 2.9 V sink minimum, and only
1.93 A; the 2 A headroom is valid at 3.7 V (3.38 V) and 4.2 V (3.89 V).
The 1 A firmware cap is the intended operating point.

![Battery headroom](results/readable_headroom.png)

The headroom log is [results/readable_headroom_25_85.log](results/readable_headroom_25_85.log).

## Caveats

- **D2 is a 4.0 V Zener at the knee.** Its 4.2 V current is the ~20 µA
  estimate and is tolerance-dependent. Measure the actual Zener at
  4.2 V; a 4.3 V part would reduce standby but raise the USB threshold.
- **The Zener base reference sets the USB threshold at ~4.7 V.** The
  4.9 V USB source has margin; a weak USB source below 4.7 V could fail
  to turn Q1 fully on. The transition uses 4.9 V.
- **VUSB floats after unplug** at ~4.04 V (25 °C) / 4.03 V (85 °C). Rfb
  ties it to Load; the Q2 gate stays high. A TVS/bleeder can be added
  only after checking it does not pull Q2 below threshold.
- **RpuG 1 MΩ** lowers standby but relies on the Q2 body diode for the
  fast gate pull-up. If the body diode is not acceptable in a particular
  layout, use 100 kΩ and accept the higher standby.
- **SS34 thermal**: ~0.42 W at 1 A, ~0.94 W at 2 A. The 1 A firmware
  cap is what makes the SMA package comfortable.
- **Models are fitted, not vendor.** The AO3401A RDS(on) matches the
  datasheet at −4.5 V / −10 V; the SS34 reverse leakage, Zener knee, and
  2N7002 Vth are the main uncertainties.
- The **KiCad reference** still has the initial circuit (Q3/Q4 + D9 +
  R13) and lacks the BC558/Zener/2N7002 control. It is the fabrication
  reference to update, not a finished netlist.

## Files

| File | Purpose |
|---|---|
| `Readable PMOS decoupler.asc` | Clean two-transition bench, 4.2 V / 1 A |
| `Readable headroom.asc` | 12-step headroom bench, 3.2/3.7/4.2 V, 1/2 A |
| `Unreadable PMOS decoupler.asc` | Previous layout, kept for comparison |
| `kicad_readable_reference.kicad_sch` | KiCad initial-circuit reference, untouched |
| `models/AO3401A.lib` | AO3401A VDMOS model + worst-case variant |
| `models/2N7002.lib` | 2N7002 model |
| `models/BC558.lib` | BC558 PNP (and BC547 NPN for the older bench) |
| `models/SS34.lib` | SS34 Schottky model |
| `results/readable_transitions.png` | Two-transition plot |
| `results/readable_transitions.log` | Transition `.meas` output |
| `results/readable_headroom.png` | Battery headroom plot |
| `results/readable_headroom_25_85.log` | Headroom `.meas` output |
| `tools/fit_models.py` | Refit AO3401A/SS34 from CSV setpoints |

## Recommended next checks

1. **Measure D2 at 4.2 V.** The 20 µA standby and the USB threshold both
   depend on the Zener knee.
2. **Repeat the two-transition run at 3.2 V / 1 A and cold.** Check the
   load minimum and the Q2 body-diode behaviour.
3. **AO3401A RDS(on) at −2.5 V / −3.0 V** on real parts.
4. **SS34 reverse leakage** at the actual junction temperature; it sets
   the VUSB float and Q2 gate.
5. **KiCad update**: add BC558 + 4.0 V Zener + Rbase 10 k + 2N7002 +
   RpuG 1 M + Rg 10 M to the Q3/Q4/D9 block.
