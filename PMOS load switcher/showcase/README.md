# A discrete PMOS power mux, qualified at 470 Ω

**Echoes_V2 · hot-swappable load decoupler and voltage source selector**
4.2 V Li-ion cell / 5 V USB · 1–2 A · 0–50 °C · no comparator, no firmware

An abstract showcase of circuits 05 / 05B / 05C / 05D. The full argument, the
15-page report and every source number live in the
[combined report](<../Load decoupler and voltage source selector circuit - combined report.PDF>).

| Metric | Value | Where |
|---|---|---|
| Battery-path loss | **193 mW** | 1 A / 25 °C, Q1 + Q3/Q4 |
| Q4 junction | **87.3 °C** | 2 A / 50 °C, 470 Ω bleed |
| Standby drain | **5.4 nA** | latch off, battery isolated |

> The PDF version of this deck: [PMOS load switcher - abstract showcase.pdf](<PMOS load switcher - abstract showcase.pdf>).
> The interactive version: [open `index.html`](index.html) — on-screen arrows, swipe, optional keyboard.
> The single-file version: [PMOS-load-switcher.html](PMOS-load-switcher.html) — all slides, CSS, JS and figures in one file.

---

## 01 · The circuit — priority is topology, not firmware

![The circuit as built](figures/circuit_diagram.png)

The battery is not compared with USB by any comparator. The Q3/Q4 gates sit on
`VUSB`: when USB is present the gates are high, the pair is off and the battery
is blocked by body diode. When USB goes away, R13 pulls the gates down and the
pair conducts.

- **Q1** isolates the cell and blocks reverse current; the button latch holds it on.
- **D9** is an ORing element only — reverse blocking is Q3/Q4's job.
- **C11** (220 µF) carries the rail through every handover.
- One part changes in this study: **R13, 2.2 kΩ → 470 Ω**.

---

## 01b · The KiCad reference — the circuit as built

![Proposed circuit, KiCad reference](figures/proposed_circuit.jpg)

*Proposed circuit — the most important image: the board as built. Q1 latch,
Q3/Q4 priority pair, D9 SS34 ORing, R13 470 Ω.*

This is the PCB reference for every number in the deck. The button/GPIO network
holds Q1 on; the Q3/Q4 gates are the `VUSB` node; D9 only ORs USB; R13 sets the
gate bleed.

---

## 01c · The simulation model — what was tested

![Abstracted LTspice schematic](figures/abstracted_ltspice_schem.jpg)

*abstracted_ltspice_schem — the tested simulation model. Cell 100 mΩ / 100 nH,
USB cable 300 mΩ / 1 µH, 220 µF / 160 mΩ ESR, fixed 2 A sink, PWL timing
sources.*

The abstraction adds only what the bench cannot: controlled sources, cable
parasitics and a fixed sink. Every number in this deck comes from this model.

---

## 02 · The brief — four criteria, one envelope

| Criterion | What was asked | Verdict |
|---|---|---|
| Efficiency | Where does the power go on each path? | Battery fine, USB weak |
| Temperature stability | 0–50 °C at 2 A | Qualified with the 470 Ω bleed |
| Battery shelf life | Does the circuit drain the cell? | 5.4 nA; cell self-discharge dominates |
| Load driving limits | How much current, how hot? | 1 A assembled, 2 A next batch |

The envelope is **0–50 °C**, set by the battery. 70 °C and 85 °C are mechanism
demonstrations, not operating requirements.

---

## 03 · 100 ms of board life (2 A deck)

The 2 A deck runs 100 ms: button 10–40 ms, GPIO 20–75 ms, USB 50–60 ms, load
30–70 ms. (The 04 1 A benchmark uses a longer 200 ms sequence: button 10–75,
GPIO 20–120, USB 50–100.)

| Event | Result | What it proves |
|---|---:|---|
| 10 ms button press | 7.5 A peak | C11 charging through its own ESR |
| 50 ms USB plug-in | 2.55 A peak | inrush through the 301 mΩ cable |
| 60 ms USB removal | 3.49 V minimum | no brownout; the MCU rides through |
| standby / shutdown | 5.4 nA | Q1 and Q2 off, battery isolated |

### Output voltage over the same 100 ms

![V(Load), shipped 2 A / 25 °C](figures/load_voltage_100ms.png)

| Time | State | V(Load) |
|---|---|---:|
| 5 ms | off | 0 V |
| 21 ms | button on, 2 A load still off | 4.199 V |
| 31 ms | 2 A on battery | 3.595 V |
| 50–56 ms | USB present | 3.815 V |
| 60 ms | USB removed | 3.486 V (minimum) |
| 71 ms | load off | 4.199 V |
| 100 ms | end, 1 kΩ dummy decay | 3.691 V |

USB raises the loaded rail from **3.595 V to 3.815 V** at 2 A / 25 °C. At 1 A /
25 °C the same comparison is 3.906 V on the battery and 4.216 V on USB — the USB
path loses more, but it also delivers more power to the load. That is why the
efficiency columns below, not the raw milliwatt totals, are the fair comparison.

