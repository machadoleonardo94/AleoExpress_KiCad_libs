# Circuit 08 — 15 V switcher with BC558/2N7002 gate driver and 10 V zener

This is a copy of the 14:08 version of
[`../07_15V_switcher/15V_switcher.asc`](../07_15V_switcher/15V_switcher.asc)
with the active driver completed and the protection fixes applied.  The power
path (Q3/Q4 AO3401A, D9 SS34, Rfb/R13, 220 µF) is unchanged; the changes are in
the gate-drive/GPIO area.

## What changed

| Change | Reason |
|---|---|
| Q1 = BC558, M1 = 2N7002 + `models/BC558.lib`, `models/2N7002.lib` | the placeholders had no Value/model |
| `Vgpio` PWL: 0 → 3.3 V at 53.1 ms → 0 V at 103.1 ms | 3 ms after the 50.1 ms PSU plug / 100.1 ms PSU off |
| `Dz` 10 V gate–source zener | AO3401A is ±12 V; without it the on-state Vgs is −14.2 V |
| `Rbe` 10 k base–emitter | keeps Q1 off when M1 is off (the base otherwise floats) |
| Q1 emitter moved `V_Batt` → `MID` | removes the 7.8 mA battery drain when the PSU is present; references the gate to the PMOS source |
| `G` flag, `Vgs = V(G) − V(MID)` | the old `.meas` used VUSB, which is the D9 anode, not the gate |
| 3 ms/sequence measurements | 51/55/75/101/105/150 ms plus extrema |

The 10 V zener is the fix the schematic was missing: it clamps the on-state
gate at **−9.98 V**, inside the AO3401A ±12 V rating, and the off-state gate is
**−0.015 V**.  The emitter move + Rbe take the PSU-present battery current from
**−7.8 mA** to **≈0**.

## Simulated sequence

PSU on 50.1–100.1 ms; GPIO high 53.1–103.1 ms; 1 A / 0.5 A; 25 / 85 °C.

| Case | 5 ms, battery | 51 ms, 3 ms overlap | 55/75 ms, battery off | 101 ms, 3 ms gap | 105 ms, battery | Vload min |
|---|---:|---:|---:|---:|---:|---:|
| 1 A / 25 °C | −1.002 A, 14.070 V, Vgs −9.98 V | **+0.970 A**, 14.326 V, PSU 1.972 A | ~0 A, 14.471 V, Vgs −0.015 V | 10.196 V | −1.002 A, 14.070 V | **2.525 V** |
| 0.5 A / 25 °C | −0.502 A, 14.135 V | **+1.234 A**, 14.361 V, PSU 1.736 A | ~0 A, 14.555 V | 12.413 V | −0.502 A, 14.135 V | **7.744 V** |
| 1 A / 85 °C | −1.002 A, 14.066 V, Vgs −9.98 V | **+1.516 A**, 14.403 V, PSU 2.518 A | ~0 A, 14.631 V | 10.355 V | −1.002 A, 14.066 V | **2.529 V** |
| 0.5 A / 85 °C | −0.502 A, 14.133 V | **+1.775 A**, 14.438 V, PSU 2.277 A | ~0 A, 14.719 V | 12.575 V | −0.502 A, 14.133 V | **7.903 V** |

Other measured values (1 A/25 °C): `I(V2)` plug-in minimum **−6.27 A**,
`I(D9)` maximum **7.92 A**, `Ibatt` maximum **+0.970 A**, `Vgs` range
**−9.99 V … −0.015 V**.

At 1 A the AO3401A pair dissipates **100 mW** on the battery path (50 mW each)
and 104 mW at 85 °C.  With the PSU present, R13 draws 6.6 mA / 96 mW from the
PSU (not the battery); the battery current is ≈0.

## What still fails — the 3 ms abstraction

The driver/protection fixes work.  The **3 ms timing** does not:

1. **PSU-off gap:** at 1 A the load falls to **2.5 V** before the battery is
   switched on; the 220 µF cannot hold 1 A for 3 ms.  At 0.5 A the minimum is
   7.7–7.9 V.  The battery must turn on in ~10–20 µs, so the hardware
   comparator must drive the gate on the PSU-loss edge.  Holding 3 ms with
   <1 V droop would need >3 mF.
2. **PSU-on overlap:** the battery is still on for 3 ms after the plug and is
   back-charged at **+0.97 A (1 A/25 °C)**, **+1.52 A (1 A/85 °C)** and
   **+1.78 A (0.5 A/85 °C)**; the PSU/D9 see 1.74–2.52 A, at or over the
   XL1509’s 2 A.  The battery must be off before/at the plug.
3. **Plug-in inrush:** the 220 µF/Cport gives a PSU minimum of −5.8…−6.6 A and
   a D9 peak of 4.5–7.9 A; the SS34 is a 3 A part (SS54/soft-start is the
   upgrade path).

The GPIO/firmware 3 ms is fine for the **3-failure counter, CAN alert and
latch**, but not for the fast switch.  The comparator should own both edges
(UV 13.5 V, recovery 14.5 V), and the MCU should only count/latch after three
failed retries.

## Remaining component notes

- **AO3401A**: 1 A loss 100 mW, 2 A peak ≈400 mW in two SOT-23s; the 10 V
  zener keeps Vgs inside ±12 V.  For a hot 2 A continuous case, ASDM60P12 /
  TO-252 or SS54/ASDM remains the better thermal choice.
- **R13 = 2.2 k** dissipates 96 mW when the PSU is present; use 0805 or larger.
- **Rfb = 1 k** (VUSB–Load) is a leftover from the passive divider; it draws
  ≈0.4 mA and can be removed.
- The **BC558/2N7002** base/gate resistors (R1 10 k, Rbe 10 k, R2 330 Ω,
  R3 10 k) are as drawn in the updated schematic plus Rbe.

## Files

- [`15V_switcher.asc`](15V_switcher.asc) — circuit 08 schematic; run in LTspice.
- [`models/`](models/) — AO3401A, SS34, BC558, 2N7002.
- [`results/15v_switcher_08_1A_25C.log`](results/15v_switcher_08_1A_25C.log),
  [`0p5A_25C`](results/15v_switcher_08_0p5A_25C.log),
  [`1A_85C`](results/15v_switcher_08_1A_85C.log),
  [`0p5A_85C`](results/15v_switcher_08_0p5A_85C.log).
- The earlier analysis of the passive/ASDM variants:
  [`../07_15V_switcher/README-15V.md`](../07_15V_switcher/README-15V.md).
