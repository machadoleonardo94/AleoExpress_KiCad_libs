# Load decoupler and voltage source selector — cold-start benchmark

`Load switcher.asc` is configured for the 200 ms bench sequence:

| Event | Time |
|---|---:|
| Cold start / no initial conditions | 0 ms |
| Push-button pressed | 10 ms |
| GPIO high | 20 ms |
| USB plugged | 50 ms |
| Button released | 75 ms |
| USB unplugged | 100 ms |
| GPIO latch low (firmware shutdown) | 120 ms |
| Run end | 200 ms |

Load: **1 A**. Ambient: **25 °C**.
`R8 = 2.2 kΩ`, `R10 = 100 kΩ`, `R13 = 2.2 kΩ`, `R16 = 330 Ω`, `R17 = 10 kΩ`.
`D10 = BZV55B3V0` (3.0 V) on the `Button_read` sense node.
USB is 5 V through S1 and D9 (SS34). The TP4056 is treated as absent (unsoldered) for this benchmark; VUSB supplies only the load path and no charge current is included.

## Result summary

| Time | V(Load) | Iload | Battery current | VUSB supply current | Q2 gate | Q1 gate |
|---:|---:|---:|---:|---:|---:|---:|
| 5 ms cold | 14.4 µV | 0 | 5.408 nA | 0 | 41.5 µV | 4.200 V |
| 25 ms button+GPIO | 3.964 V | 1 A | 1.0011 A | 0 | 2.6827 V | 0.000211 V |
| 60 ms +USB | 4.4715 V | 1 A | 0.612 mA | 1.0022 A | 2.6827 V | 0.000211 V |
| 85 ms button released | 4.4715 V | 1 A | 42.0 µA | 1.0022 A | 2.6824 V | 0.000211 V |
| 110 ms USB out | 3.964 V | 1 A | 1.0005 A | 0 | 2.6824 V | 0.000211 V |
| 120 ms GPIO low | 3.964 V | 1 A | 1.0005 A | 0 | 2.6824 V | 0.000211 V |
| 130 ms after shutdown | 2.354 V | 0.78 mA | 4.88 nA | 0 | 41.5 µV | 4.1999 V |
| 199 ms end | 2.178 V | 3.23 µA | 5.57 nA | 0 | 41.5 µV | 4.200 V |

## Findings

1. **R8 = 2.2 kΩ still holds the latch.** The Q2 gate stays at
   2.68–2.74 V while button or GPIO is high; Q1_G stays at 0.0002 V.
   After the button release at 75 ms the GPIO alone holds Q2 on.
   At 120 ms GPIO low turns Q2/Q1 off.
2. **Battery leakage at 5 ms is 5.408 nA** with the load at 14.4 µV;
   Q2 off and Q1 off. The battery is isolated before power-up.
3. **PMOS loss at 1 A is 205.8 mW** on the battery path:
   - Q1 61.74 mV × 1.0012 A = **61.77 mW**
   - Q3 71.47 mV × 1.0012 A = **71.50 mW**
   - Q4 72.45 mV × 1.0012 A = **72.48 mW**
   - Total **205.65 mV / 205.75 mW**
4. **USB-path PMOS loss is <0.001 mW.** Q3/Q4 are off; Q1 is on but
   carries no load current. D9 dominates the USB path:
   0.4283 V drop, ≈0.429 W at 1.0022 A.
5. **VUSB supply current is 1.0022 A** during 50–100 ms. The battery
   current falls from 1.0011 A to 0.612 mA at 60 ms and 42.0 µA at
   85 ms; after USB removal it returns to 1.0005 A.
6. **After shutdown the battery current is 5.57 nA.** The load current
   decays from 1 A to 0.78 mA at 130 ms, 41 µA at 150 ms and sub-µA
   by 200 ms.
7. **Circuit-only hold:** 2000 mAh / 5.4 nA = 370,370,370 h ≈
   **42,300 years**. Using 5.57 nA gives ≈ **41,300 years**.
   Practical Li-ion self-discharge (2–3 %/month) gives about
   **23–35 months to 50 %** and **3.5–5 months to 90 %**; BMS
   quiescent current will usually dominate.

## KiCad reference mapping

Q1/Q3/Q4 = PMOS, LCSC C42456992, SOT-23. Q2 = 2N7002K, C65189.
D9 = SS34, C8678. D6/D7 = 1N4148W, C83528. D10 = BZV55B3V0, 3.0 V.
R8 2.2 kΩ, R10 100 kΩ, R13 2.2 kΩ, R16 330 Ω, R17 10 kΩ.
C11 = 220 µF, C2162971. BT3 = SW_Push, C2888502.
R9 (100 kΩ) and R15 (330 Ω) are in the KiCad button network but not in
the reduced LTspice model.

## Files

- Report: [`../../Load decoupler and voltage source selector circuit - combined report.PDF`](../../Load%20decoupler%20and%20voltage%20source%20selector%20circuit%20-%20combined%20report.PDF)
- Measurements: [`results/load_switcher_200ms.log`](results/load_switcher_200ms.log)
- Full current plot: [`results/load_switcher_currents_200ms.png`](results/load_switcher_currents_200ms.png)
- Leakage zoom: [`results/load_switcher_leakage_zoom_200ms.png`](results/load_switcher_leakage_zoom_200ms.png)
- PMOS loss chart: [`results/load_switcher_pmos_loss.png`](results/load_switcher_pmos_loss.png)
- Report source: [`results/report_source.html`](results/report_source.html)
- Raw waveform: deleted at publication; rerun `Load switcher.asc` to regenerate it.
- Use case: [`../../References/Echoes_V2.pdf`](../../References/Echoes_V2.pdf)
- KiCad source: [`../../References/Echoes_V2.kicad_sch`](../../References/Echoes_V2.kicad_sch)



