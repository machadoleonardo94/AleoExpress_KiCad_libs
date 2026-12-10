# 15 V switcher — core behaviour and higher-voltage risk review

CAN-bus power feed: a 15 V rail from an **XL1509-ADJ**, with a **floating
12 V lead-acid battery (14.2 V)** as the backup and a **2 A** CAN-bus load.
Q1/Q2 are removed; the retained power path is the two back-to-back PMOS Q3/Q4,
the SS34 ORing diode D9, the Rfb/R13 gate divider and the 220 µF output
capacitor.

`15V_switcher.asc` was the base file but still carried the 5 V directives
(`Vbatt=4.2`, `V2=5`, a 1–151 ms plug, and `.meas` statements referring to the
deleted M1/M2/M3/M4/Rfb1/D1…).  Those were corrected and the file now runs
standalone (see [What was changed](#2-what-was-changed-in-15v_switcherasc)).

**Verdict in one line:** it works at 25 °C / 2 A (0.50 W in Q3+Q4, 0.96 W in
D9), but at 85 °C / 2 A the SS34 reverse leakage collapses the passive gate
bias and the two SOT-23s dissipate ≈0.99 W (Tj ≈147 °C); a low-leakage/ideal
diode brings that to ≈0.62 W.  The **2 A load**, not the 12 V zener, is the
main concern.

---

## 1. What was simulated

| Item | 5 V design | 15 V proposal |
|---|---|---|
| PSU | 5 V USB | **15 V XL1509-ADJ, 50 mΩ** |
| Battery | 4.2 V Li-ion | **14.2 V lead-acid (14.7 V max)** |
| Series PMOS | Q1 + Q3 + Q4 | **Q3 + Q4 only** (Q1/Q2 removed) |
| Gate bias | Q2 latch pulls Q1 gate to 0 V | **self-biased from VUSB by Rfb/R13** |
| Load | 1 A | **2 A CAN bus (1 A comparison)** |
| Output cap | 220 µF | 220 µF |

Sequence used throughout: **battery only 0–50 ms, PSU present 50–100 ms,
battery again 100–200 ms** (same timing as the 5 V benchmark).  The PSU switch
S1 is closed by `Vplug`; `Cport = 10 nF`; R13 = 2.2 k, Rfb = 1 k.

The gate node is `VUSB` itself:

* **PSU present:** VUSB ≈ 15 V, Q3/Q4 source (`MID`) sits near the battery
  voltage, so `Vgs ≈ +0.3…+0.6 V` → both off.
* **PSU absent:** VUSB is set by the divider `Rfb` (to `Load`) and `R13` (to
  GND), so `Vgs ≈ −Vload·1k/(1k+2.2k) = −0.3125·Vload`.  At 14.2 V that is
  about **−4.4 V**, enough for the AO3401A.

---

## 2. What was changed in `15V_switcher.asc`

* `.param Vbatt` 4.2 → **14.2**; V2 5 V → **15 V**.
* `Vplug` PWL 1–151 ms → **50–100 ms**.
* Removed the stale 5 V `.step`, `.lib BC558/2N7002`, zener/`SW2` model and all
  `.meas` lines that referenced M1/M2/M3/M4, Rfb1, D1, D2, D3, D5, GPIO, etc.
* Added the two models actually used (`models\AO3401A.lib`,
  `models\SS34.lib`) and a compact set of measurements for the battery-only,
  PSU-present and back-on-battery points.
* Replaced the Latin-1 `µ` with `u` so the file is plain ASCII; the original is
  preserved as [`sim/15V_switcher_original.asc.bak`](sim/15V_switcher_original.asc.bak).

The file was run in LTspice batch mode and the results match the independent
`.cir` netlist exactly (e.g. 14.045 V / 1.00456 A at 5 ms), so the drawing and
the directives are consistent.

---

## 3. Core behaviour at 25 °C

The 1 A table is retained as a low-load comparison; the CAN-bus load is 2 A
(next table).

| Point | V(Load) | Battery current | PSU current | Vgs | Q3 + Q4 loss |
|---|---:|---:|---:|---:|---:|
| 5 ms, battery only | 14.045 V | 1.0046 A | 0 | −4.07 V | 125 mW |
| 85 ms, PSU present | 14.471 V | ~70 pA | 1.0068 A | +0.359 V | ~0 |
| 110 ms, back on battery | 14.045 V | 1.0046 A | 0 | −4.07 V | 125 mW |

* The handover is clean: at 49 ms the battery carries 1.0046 A, at 51 ms it is
  **1.6 nA**; at 99 ms it is 66 pA and at 101 ms back to 1.0046 A.
* On unplug the load droops only from 14.471 V to 14.045 V (426 mV, the D9
  drop), then tracks the battery.
* D9 carries the full load when the PSU is present: **0.428 V × 1 A ≈ 428 mW**.
* The battery current is 1.0046 A, i.e. 4.6 mA above the 1 A load; that is
  the Rfb/R13 divider (plus ≈0.55 mA of D9 reverse leakage).
* Total PMOS loss is 125 mW, i.e. **0.89 %** of the 14.0 W load.  For
  comparison, the 5 V design lost 205.8 mW on 4.0 W (5.1 %) and 429 mW in D9
  (9.6 %).  At 15 V the relative loss is much better because the load power is
  3.4× higher for the same current.
* No mA-level reverse current into the battery: with the PSU on the battery
  current is only ≈70 pA (into the battery), i.e. leakage-level.

The **2 A** operating point is the actual CAN-bus load:

| Point (2 A) | V(Load) | Battery current | PSU current | Vgs | Q3+Q4 | D9 |
|---|---:|---:|---:|---:|---:|---:|
| 25 °C, battery only | 13.891 V | 2.0045 A | 0 | −4.09 V | 498 mW | — |
| 25 °C, PSU present | 14.321 V | ~0 | 2.007 A | +0.429 V | ~0 | 956 mW |
| 85 °C, battery only | 13.646 V | 2.0055 A | 0 | −1.83 V | 990 mW | — |
| 85 °C, PSU present | 14.478 V | ~0 | 2.007 A | +0.343 V | ~0 | 643 mW |

At 2 A the PMOS drop is 0.12 V at 25 °C but 0.25 V at 85 °C, so the battery
load voltage falls from 13.89 V to 13.65 V.  The 2 A battery current is
2.0045 A; the 4.6 mA divider overhead is only 0.23 %.

![15 V sequence](results/15v_sequence.png)

The 2.6 A spike at 50 ms is the Cport/Cout charging transient through S1
(<0.1 ms); it is not steady-state current.

---

## 4. Problems found

### P1 — The gate bias collapses at high temperature (main issue)

The divider is only **688 Ω** Thevenin (`1k ∥ 2.2k`).  D9 is reverse-biased when
the PSU is absent, and its leakage flows **from `Load` into `VUSB`**, adding to
the gate node.  A 0.55 mA leakage at 25 °C already shifts the gate up by
≈0.38 V; at 85 °C the SS34 model gives ≈4 mA, which shifts it by ≈2.7 V.

| Ambient | D9 reverse leakage | Vgs @ 1 A | Q3+Q4 @ 1 A | Vgs @ 2 A | Q3+Q4 @ 2 A |
|---:|---:|---:|---:|---:|---:|
| 25 °C | 0.55 mA | −4.07 V | 125 mW | −4.09 V | 498 mW |
| 40 °C | 0.97 mA | −3.79 V | 132 mW | −3.80 V | 524 mW |
| 55 °C | 1.61 mA | −3.35 V | 143 mW | −3.37 V | 568 mW |
| 70 °C | 2.55 mA | −2.70 V | 167 mW | −2.74 V | 659 mW |
| 85 °C | 3.98 mA | −1.75 V | 259 mW | −1.83 V | **990 mW** |
| 85 °C, low-leak diode | 1.91 mA | — | — | −3.17 V | 616 mW |

The worst-case threshold variant (`AO3401A_WC`, Vto = −1.3 V) gives 138 mW at
1 A / 25 °C instead of 125 mW, i.e. ≈10 % more; the threshold spread matters.

At 2 A / 85 °C, Rds(on) rises from ≈62 mΩ to ≈113–133 mΩ per FET.  With
`RθJA = 125 °C/W` each SOT-23 sees ≈0.5 W → ≈62 °C rise → **Tj ≈ 147 °C**
(≈209 °C at 250 °C/W).  With the SS34 model the 2 A / 85 °C corner is at or
beyond the 150 °C limit; the low-leak row is ≈124 °C (≈163 °C at 250 °C/W),
i.e. marginal but possibly acceptable.  Even 1 A / 85 °C is 2× the 25 °C loss.

This is a **temperature-dependent bias**, not a normal Rds(on) temperature
effect: the gate voltage itself is moving.  Stiffening the divider to swamp
4 mA would need tens of mA (≈0.5–1 W), which is not acceptable.  The robust fixes
are a low-leakage/ideal-diode ORing device or an active gate driver (see §5).

*The absolute 990 mW depends on the SS34 reverse-leakage model (see caveats);
the low-leak variant gives 616 mW.  The trend and the mechanism are robust;
the exact number is a range.*

![Bias and loss versus temperature](results/15v_bias_vs_temp.png)

### P2 — The 15 V ↔ 14.2 V selection margin is only ~1 V

With the PSU connected, `MID` floats between the battery and the load, so the
measured `Vgs` is +0.36 V at 14.2 V.  The FETs start to conduct when `Vgs`
reaches the −0.9 V threshold, i.e. at a battery voltage of ≈16.2 V, or when
the PSU droops by ≈1.3 V.  Measured:

| PSU | Vgs | Battery current | V(Load) | Comment |
|---:|---:|---:|---:|---|
| 13.50 V (−10 %) | −0.78 V | **6.0 mA** | 12.97 V | battery starts to assist |
| 14.25 V (−5 %) | −0.05 V | 2.9 nA | 13.72 V | still off, but only ≈0.85 V above Vth |
| 15.00 V | +0.36 V | ~0 | 14.47 V | nominal |
| 15.75 V (+5 %) | +0.55 V | ~0 | 15.22 V | off |

![PSU margin](results/15v_psu_margin.png)

**Lead-acid battery corners with a 15 V PSU (2 A):**

| Battery | Vgs with PSU on | Battery current | Note |
|---:|---:|---:|---|
| 14.2 V | +0.36 V | ~0 | nominal |
| 14.4 V | +0.25 V | 14 pA | float |
| 14.7 V | +0.04 V | 0.55 nA | lead-acid max |

The FETs turn on at Vgs ≈ −0.9 V, so the 14.7 V case is ~0.94 V above the
threshold.  A 15 V PSU at −5 % (14.25 V) with a 14.7 V battery gives
Vgs ≈ −0.71 V (still off, but only ≈0.2 V above the threshold); at −10 %
(13.5 V) the battery starts to share.  So **15 V ±5 % is the practical limit
with a fully charged lead-acid battery**.  A 4S Li-ion pack is not the
case here.

### P3 — No off state, no UVLO, and a continuous bias drain

* Q1/Q2 removal removed the only way to turn the battery path off.  The
  self-biased gate keeps Q3/Q4 on as long as the load is up; they only turn
  off when `Vload` falls below ≈3–4 V (where `|Vgs|` drops under Vth).  The
  LTspice load's own UVLO is 2.7 V, so **a 12 V lead-acid pack can be
  discharged to ~3–4 V** unless the CAN-bus/BMS cuts off.  There is no
  10.5–11 V cutoff.
* The divider draws **4.56 mA at 25 °C / 5.59 mA at 85 °C** from the battery
  while running (≈62–71 mW including Rfb).  This is 0.23 % of the 2 A load
  (0.5 % at 1 A), but it is a continuous drain whenever the load is on.
* With the PSU present, R13 alone dissipates **101 mW at 15 V (111 mW at
  15.75 V)**.  A 0603 0.1 W part is at/over its rating; use 0805 or larger.
* The 5 V design's 5 nA standby is gone; if that matters, a switch has to come
  back.

### P4 — Hot-plug / cold-start inrush

Cout = 220 µF at 14.2 V stores **21.7 mJ** (1.9 mJ at 4.2 V, 11× less).  There
is no soft-start: the FETs turn on and charge Cout through the battery +
Rds(on).

| Case | Peak battery current | Peak Q3 loss | Peak Q4 loss | Vgs min | Energy in FETs |
|---|---:|---:|---:|---:|---:|
| 100 µs battery ramp | **34.3 A** | 31 W | 78 W | −5.55 V | 8.9 mJ |
| 1 µH + 150 mΩ cable, 10 µs rise | **48.0 A** | 50 W | 169 W | −4.89 V | — |
| ideal step (`uic`) | >100 A (numerical) | — | — | — | — |
| PSU-only cold start | 32.7 A through D9 | — | — | — | D9 peak 48 W |

The 34 A case peaks at 85 µs with `Vload ≈ 10 V`; `Vgs` is still slewing
from ≈−1 V to ≈−5.5 V, so the FETs are in linear mode for most of the surge,
which is why the peak dissipation is so high.  A real cable
changes the number (the 1 µH/150 mΩ case is worse, 48 A/169 W), but the
conclusion is the same: **the 220 µF cap needs a soft-start or a smaller
value.**  A SOT-23 is not intended to absorb this.

The PSU hot-plug also charges Cout through S1/D9: ≈33 A peak, 48 W in D9 for a
short pulse; check the PSU's OCP and the connector rating.

![Cold start](results/15v_cold_start.png)

### P5 — The 2 A load is the real thermal limit

The load is a 12 V CAN bus at 2 A (24 W); the XL1509-ADJ is the primary 15 V
source and the lead-acid battery is the backup.  At 2 A the losses are:

| Path | 25 °C | 85 °C | Package / Tj at 85 °C |
|---|---:|---:|---|
| Q3 + Q4 (SS34 D9) | 498 mW | 990 mW | 2× SOT-23, Tj ≈147 °C |
| Q3 + Q4 (low-leak D9) | ~520 mW | 616 mW | 2× SOT-23, Tj ≈124 °C |
| D9 SS34 | 956 mW | 643 mW | SMA, Tj ≈133 °C |
| Battery Schottky ORing | 956 mW | 643 mW | SMA, Tj ≈133 °C |

At 2 A / 85 °C the SS34 + passive divider is at/over the AO3401A limit; the
low-leak case is ≈124 °C.  A simple **Schottky ORing** (battery → load, no
Q3/Q4, no divider) gives 643 mW at 85 °C and 13.82 V to the load; the PMOS
gives 13.65 V at 85 °C (worse) and 13.89 V at 25 °C (better).  If 2 A is
continuous and the ambient is high, the diode ORing is simpler and cooler at
85 °C; the PMOS only wins at 25 °C.  If the 0.4–0.5 V battery-path drop is
acceptable for the CAN bus, it is the simplest fix for the gate-bias problem.
A 5 A Schottky (SS54, SMC) has better thermal margin than the 3 A SS34.

The 220 µF output caps are 35 V parts and fine; the 22 mJ inrush remains (P4).

### P6 — Ratings and single-fault behaviour

* **AO3401A**: −30 V, ±12 V Vgs, −4 A.  15 V is a 2× Vds derating; the gate
  drive at 25 °C (−4.1 V) is at the −4.5 V Rds(on) spec, and at 85 °C it falls
  below the −2.5 V spec.  A 40 V part with lower Rds(on) and a proper drive
  would give margin.  If Rfb opens, `Vgs = −14.2 V` exceeds the ±12 V limit —
  add a 10–12 V gate-source zener (10 V gives margin against the ±12 V
  limit) or a 4.7 k gate-source resistor (see P7).
* **SS34**: 40 V / 3 A.  0.428 W at 1 A, 0.956 W at 2 A / 25 °C; 0.268 W and
  0.643 W at 85 °C.  SMA junction ≈97 °C at 2 A/25 °C and ≈133 °C at
  2 A/85 °C (75 °C/W) — under 150 °C but marginal.  Its leakage is the root
  cause of P1.
* **Cout**: 220 µF 35 V is electrically fine; the inrush is the issue.
* **R13**: 101 mW at 15 V when the PSU is present; 0603 is marginal.
* **Automotive transients:** a 15 V CAN-bus feed can see load-dump/transient
  energy.  The −30 V FET and 40 V SS34 are only ~2× the 15 V rail; add a TVS
  (e.g. SMBJ15A/18A) on the 15 V input and consider a 40–60 V FET if this is a
  vehicle feed.

### P7 — Zener vs resistor for the gate-source fault

A 12 V gate–source zener was only a **single-fault clamp** (Rfb open); a
10 V part is safer because a 12 V zener's upper tolerance is at the ±12 V
limit.
Normal Vgs is −3.6…−4.1 V and the cold-start minimum is −5.55 V, so the zener
does nothing in normal operation.  If Rfb opens, R13 pulls the gate to 0 and
Vgs = −14.2 V, over the ±12 V limit.

A resistor from gate to source (**Rgs**) plus the existing R13 is a divider,
not a clamp:

Vgs(fault) = −Vbat · Rgs / (Rgs + R13)

| Rgs | Vgs fault @14.2 V (ideal / measured with SS34) | @14.7 V | Normal Vgs @2 A/25 °C | Q3+Q4 @2 A/85 °C |
|---:|---:|---:|---:|---:|
| 4.7 k | −9.7 / −8.4 V | −10.0 / −8.7 V | −3.59 V | 1.10 W |
| 10 k | −11.6 / −10.0 V | −12.0 / −10.4 V | ≈−3.8 V | 1.04 W |
| none | −14.2 V | −14.7 V | −4.09 V | 0.99 W |

4.7 k is the robust choice for a lead-acid battery up to 14.7 V.  10 k is
marginal at 14.7 V if D9 is low-leakage: the measured −10.4 V relies on the
SS34 leakage lifting the gate, and a low-leak diode would give −11.6/−12.0 V.
The resistor also defines the floating `MID`/off state (Vgs_off = 0.000 V).
It is **not** a clamp for fast transients; a TVS on the 15 V rail is the right
part for that.

Cost: 4.7 k adds ≈28 mW at 2 A/25 °C and ≈110 mW at 2 A/85 °C; 10 k adds
≈50 mW at 2 A/85 °C.  If the zener is unavailable and 2 A/85 °C is already
tight, use 10 k and keep the battery ≤14.4 V, or fix the D9 leakage first.

---

## 5. Recommended changes (in order)

1. **Fix the gate bias, don't just stiffen it.**
   * Best: a small active driver (the removed Q2 function, a comparator, or a
     dedicated ideal-diode controller) so `Vgs` is set by a stiff reference and
     is independent of D9 leakage.
   * Cheaper: replace D9 with an ideal-diode controller or a low-leakage
     Schottky, and keep the divider.  Simulated low-leak diode: 616 mW at
     2 A/85 °C instead of 990 mW.  With the SS34, the 2 A/85 °C corner is at
     the AO3401A limit, so it is not a "derate the load" fix — use the
     low-leak/ideal diode or the Schottky ORing.
2. **Add a gate-source resistor** (`Rgs` from VUSB to MID).  For the fault
   clamp use 4.7 k; it also defines the floating `MID` node when the PSU is on.
   Tested: `Vgs_off` 0.000 V, fault Vgs ≈−8.4 V at 14.2 V (SS34), normal
   Vgs −3.59 V at 2 A/25 °C, Q3+Q4 1.10 W at 2 A/85 °C.  A 10 k part saves
   ≈60 mW at 2 A/85 °C but gives only ≈−12.0 V fault margin at 14.7 V.
   See P7 for the zener-vs-resistor trade-off.
3. **Add a 10 V gate-source zener only if you need a hard clamp** (fast
   transients or a low-leakage D9).  If zeners are hard to source, the 4.7 k
   resistor is acceptable for the DC single-fault; add a TVS on the 15 V rail
   for transients.
4. **Add a UVLO / off switch** for a 12 V lead-acid pack (10.5–11 V), or rely
   on the CAN-bus/BMS cutoff and document that the circuit itself has no
   cutoff at 14 V.
5. **Soft-start / reduce Cout.**  220 µF is not needed for 1–2 A with a fast
   handover; 47–100 µF 35 V plus a hot-swap/soft-start (or a battery-side NTC)
   would cut the 22 mJ inrush.  Check the PSU OCP for the 33 A cold plug.
6. **Revisit the PSU voltage.**  For a 14.2 V nominal lead-acid battery, 15 V
   leaves only ~0.8 V of selection margin; at 14.7 V and a −5 % PSU the gate
   is at −0.71 V.  A 16–18 V PSU or a comparator-driven gate gives margin.
   A 4S Li-ion pack is not the case here.
7. **For 2 A continuous:** either use a low-leakage/ideal-diode D9 plus a
   4.7–10 k Rgs, or replace Q3/Q4 + divider with a Schottky ORing (SS54/SMC)
   if the 0.4–0.5 V battery-path drop is acceptable.  Check the SS34/D9
   thermal at 2 A and the CAN-bus input range (13.6–14.5 V).

---

## 6. Files

| File | Purpose |
|---|---|
| [`15V_switcher.asc`](15V_switcher.asc) | corrected 15 V schematic; run in LTspice |
| [`results/15v_switcher_asc.log`](results/15v_switcher_asc.log) | measurements from the .asc |
| [`results/15v_summary.csv`](results/15v_summary.csv) | sequence/current/temperature summary |
| [`results/15v_sequence.png`](results/15v_sequence.png) | 1 A / 25 °C sequence |
| [`results/15v_handover.png`](results/15v_handover.png) | plug-in / unplug zoom |
| [`results/15v_cold_start.png`](results/15v_cold_start.png) | 100 µs battery ramp cold start |
| [`results/15v_bias_vs_temp.png`](results/15v_bias_vs_temp.png) | Vgs, D9 leakage and loss vs temperature |
| [`results/15v_psu_margin.png`](results/15v_psu_margin.png) | battery current / Vgs vs PSU voltage |
| [`sim/cases (archived)`](../../archive/cases_07_sim.zip) | self-contained `.cir` decks for every case |
| [`results/*_cir.log`](results/) | LTspice measurement logs for those decks |
| `tools/gen_15v_cir.py` | regenerates the case decks |
| `tools/make_15v_plots.py` | regenerates the plots |
| `tools/read_ltraw.py` | LTspice `.raw` reader (UTF-16/float32 or ASCII/float64) |
| [`case decks (archived)`](../../archive/cases_07_sim.zip) | gate-source resistor, Rfb-open fault, Schottky-ORing and active-driver decks |
| `waveforms/15v_switcher_200ms.raw` | raw 1 A / 25 °C waveform — deleted at publication; rerun the `.asc` |

Restore the case archive to `sim/cases` and run a case with:

```powershell
& "$env:LOCALAPPDATA\Programs\ADI\LTspice\LTspice.exe" -b sim\cases\seq_1A_25C.cir
```

or open the `.asc` in LTspice and press Run.

---

## 7. Assumptions and caveats

* The 15 V source is modelled as 15 V + 50 mΩ (the same 50 mΩ as the old USB
  source), plus the 50 mΩ S1 plug switch — ≈100 mΩ total.  The battery keeps
  the original 30 mΩ; a real 4S pack is more like
  100–200 mΩ, which lowers the inrush but increases the loaded droop.
* The 220 µF capacitor is ideal in the simulation (no ESR); a real electrolytic
  has some ESR, which reduces the inrush peak somewhat but not the 22 mJ stored
  energy.
* The SS34 model's reverse leakage is approximate.  Its 25 °C value is the right
  order (~0.5 mA); the 85 °C value (≈4 mA) may be high.  The low-leak
  variant (1.91 mA) is included to show the range.  **The temperature
  dependence of the gate bias is the robust finding; the exact 85 °C loss is
  model-dependent.**
* `RθJA = 125 °C/W` is the AO3401A datasheet value with 1 in² of copper;
  minimal-copper boards are closer to 250 °C/W, which makes 2 A/85 °C worse.
* The load is the LTspice 1–2 A current sink with a 2.7 V UVLO, not the
  actual CAN-bus electronics; 2 A is treated as continuous (state if it is a
  peak).
* "14.2 V battery" is the lead-acid float voltage; the maximum is ≈14.7 V.
  At 14.7 V and a −5 % PSU the gate is at −0.71 V, so the 15 V ±5 % margin is
  the practical limit.  A 4S Li-ion pack is not the case here.

---

## 8. Bottom line

| Question | Answer |
|---|---|
| Does the source selection work at 25 °C / 2 A? | **Yes.** Battery 13.891 V / 2.0045 A, PSU 14.321 V / 2.007 A, clean handover, no mA-level reverse current. |
| Is it efficient? | **Yes, relative to 5 V:** at 2 A/25 °C, 498 mW PMOS (1.8 %) and 956 mW D9 (3.3 %); at 1 A/25 °C, 125 mW (0.9 %) and 428 mW (3.0 %). |
| Does it survive 2 A / 85 °C? | **Not with the SS34 + passive divider.** 990 mW in two SOT-23s, Tj ≈147 °C at 125 °C/W, gate drive only −1.8 V.  A low-leakage/ideal diode brings it to 616 mW (Tj ≈124 °C); a Schottky ORing gives 643 mW and 13.82 V at 85 °C. |
| Is the 15 V ↔ 14.2 V margin adequate? | **Only just.** At 14.7 V lead-acid, Vgs is +0.04 V; a −5 % PSU gives −0.71 V, −10 % shares.  15 V ±5 % is the practical limit. |
| Any transient/rating traps? | **Yes:** 22 mJ / 34–48 A cold-start inrush, 101 mW in R13, 30 V FETs at 15 V, SS34 thermal at 2 A, and no battery UVLO. |

---

## 9. Revision 3 — SS54, ASDM60P12 and the 10 V zener

This revision covers the selected **SS54** for D9, **2 A as a peak** (1 A
nominal), the **ASDM60P12KQ-R** (60 V, 12 A, TO-252) and the 10 V zener.

### SS54 vs SS34

| D9 | 1 A / 25 °C | 2 A / 25 °C | 1 A / 85 °C | 2 A / 85 °C | reverse leak @85 °C, 4.3 V |
|---|---:|---:|---:|---:|---:|
| SS34 | 428 mW | 956 mW | 268 mW | 643 mW | 4.0 mA |
| SS54 | 377 mW | 821 mW | 209 mW | 494 mW | 8.5 mA |

SS54 is better on forward drop and thermal, but its reverse leakage is ≈2× the
SS34 in the model, so it **does not fix the gate-bias collapse** — with the
AO3401A at −4.1 V it makes it worse.  The ASDM at −10 V has enough margin to
absorb it.

*The SS54 model reuses the SS34 leakage shape with `Isr = 0.2 mA`; the 85 °C
value is an upper-bound estimate (the low-leak variant, `Isr = 0.05 mA`, gives
4.1 mA and 693 mW at 2 A/85 °C).  The robust part is the direction: the SS54 is
not lower-leakage than the SS34.*

### ASDM60P12 is not a drop-in at −4.1 V

Datasheet: 60 V, 12 A, **62 mΩ @ Vgs = −10 V / 14 A**, Vgs(th) = 1.9 V @250 µA,
Vgs ±20 V, Qg 25 nC, Ciss 968 pF, TO-252, Tj 175 °C.  The existing Rfb/R13
divider only gives −4.1 V, so Rds(on) is ≈174 mΩ, not 62 mΩ.  With the SS54
leakage at 85 °C the gate is pulled to ≈−2.8 V:

| ASDM, R13 = 2.2 k | Vgs | V(Load) | Q3+Q4 | Verdict |
|---|---:|---:|---:|---|
| 1 A / 25 °C | −4.12 V | 13.824 V | 348 mW | works, but higher loss |
| 1 A / 85 °C | −2.78 V | **11.497 V** | **2.69 W** | not usable |
| 2 A / 25 °C | −4.19 V | 13.464 V | 1.35 W | marginal |
| 2 A / 85 °C | −3.18 V | **10.863 V** | **6.57 W** | not usable |

### ASDM at −10 V works well

Change **R13 from 2.2 k to 430 Ω** (or 470 Ω).  The divider then gives
Vgs ≈ −9.6 V, the ASDM reaches its 62 mΩ region, and the SS54 leakage only
pulls it back to ≈−7.3 V at 85 °C — still well on.  Add **Rgs = 10 k**
gate-to-source: the simulated `MID` floated to ≈16 V with the ASDM's larger
Ciss/Coss, and Rgs holds it at VUSB (Vgs = 0 when the PSU is present).

| ASDM, R13 = 430 Ω | Vgs | V(Load) | Q3+Q4 | Tj (TO-252, 50 °C/W) |
|---|---:|---:|---:|---|
| 1 A / 25 °C | −9.63 V | 14.041 V | 130 mW | ≈28 °C |
| 1 A / 85 °C | −7.31 V | 13.965 V | 208 mW | ≈90 °C |
| 2 A / 25 °C (peak) | −9.59 V | 13.883 V | 516 mW | ≈38 °C |
| 2 A / 85 °C (peak) | −7.26 V | 13.730 V | 825 mW | ≈106 °C |
| 2 A / 85 °C, low-leak SS54 | −8.59 V | 13.795 V | 693 mW | ≈102 °C |

The 10 mA divider costs ≈143 mW at 25 °C and ≈156 mW at 85 °C.  At 1 A that is
~1 % of the load; at 2 A peak it is negligible.  At the 0.5 A operating point
the PMOS loss is only ≈31 mW (25 °C) / ≈61 mW (85 °C), so the bias and the
PSU-present R13 drain dominate the efficiency.  TO-252 has plenty of thermal
margin; the 60 V/±20 V ratings cover the fault and automotive transients.

**But the 430 Ω is not free.**  R13 is across VUSB.  When the PSU is present,
VUSB ≈ 14.9 V and R13 draws **34.7 mA / 517 mW** — a 1 W resistor and 3.7 % of
the 1 A load (7.4 % at 0.5 A).  The 10 k Rgs does not change this; it is
gate-to-source, not across VUSB.  If the PSU is the normal operating source,
this is a significant continuous penalty.

A lower-drain passive alternative is a **10 V zener shunt**: Rg = 100 Ω from
VUSB to the gate, Rpd = 680 Ω gate-to-ground, 10 V zener gate-source.  The
zener clamps Vgs at −10 V; Rpd must sink more than the SS54 leakage (≈8.6 mA
at 85 °C), which is why 680 Ω (14.7 mA at 10 V) is used, not 10 k.  Simulated:
1 A/85 °C gives 181 mW and Vgs ≈−7.4 V (the simple zener model has a soft knee;
a real BZX84C10 at ~2 mA clamps near 10 V); PSU-present drain is
14.9²/680 = 327 mW.  Still not free, but 0.19 W better than 430 Ω.  A 10 k
pull-down does **not** work with SS54: the leakage raises the gate and the
zener never reaches its knee (simulated Vgs −6.9 V at 25 °C, −2.7 V at 85 °C,
load collapse).

### The 10 V zener

* **With the AO3401A:** keep it as the single-fault clamp.  10 V is the right
  value; a 12 V zener's upper tolerance is at the ±12 V limit.  It does not
  conduct in normal operation (Vgs −3.6…−4.1 V).
* **With the ASDM60P12 + 430 Ω divider:** not needed.  Vgs(max) is ±20 V, and
  the Rfb-open fault with R13 = 430 Ω is −14.2 V (−13.6 V with Rgs = 10 k).  A
  10 V zener would sit at the normal −9.9 V operating point and may conduct,
  wasting current.  If you want a clamp anyway, use 15 V (above the normal
  drive, below ±20 V).
* **In the 680 Ω zener-shunt version:** the 10 V zener is the gate-drive clamp
  (not a fault clamp); it holds Vgs at −10 V against the SS54 leakage, and Rpd
  must be small enough to sink that leakage.
* With the existing Rfb/R13 divider, a 10 V zener **cannot set** the ASDM's
  −10 V drive: the divider only gives −4.1 V, so the zener never reaches its
  knee.  The zener has to be used as a shunt (Rg + Rpd + zener), not as a clamp
  on the divider.

### What to build

1. **ASDM60P12 + SS54 + R13 = 430 Ω + Rgs = 10 k, no zener:** works — 130 mW
   at 1 A/25 °C, 208 mW at 1 A/85 °C, ≈31/61 mW at 0.5 A, 516/825 mW at 2 A
   peak, 60 V/TO-252 margin.  The catch is **517 mW in R13 whenever the PSU is present**; if the
   PSU is the primary source, that is 3.7 % of a 1 A load and needs a 1 W
   resistor.  Accept it for simplicity, or use the 10 V zener + 680 Ω shunt
   (≈327 mW) / an active driver.
2. **Lowest PSU drain with the required PMOS switch:** AO3401A + SS34 + 2.2 k
   divider + 10 V zener fault clamp.  101 mW at PSU present, 259 mW at
   1 A/85 °C, 990 mW at 2 A/85 °C (peak).  This keeps the battery disconnected
   when the PSU is available.  The SS54 cannot be used here: its 85 °C leakage
   (≈8.5 mA) pulls the 688 Ω Thevenin gate node up and the AO loses its drive.
3. **A diode ORing is not acceptable** for this requirement: it cannot
   guarantee the battery is disconnected when the PSU is available (the PMOS load-switch function is mandatory).
4. Do not use the AO3401A with SS54 at −4.1 V for a hot 85 °C design; the
   SS54 leakage pulls Vgs toward ≈−1.4 V, i.e. barely enhanced and high
   Rds(on).

The ASDM model here is an estimate: the datasheet only guarantees 62 mΩ at
−10 V and Vgs(th) = 1.9 V; the −4.1 V Rds(on) and the 85 °C subthreshold
behaviour are fitted, so treat the 1 A/85 °C −4.1 V failure as a strong trend,
not a precise number.  The −10 V case is well supported by the 62 mΩ @10 V
datasheet point.

---

## 10. Revision 4 — active gate driver (BC558 + 2N7002) and PSU UV/retry

The 430 Ω passive divider is replaced by an active driver.  The key change is
that the PNP's emitter is the **PMOS source (`MID`)**, not VUSB:

* **BC558 PNP:** emitter `MID`, collector `G`, base `B`; `Rbe = 10 k` from
  `MID` to `B`.
* **2N7002:** drain `B`, source ground, gate `GPIO`; `Rgpio = 10 k` to ground.
* **Gate:** `Rg = 10 k` from `G` to ground; **10 V zener** from `G` to `MID`.

GPIO/comparator high → 2N7002 on → PNP on → `G` pulled to `MID` → **battery
off**.  GPIO low → 2N7002 off → PNP off → `Rg` pulls `G` down → zener clamps
`Vgs = −10 V` → **battery on**.  Because the PNP references the source, the
switch can be turned off even when the PSU is below the battery, and the SS54
leakage at VUSB no longer reaches the gate.

### Simulated driver (ASDM60P12 + SS54)

| Case | PSU state | V(Load) | Battery current | Vgs | Battery |
|---|---:|---:|---:|---:|---|
| 1 A / 25 °C | on | 14.494 V | 0.0000 A | −0.012 V | off |
| 1 A / 25 °C | off | 14.046 V | 1.0004 A | −9.938 V | on |
| 1 A / 85 °C | on | 14.665 V | 0.0000 A | −0.014 V | off |
| 1 A / 85 °C | off | 14.020 V | 1.0004 A | −9.925 V | on |
| 0.5 A / 25 °C | off | 14.123 V | 0.5004 A | −9.939 V | on |
| 0.5 A / 85 °C | off | 14.110 V | 0.5004 A | −9.926 V | on |

The gate drive stays at −9.9 V at 85 °C (the passive divider fell to −7.3 V),
so the PMOS loss is 124 mW at 1 A/25 °C and ≈150 mW at 1 A/85 °C; at 0.5 A it
is ≈31/38 mW.  Driver bias is ≈1.4 mA / 20 mW from the PSU when the battery is
off, and ≈0.42 mA / 6 mW from the battery when it is on — versus 517 mW in the
430 Ω divider.

### UV comparator and 3-failure latch

The 11.5 V threshold is too low for a 15 V rail with a 14.2 V battery: the load
would sag to ≈11 V before the switch, and the CAN nodes may reset.  A better
pair is **UV = 13.5 V, recovery = 14.5 V** (1 V hysteresis, 10 ms debounce).
The comparator output can drive the 2N7002 gate directly:

* PSU good (above 14.5 V) → comparator high → 2N7002 on → **battery off**.
* PSU UV (below 13.5 V) → comparator low → 2N7002 off → **battery on**.

This is a hardware fail-safe: the battery is on when the PSU is bad/absent,
independent of the MCU.  The MCU only counts the UV events and latches after 3:

1. `PSU_OK`: battery off; monitor the PSU.
2. `UV` event: battery on; alert "on battery"; increment the failure counter if
   this is a retry (debounce 10 ms; minimum 100 ms between counts).
3. The PSU recovers no-load → comparator high → battery off; the load is
   re-applied; if the PSU sags again, UV → battery on; count.
4. After **3 failures**, the MCU asserts the latch (a diode/GPIO pulls the
   2N7002 gate low, holding the battery on), sends "PSU failed, latched", and
   stops retrying.
5. Re-arm only on a power cycle or an explicit service command.

The 220 µF holds the load during the comparator response: at 1 A the load falls
at 4.5 V/ms, so a 0.1 ms response is <0.5 mV; the 10 ms debounce is ≈45 mV.
The retry cycle is self-timed by the PSU recovery, so there is no firmware
timer to fight; the hysteresis + debounce + 3-count latch prevents the
faulty-PSU oscillation.

The comparator can be the MCU's internal comparator/ADC with hysteresis, or an
external comparator (e.g., TLV3012) for a hardware override.  The 10 V zener
remains the gate-source clamp; it carries only ≈0.42 mA.

---

## 11. Revision 5 — 3 ms GPIO sequence on the updated .asc

The updated `.asc` places Q1 (PNP) with **emitter at `V_Batt`**, collector on a
gate node **separate from VUSB**, base via R1 = 10 k to M1 (2N7002) drain; M1
gate via R2 = 330 Ω / R3 = 10 k from GPIO; R13 = 2.2 k gate-to-ground; Rfb =
1 k (VUSB–Load, leftover); no Rbe, no zener; Q3/Q4 still AO3401A and D9 still
SS34.  The gate node is separate from VUSB, so the D9 leakage no longer reaches
the gate — that part is right.  The Q1/M1 placeholders have no Value; the
simulation uses Q1 = BC558 and M1 = 2N7002.

Simulated sequence: GPIO low at 0; PSU plugs at 50.1 ms; GPIO high at 53.1 ms;
PSU off at 100.1 ms; GPIO low at 103.1 ms.  1 A / 0.5 A, 25 / 85 °C.

| Case | 5 ms (batt) | 51 ms (3 ms overlap) | 55/75 ms (PSU) | 101 ms (3 ms gap) | 105 ms (batt) | Vload min |
|---|---:|---:|---:|---:|---:|---:|
| Fixed, 1 A/25 | −1.002 A, 14.046 V | **+1.127 A**, 14.373 V | 0 A, 14.522 V | 10.247 V | −1.002 A, 14.046 V | **2.526 V** |
| Fixed, 1 A/85 | −1.002 A, 14.021 V | **+1.565 A**, 14.480 V | 0 A, 14.689 V | 10.413 V | −1.002 A, 14.021 V | **2.531 V** |
| Fixed, 0.5 A/25 | −0.502 A, 14.123 V | **+1.355 A**, 14.408 V | 0 A, 14.598 V | 12.456 V | −0.502 A, 14.123 V | **7.786 V** |
| As-drawn, 1 A/25 | −1.000 A, 14.074 V | +0.986 A, 14.324 V | **−7.8 mA**, 14.472 V | 10.199 V | −1.000 A, 14.074 V | 2.524 V |
| As-drawn, 1 A/85 | −1.000 A, 14.071 V | +1.548 A, 14.399 V | **−7.8 mA**, 14.632 V | 10.359 V | −1.000 A, 14.071 V | 2.529 V |

### Problem 1 — the 3 ms PSU-off gap collapses the load

At 1 A, 220 µF holds only ≈3.2 ms of time constant, so the 3 ms gap discharges
the load from 14.5 V to **10.2 V at 101 ms and to 2.5 V before the battery
turns on at 103.1 ms**.  The load UVLO is 2.7 V, so the CAN node resets.  At
0.5 A the minimum is 7.8 V — still a large dip.  Holding 1 A for 3 ms with
<1 V droop would need >3 mF, not a practical increase.  **The battery must be
switched on within ~10–20 µs**, which means the hardware comparator, not the
3 ms firmware, has to drive the gate on the PSU-loss edge.

### Problem 2 — the 3 ms PSU-on overlap back-charges the battery

With the battery still on for 3 ms after the PSU plugs, the PSU (15 V) charges
the 14.2 V battery through the PMOS: **1.13 A at 25 °C, 1.57 A at 85 °C**, so
the PSU current is 2.13–2.57 A and D9 carries the same.  The XL1509 is a 2 A
buck, so this is at or over its rating.  At 0.5 A the back-charge is still
1.36 A.  The battery should be turned **off before or at the PSU plug**; the
3 ms delay is on the wrong edge for the plug event.

### Problem 3 — the as-drawn emitter at V_Batt drains the battery

Because the PNP emitter is at `V_Batt`, the R13 gate pull-down current comes
from the battery even when the PSU is present: **−7.8 mA / ≈111 mW** at 55/75 ms
in both temperature cases.  That directly violates the “do not drain the
battery while the PSU is available” requirement.  The as-drawn gate also sits
at −14.1 V, over the AO3401A’s ±12 V rating.

Moving the PNP emitter to **MID** (the PMOS source), adding **Rbe = 10 k** and
the **10 V zener**, and using ASDM/SS54 gives 0 A battery current at 55/75 ms,
Vgs −9.98 V on and −0.015 V off.  The gate current then comes from the PSU
(≈6.6 mA) instead of the battery.

### What this means for the firmware abstraction

The 3 ms is fine for the **retry/latch/alert** logic, but it cannot be the
primary switch:

* PSU-loss edge: hardware comparator (UV 13.5 V) → battery on in <100 µs; the
  220 µF then holds the load within ≈50 mV.
* PSU-plug edge: hardware comparator (recovery 14.5 V) → battery off in
  <100 µs; the back-charge becomes negligible.
* The GPIO/firmware 3 ms handles the 3-failure counter, the CAN alert, and the
  latch to battery; it is not the fast path.

The D9 peak at the PSU plug is 7.5–9.3 A (220 µF/Cport inrush) even before the
3 ms overlap; the SS54 is a 5 A part and the XL1509 is a 2 A buck, so the
plug-in soft-start/current limit needs checking as well.