A 220 µF bank and a passive gate bias replace the comparator, the soft-start and
any firmware intervention.

---

## 04 · Efficiency — the battery path is fine, the USB path is not

![Loss at 1 A / 25 °C](figures/efficiency_split.png)

| Path | V(Load) | Element loss | Circuit efficiency | Source efficiency |
|---|---:|---:|---:|---:|
| Battery, 1 A / 25 °C | 3.906 V | 193 mW (PMOS) | 94.9 % | 92.6 % |
| Battery, 2 A / 50 °C | 3.573 V | 851 mW (PMOS) | 89.1 % | 84.8 % |
| USB, 1 A / 25 °C | 4.216 V | 430 mW (D9) | 88.5 % | 83.1 % |
| USB, 2 A / 50 °C | 3.880 V | 828 mW (D9) | 87.7 % | 77.1 % |

At 1 A the USB path delivers **4.216 V** (4.216 W) versus **3.906 V**
(3.906 W) on the battery, so its absolute loss is larger partly because the load
takes 8 % more power. It is still less efficient: **83.1 %** source-to-load
versus **92.6 %** cell-to-load — a 9.5-point gap that the efficiency columns,
not the milliwatt totals, capture. The penalty is the Schottky and the harness,
not the pair: 430 mW in D9 plus 302 mW in the cable at 1 A; at 2 A the cable
alone is 1.22 W.

---

## 05 · Temperature — a temperature-driven bias collapse

![The gate node floats up](figures/combined_mech.png)

D9's reverse leakage rises with temperature; R13 is the only path down from the
floating gate node. As temperature rises, leakage rises, `V(VUSB)` rises,
`|VGS|` collapses and the pair conducts worse — which raises the drop and the
leakage again.

At 50 °C the gate node sits at **0.62 V with 470 Ω**, but **1.28 V with 1.1 kΩ**.
Temperature is the trigger; the gate node is the mechanism. The silicon's own
temperature coefficient is the small part: with the gate held stiff the pair is
516 mW at 25 °C and 568 mW at 85 °C.

> The trigger is thermal. The failure mechanism is electrical — and the bleed
> sets the operating point.

---

## 05b · The node to probe — SS34 leakage

![VUSB highlighted while D9 is reverse-biased](figures/ss34_leakage_collapse.jpg)

*SS34_leakage_collapse — the `VUSB` net highlighted (magenta) while D9 is
reverse-biased. This is the Q3/Q4 gate-bias node, and the one to probe on the
bench.*

The schematic is the same board as the reference; only the `VUSB` net is
highlighted. D9 leakage is the only current into the node; R13 is the only path
down. At 50 °C the model predicts **0.615 V with 470 Ω**, against 1.28 V with
1.1 kΩ.

---

## 06 · The fix — one resistor sets the operating point

![Q4 junction at 2 A / 50 °C](figures/r13_tradeoff.png)

| R13 | Tj at 50 °C, nominal | Tj at 50 °C, 5× leakage | Outcome at 5× |
|---|---:|---:|---|
| **470 Ω (shipped)** | **87.3 °C** | **138.9 °C** | hot, still delivers 2 A |
| 733 Ω (3 × 2.2 kΩ) | 89.9 °C | 318 °C | collapses |
| 1.1 kΩ (2 × 2.2 kΩ) | 94.7 °C | 370 °C | collapses |
| 2.2 kΩ (previous) | 132 °C | — | fails a derated limit |

470 Ω buys **45 °C of junction** against the old 2.2 kΩ, **10 °C of ambient
headroom** under the strictest 100 °C rule, and a graceful response to a 5×
leakage error — for one cent, one BOM line and 39 mW on USB.

> Choose the resistor for the direction it fails, not for the nominal junction.

---

## 07 · Thermal verdict — the 2 A corner is inside the envelope

![Q4 junction across the envelope](figures/combined_tj.png)

| Limit | Ambient where reached | Headroom at 50 °C |
|---|---:|---:|
| 100 °C conservative | 60.0 °C | 10.0 °C |
| 125 °C industrial | 73.9 °C | 23.9 °C |
| 150 °C absolute | 83.4 °C | 33.4 °C |

At 2 A / 50 °C, Q4 is **87.3 °C** — 58 % of its rating. Assembled XR5P04 boards
are qualified at **1 A**: 60 °C typical, 74 °C at the worst-case threshold, both
at 50 °C ambient. The 2 A point returns with the AO3401A batch.

*First-order Tj = Tamb + 125 °C/W · P(Q4). It ignores self-heating feedback, so
every junction number is optimistic.*

---

## 08 · Order inversion (5B) — it changes nothing

| Case | As built | Reversed | Difference |
|---|---:|---:|---:|
| 1 A / 25 °C | 129.6 mW | 129.6 mW | 0.0 mW |
| 1 A / 50 °C | 142.0 mW | 142.0 mW | 0.0 mW |
| 2 A / 25 °C | 533.0 mW | 531.9 mW | −1.1 mW |
| 2 A / 50 °C | 589.1 mW | 587.7 mW | −1.5 mW |
| 2 A / 85 °C | 1017.4 mW | 1014.0 mW | −3.4 mW |

