# Improved PMOS decoupler — 1 A, BC558 active gate shunt

This is the updated comparison bench for the original `PMOS decoupler.asc`.
The original schematic is left untouched. The new bench is
`Improved PMOS decoupler.asc`.

The physical semiconductors are the ones on hand:

| Ref | Part | LCSC | Package |
|---|---|---|---|
| M1, M2 | XNRUSEMI XR5P04, P-ch 40 V / 5 A | C42456992 | SOT-23 |
| D1 | MDD SS34, 40 V / 3 A Schottky | C8678 | SMA |
| Q1 | BC558 PNP | — | TO-92 |
| Q2 | BC547 NPN (level shifter) | — | TO-92 |

The LTspice models in `models/` are simplified / fitted models, not
vendor models. They are adequate for this handover study, but should be
replaced by vendor or measured models before sign-off.

---

## Why the BC558 needs the BC547

A single PNP with its emitter on the 5 V gate/VUSB node and its base
driven directly by a 3.3 V GPIO **does not turn off**. With the base at
3.3 V and the emitter at 5 V, the emitter-base junction is forward
biased, so the PNP stays on and sinks ~33 mA from the USB source even
when USB is present. A 3.3 V GPIO cannot pull the base up to the emitter.

The fix is a small NPN level shifter:

```
VUSB/gate ----+---- Q1 emitter (BC558 PNP)
              |         |
             R1        Q1 collector -> GND
              |         |
             GND       Q1 base (QB)
                          |
             Rbe 10k ----+---- Q2 collector (BC547 NPN)
                          |
                         Q2 emitter -> GND
                          |
                         Q2 base -- Rg 10k -- GPIO (3.3 V)
```

- **GPIO low**: Q2 off; Rbe pulls Q1's base to the emitter; Q1 off.
  The gate is held high by USB; the main PMOS is off. This is the USB
  state.
- **GPIO high**: Q2 on, pulling Q1's base low; Q1 on, sinking the
  gate/VUSB node. The main PMOS turns on and the battery supplies the
  load. This is the battery state.

So the firmware logic is **low = USB / main off, high = battery / main
on**. The GPIO only drives Q2's base; Q2 handles the 5 V level shift.

The original 10 kΩ gate pull-down had to fight the SS34 reverse
leakage. Q1 now sinks that leakage directly: 0.38 mA at 25 °C and
5.0 mA at 85 °C in this model. The gate stays at ~0.6 V, and the
XR5P04 is fully enhanced.

---

## Bench details

- `S1` opens at **1 ms** (the `Vplug` PWL goes 1 V → 0 V). While open,
  the 5 V source is physically disconnected: it can source but cannot
  sink.
- The firmware GPIO goes **low → high at 1.001 ms** (1 µs after the
  unplug). A real firmware reaction time adds to the droop; see below.
- `Cport` is **10 nF**. Raise it to 100 nF / 1 µF to see the
  port-capacitance penalty.
- `B1` is a **1 A** current sink with a soft **2.9 V** UVLO knee.
  `Cout` is **220 µF**, representing the strip/driver input capacitance.
- `R1 = 10 kΩ` (gate/VUSB bleeder and fail-safe), `Rbe = 10 kΩ`,
  `Rg = 10 kΩ`.
- Temperature is stepped **25 °C / 85 °C**. The `.temp` step makes the
  diode leakage temperature-dependent; it is not a self-heating
  calculation.

Run the `.asc` normally. The `.meas` results appear in the SPICE error
log. The two-step table is:

| Temp | V(Load) before | I(V1) before | V(Load) after | I(Load) after | Gate/VUSB after | Q1 base | I_C(Q1) | Battery takeover |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 25 °C | 4.472 V | ~0 A | **4.021 V** | **1.000 A** | 0.638 V | 0.003 V | 0.385 mA | 1.127 ms (127 µs after unplug) |
| 85 °C | 4.632 V | ~0 A | **4.002 V** | **1.000 A** | 0.607 V | 0.004 V | 5.006 mA | 1.148 ms (148 µs) |

`I(V1)` before the event is 7.8 pA / 17.7 nA in the model — i.e. the
battery is not drained while USB is present. The full LTspice log is
`results/improved_1A_bc558_25_85.log`.

![1 A BC558 handover](results/improved_1A_bc558_handover.png)

The load voltage falls from the USB value (4.47 V at 25 °C, 4.63 V at
85 °C) to ~4.0 V on battery over ~130–150 µs. The 2.9 V UVLO line is
not approached. That is the accepted brownout during switching.

---

## What the numbers mean