Q3 carries the same current in either orientation, and the channel resistance
does not depend on which end is called the drain. The blocking test agrees to
0.01 % from 2 A to 6 A, including a rail sagged 1.8 V below the cell.

Earlier work showed common-drain 21 % lower at 2 A / 85 °C — but that was the
weak-bleed build after its gate drive had already failed, with Q6's body diode
taking over. With the shipped 470 Ω bleed both builds are 1.01 W: hot, outside
the envelope, but no longer a collapse.

> Keep the PCB common-source order. Reversing Q3 produces the same circuit, not
> a trade-off.

---

## 09 · Verdict — qualified, with the bleed fixed

| Configuration | Load | Q4 at 50 °C ambient | Status |
|---|---|---:|---|
| XR5P04, assembled boards | 1 A | 60 °C typ / 74 °C worst | **ships** |
| AO3401A, next batch | 2 A | 87.3 °C | **qualified** |

The one assumption left is the SS34 reverse leakage: a hand fit at the
datasheet maximum. Bench `V(VUSB)` at 50 °C is predicted at **0.615 V** — the
single measurement that settles the remaining uncertainty.

No comparator, no soft-start, no second capacitor bank, no firmware change.
One resistor, one BOM line, and 39 mW of static loss on USB.

> The design was not wrong for its load. It was under-biased for its temperature.

---

## 10 · Forward path — delete the bias node

| | Discrete, as shipped | TI TPS2121 | TI LM66200 |
|---|---:|---:|---:|
| Loss at 2 A / 50 °C | 851 mW battery / 832 mW USB | 224 mW | 160 mW |
| Efficiency, circuit | 89.1 % | ≈ 93.7 % | ≈ 94.5 % |
| Junction at 50 °C | 87.3 °C (Q4) | ≈ 66 °C | ≈ 78 °C |
| Quiescent | 5.4 nA standby | 300 µA running | 1.32 µA |
| Range / current | 4.2 V cell / 5 V USB | 2.7–22 V / 4.5 A | 1.6–5.5 V / 2.5 A |
| Protection | none | ILIM · OV · PR1 | none |

The integrated mux does not win on loss. It removes the leakage-sensitive node —
and the failure mode with it. Keep the discrete for 1 A on the assembled boards;
fit the TPS2121 where 2 A must be qualified, or where 22 V / 4.5 A / current
limit matter. The LM66200 is the lower-loss, lower-Iq, half-price part at 1 A —
its 2.5 A ceiling is the only reason it is not the default.

---

## Running the web deck

The deck comes in two forms:

- **Single file:** `PMOS-load-switcher.html` (≈ 2.3 MB) embeds the CSS, JS and
  all nine figures. Open it directly; no server, no external assets. This is the
  version to put on a phone or send to someone.
- **Multi-file:** `index.html`, `styles.css`, `app.js` and `figures/`. Serve the
  folder for development or when editing the deck.

For the multi-file version:

- **Computer:** from this folder, run `python -m http.server 8000`, then open
  [http://localhost:8000](http://localhost:8000).
- **Phone on the same network:** run `python -m http.server 8000 --bind 0.0.0.0`
  and open `http://<computer-ip>:8000`. Keep it on a trusted network.
- **Navigation:** the on-screen arrows and swipe work everywhere; a keyboard can
  also use ← / →, PageUp / PageDown, Home and End.
- **Deep link:** `index.html?slide=9` opens the VUSB slide directly.

Rebuild the single file after editing:

```powershell
python tools/bundle_web_deck.py
```

The single file embeds the slides and figures; the PDF/Markdown/source links in
it still expect the `showcase/` folder.

Opening `index.html` directly from disk works in most browsers, but some block
local image files; if the figures are blank, use the local server above.

## Sources

- [Combined 05–05E report](<../Load decoupler and voltage source selector circuit - combined report.PDF>) — the full argument, 15 pages
- [Shipped 470 Ω dataset](../report/data/05_combined_shipped.json) · [5× leakage matrix](../report/data/05_combined_bleed.json) · [USB / order data](../report/data/05_combined_usb_order.json)
- [05D temperature study](../schematics/05D_overheating_performance_degradation/README-05D.md) · [05C split-load benchmark](../schematics/05C_load_switcher_drain_source_compare/README-05C.md)
- [Workspace guide](../README.md) · [Working notes](../COMBINED_REPORT_NOTES.md)
- Voltage trace: [load_voltage_100ms.png](figures/load_voltage_100ms.png) — LTspice raw of `shipped_25C` (2 A / 25 °C, 470 Ω)
- Deck source: [`tools/build_presentation.py`](../tools/build_presentation.py) · charts: [`tools/make_showcase_figures.py`](../tools/make_showcase_figures.py)

*12 November 2026 · abstract showcase · circuits 05 / 05B / 05C / 05D*