- **The BC558 shunt solves the leakage problem.** At 85 °C the model's
  SS34 reverse current is ~5 mA. Q1 sinks 5.0 mA and the gate stays at
  0.607 V. The original passive 1 kΩ pull-down could not do this; the
  gate rose to 2.46 V and the load browned out.
- **The load stays at 1 A.** `I(B1)` is 0.99998 A at both temperatures;
  the final load voltage is 4.02 V / 4.00 V, above the 2.9 V UVLO.
- **The gate is at ~0.6 V, not 0 V.** That is the BC558 collector
  saturation voltage at this current. `VGS ≈ −3.5 V`, so the XR5P04 is
  enhanced; its `RDS(on)` is ~75 mΩ per FET and the total drop at 1 A
  is ~0.15 V. Reducing Rbe or increasing Q1's base drive would lower
  the gate further, but there is no need at 1 A.
- **Q1 dissipation is small**: ~0.25 mW at 25 °C and ~3 mW at 85 °C.
  The BC558's 500 mW rating is far away.
- **The USB source supplies 1.0005 A** before the event (1 A load plus
  R1/Rbe), not the battery. After the event the battery supplies
  1.0005 A. The USB source is disconnected.

### 1S battery headroom

At 1 A the battery path ends at ~4.02 V with a 4.2 V battery. At 3.7 V
it is roughly 3.5 V; at 3.0 V roughly 2.8 V. The 2.9 V UVLO means the
firmware will shut down before the sink is asked to run below its
minimum. If the strip needs more than ~3.5 V, a 1S cell is still
marginal at 1 A; a lower-RDS(on) FET or a boost would be needed. The
XR5P04 is comfortable at 1 A, unlike the earlier 2 A case.

### SS34 at 1 A

The model's forward drop at 1 A is ~0.42 V, so the SS34 dissipates
~0.42 W. With RθJA ≈ 70 °C/W that is ~29 °C above ambient: ~54 °C
junction at 25 °C ambient, ~114 °C at 85 °C ambient. That is within
the 125 °C rating but still hot; the 85 °C `.temp` run is an isothermal
85 °C junction, not a self-heating calculation. At 2 A the same diode
was at ~0.94 W and over its thermal limit in a hot enclosure. The 1 A
firmware cap is what makes the SS34 viable here.

### Firmware / fail-safe

- The firmware must drive GPIO **high** to use the battery. If the MCU
  is unpowered, in reset, or the GPIO floats, Q2 and Q1 are off and the
  main PMOS is off. That is fail-safe **off**, not fail-safe battery.
- If the MCU is powered from the battery/load, it can drive the GPIO
  immediately after power-up. The 220 µF load capacitor holds the rail
  during a short boot; if the boot is longer than ~200 µs at 1 A, the
  rail will droop. Consider a hardware VUSB-loss interrupt or a
  comparator if the firmware cannot react quickly.
- The GPIO reaction time is modeled as 1 µs. A real 100 µs delay adds
  ~0.45 V of droop at 1 A / 220 µF; that is still above 2.9 V from a
  4.2 V battery.
- Add a pull-down on the GPIO (e.g. 10 kΩ) so a floating pin means
  “battery off”. If the MCU's GPIO is 5 V instead of 3.3 V, Q2's base
  current is higher; add a series resistor to keep it safe.

---

## Passive 2 A comparison (why the BC558)

The earlier passive version of this bench used a 10 kΩ / 1 kΩ / 220 Ω
gate pull-down and a 2 A load. The results were:

| Rgate | 25 °C | 85 °C |
|---:|---|---|
| 220 Ω | 3.868 V / 2.000 A, gate 0.118 V | 3.729 V / 1.999 A, gate 1.040 V |
| 1 kΩ | 3.843 V / 2.000 A, gate 0.511 V | 2.741 V / 0.140 A — brownout |
| 10 kΩ | 2.766 V / 0.175 A — brownout | 2.612 V / 0.040 A — brownout |

The 10 kΩ failed even at 25 °C because the SS34 leakage held the gate
at ~2.4 V. The 1 kΩ worked at 25 °C but failed at 85 °C. The 220 Ω
worked at both, but drew 22.7 mA continuously from USB and still left
the gate at ~1 V at 85 °C. The BC558 + BC547 sinks the same leakage
with 0.38 mA / 5 mA and keeps the gate at ~0.6 V, so it is the better
solution for a 1 A design. The old 2 A plot and log are kept as
`results/passive_2A_handover.png` and `results/passive_2A_25_85.log`.

---

## Models and fitter

### `models/XR5P04.lib`

A p-channel VDMOS fit to the XR5P04 datasheet:

- `VGS(th) = −1.6 V` (typ; min −1.0, max −2.5)
- `RDS(on) = 47 mΩ @ −10 V`, `62 mΩ typ / 88 mΩ max @ −4.5 V`
- `Ciss = 869 pF`, `Coss = 94 pF`, `Crss = 69 pF`
- `Qg = 17.3 nC @ −10 V`

It reproduces ~47 mΩ at −10 V and ~62 mΩ at −4.5 V in a DC check.
A worst-case variant `XR5P04_WC` (`Vth = −2.5 V`, `RDS(on) = 88 mΩ`)
is included.

### `models/SS34.lib`

A simple Schottky model:

- `VF ≈ 0.39 V @ 0.5 A`, `≈ 0.53 V @ 3 A`
- reverse leakage floor ~0.2 mA at 25 °C, scaled with temperature
- `CJ ≈ 250 pF`

The reverse leakage is the critical parameter for the gate node. The
datasheet gives **0.5 mA max at 25 °C and 5 mA max at 125 °C** at 40 V.
The model's `Isr/Nr` is an approximation; verify against the real diode,
especially at the actual junction temperature.

### `models/BC558.lib`

Simplified BC558 PNP and BC547 NPN models based on the BC557B/BC547B
process parameters from LTspice's `standard.bjt`, with internal
RB/RC/RE set to zero for robust switching convergence.

- BC558: `VCEO = −30 V`, `IC(max) = −100 mA`, `Ptot = 500 mW`,
  `hFE(B) = 200…450`.
- BC547: `VCEO = 45 V`, `IC(max) = 100 mA`.

These are **not vendor models** and are not intended for noise or
high-frequency work. For production, use the NXP/onsemi BC558/BC547
SPICE models if available.

### `tools/fit_models.py`

A NumPy-only fitter for the MOSFET and diode models. It fits the
linear-region `RDS(on)` of the MOSFET and the forward `IF-VF` of the
diode (with optional reverse points). Example:

```powershell
python tools/fit_models.py mosfet examples/xr5p04_id_vds.csv `
  --name XR5P04 --vto 1.6 --ciss 869p --coss 94p --crss 69p `
  --out models/XR5P04_fit.lib

python tools/fit_models.py diode examples/ss34_forward.csv `
  --reverse-csv examples/ss34_reverse.csv `
  --name SS34 --out models/SS34_fit.lib
```

`--vto` is the datasheet threshold magnitude. RDS(on) alone cannot
determine both `VTO` and `KP` uniquely, so the script fixes `VTO` and
fits `KP` and the fixed series resistance.

The example fit outputs are kept as `models/XR5P04_fit.lib` and
`models/SS34_fit.lib` for reference. The `.asc` uses the hand-fitted
`XR5P04.lib` / `SS34.lib`, which match the datasheet `RDS(on)` at
−4.5 V more closely. The BJT models are not generated by this script.

---

## Files

| File | Purpose |
|---|---|
| `Improved PMOS decoupler.asc` | New 1 A BC558 bench: source-only USB port, XR5P04/SS34, BC558 + BC547, `.step` temperature, `.meas` |
| `models/XR5P04.lib` | XR5P04 VDMOS model + worst-case variant |
| `models/SS34.lib` | SS34 Schottky model |
| `models/BC558.lib` | BC558 PNP and BC547 NPN models |
| `tools/fit_models.py` | Refit XR5P04/SS34 models from CSV setpoints |
| `examples/*.csv` | Example setpoints for the fitter |
| `results/improved_1A_bc558_handover.png` | 1 A load / gate waveforms, 25 °C and 85 °C |
| `results/improved_1A_bc558_25_85.log` | LTspice `.meas` output for the 1 A BC558 run |
| `results/passive_2A_handover.png` | Historical passive 2 A comparison plot |
| `results/passive_2A_25_85.log` | Historical passive 2 A `.meas` output |
| `PMOS decoupler.asc` | Original 500 mA / 100 Ω project, unchanged |

---

## Recommended next measurements

1. **BC558 base drive / hFE** at the real collector current (0.4–5 mA).
   The model uses BF=300; the BC558 B group is 200–450, so the gate
   voltage will shift slightly. The circuit has margin at 0.6 V.
2. **SS34 reverse leakage** at 2–5 V and the actual junction
   temperature. This is what the BC558 is sinking; the model's 5 mA at
   85 °C is the key number to verify.
3. **Firmware GPIO timing** after VUSB loss. The bench uses 1 µs; a
   real 100 µs adds ~0.45 V droop at 1 A / 220 µF.
4. **LED strip UVLO and input capacitance.** The 2.9 V knee and 220 µF
   are placeholders; the real values set the acceptable dip.
5. **SS34 case temperature at 1 A** in the real layout (~0.42 W).
