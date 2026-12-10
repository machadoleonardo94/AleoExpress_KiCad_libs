# Combined report 05 / 05B / 05C / 05D / 05F — working notes

Status: **the report is built.** This file remains the reasoning record behind it —
scope decisions, the trim plan, and every number's provenance.

> **12 Nov 2026 — trimmed for publication.** The trim plan in §1 has been executed:
> the folder is now 252 files / 21.3 MB. See [PUBLISHING.md](PUBLISHING.md) for what
> was kept, archived and deleted, and [showcase/](showcase/README.md) for the
> presentation.

- Deliverable: `Load decoupler and voltage source selector circuit - combined report.PDF`
  (16 pages, A4, root folder; §5b is the 05F load × temperature map)
- Builder: `tools/build_combined_report.py` — figures + PDF, house style of the 05D report
- Data: `tools/gen_05_combined_data.py` → `report/data/05_combined_shipped.json`
  (shipped **470 Ω** family, 14 temperatures + 1 A corners; 1.1 kΩ control reproduces 05D exactly)
- Robustness: `tools/gen_05_bleed_matrix.py` → `report/data/05_combined_bleed.json`
  (470 / 733 / 1100 Ω × nominal SS34 × 5× leakage, 8 temperatures)
- 05F map: `tools/gen_05F_cases.py --run` → `schematics/05F.../results/05F_summary.json`
  (156 transient points, 0.5–3 A × 25/40/50/75/85/95 °C, R1 = 1 kΩ, fixed sink)
- Proofing: all 16 pages rendered and inspected; no overlaps, no stray text

Settled after this file was first written, in order:

1. The envelope is **0–50 °C** because the battery is rated to 50 °C — 85 °C is a stress
   point, not a requirement.
2. **The discrete solution is the subject**; TPS2121 is the forward path and replaces
   Q3/Q4 *and* D9 *and* the bias network, leaving Q1 as the dominant loss.
3. 05E / DMP6023LE is a **thought exercise** — Q1 only, 5–20 V sources, not batteries.
4. **R13 = 470 Ω, not 1.1 kΩ.** The 2 × 2.2 kΩ proposal was penny-wise: measured, it is
   45 °C hotter than 470 Ω at the envelope top and, at a 5× leakage error, it **collapses**
   (370 °C) where 470 Ω merely runs hot (139 °C). See `§5 · Why 470 Ω` in the report.

Scope as briefed:

| Circuit | Role |
|---|---|
| **5** | Topic: hot-swappable discrete OR / PMOS load selector with load decoupling |
| **5B** | Impact of inverting the switch order |
| **5C** | Deeper simulation complexity |
| **5D** | Operational temperature limits |

Decision criteria: efficiency · temperature stability · battery shelf life · load
driving limits. Named edge case: **2 A load at 50 °C ambient**.
Final proposal under review: the circuit works with common part numbers as a
discrete understanding of a priority mux power source; the recommended elegant
solution is the integrated **TI TPS2121**.

---

## 0. What is actually in this folder

612 files, **1,126.7 MB**, of which **1,112.0 MB (98.7 %) is LTspice binary
waveform data** in 29 `.raw` / `.op.raw` / `.log.raw` files. The human-readable
evidence — logs, PNGs, CSVs, JSON — is about **15 MB**.

Provenance finding: the pre-migration tree
`C:\Users\macha\OneDrive\Documentos\LTspice\PMOS decoupler` **still exists** and
holds an identical tree (609 files / 1,126.6 MB). This workspace is a *copy*, not
a move. Every generated `.cir`/`.net` still hard-codes the old absolute path
(**255 files**), so re-running a case here loads models from the other tree.

Documentation that actually exists (the "placeholder docs"):

- `README.md` — master narrative, all five circuits, reference design, mapping table
- `schematics/04_load_switcher/README.md` — 1 A cold-start benchmark
- `schematics/05C.../README-05C.md` — split-load benchmark + 11 Nov v10 update
- `schematics/05D.../README-05D.md` — the temperature study (the most complete document here)
- `schematics/05C.../results/05C_update_summary.md`, `05D.../results/05D_summary.md` — tables only
- `References/README.md`, `waveforms/README.md`, `06`/`07`/`08` READMEs
- Three PDFs: base (05), 05C report, 05D report — the 05C and 05D PDFs are the
  only finished artefacts and between them already contain most of the needed figures.

**No document exists for circuit 5 or 5B as such.**

---

## 1. What to trim

Four tiers. Absolute paths verified; nothing deleted yet.

### Tier A — delete: regenerable binary, no evidential value (~1,112 MB, 98.7 %)

1. **`tmp_compare_05/` and `tmp_compare_05B/` — 299 MB each, 598 MB.**
   Scratch working directories with stale absolute paths. `05B.log` and `05.log`
   both terminate in the same copy-paste fault:
   `.meas tran Im3_shelf FIND Id(M3)` → **`Current not found`** (the netlist has no
   M3). Neither produced a single measurement. `05B.raw` and `05.raw` are 299 MB
   each of data that no script ever read.
2. **All `*.raw`, `*.op.raw`, `*.log.raw`, `*.db`** — 1,112 MB across 29 files, of
   which the largest are the two 299 MB scratch dumps above, then six ~53 MB 05C
   dumps and four ~27 MB order dumps.
   - `waveforms/` is 300.9 MB / 7 files. Its own README says the 05C baseline and
     the 15 V dump are "safe to delete"; the four `05C_update_*.raw` are called
     "key waveforms" but are reproducible from `.cir` + LTspice.
   - `schematics/05C.../sim/cases/*.raw` is the single biggest in-folder driver:
     05C is 214.2 MB of which ~212 MB is four sequence raws plus four order raws.
   - `.db` files are all 0 bytes.
3. **`__pycache__/`** — 5 `.pyc` files in `tools/`.

Net effect: the folder becomes ~15 MB.

### Tier B — keep in the repository, exclude from the report: different problem

4. **`schematics/07_15V_switcher/`** (127 files) and
   **`schematics/08_15V_switcher_gpio/`** (10 files), plus
   `waveforms/15v_switcher_200ms.raw` (36.6 MB).
   A 15 V CAN-bus / 14.2 V lead-acid re-target with Q1/Q2 removed, a different
   load and a different voltage domain. It is a *derivative* study with its own
   README and its own conclusions (SS54/ASDM60P12, R13 430 Ω, 10 V zener, 3 ms
   GPIO). Including it would double the report and confuse a 4.2 V/5 V priority-mux
   story. **Recommendation: separate deliverable, referenced in one sentence.**
5. **The XR5P04 branch.** `models/XR5P04*.lib` (12 copies each of `.lib` and
   `_fit.lib`), `examples/xr5p04_id_vds.csv`, `tools/fit_models.py`. XR5P04 is
   referenced by exactly one deck — `02_improved_pmos_decoupler`, a superseded
   component choice. The study uses **AO3401A** throughout.
6. **`models/SS34_fit.lib` (12 copies) and `SS34_leak5.lib`** — referenced by no
   deck. Only `SS34.lib` is live (135 references). Note `SS34.lib` *is* the
   leakage-relevant model (`Isr=0.2m`, `Nr=4`), so it must stay.
7. `schematics/06_kicad_reference/` — one `.kicad_sch`. Keep as the readable
   reference; do not present.

### Tier C — keep, do not present: version control of the direction taken

8. **`01_pmos_decoupler_original/`, `02_improved_pmos_decoupler/`,
   `03_readable_pmos_decoupler/`, `04_load_switcher/`** — the exploration lineage
   (original → improved → readable → KiCad-referenced). Total ~2 MB, so there is no
   space argument; the argument is legibility. Present at most **one** "how we got
   here" line, and only `04` supplies data the study still uses (the 1 A / 25 °C
   205.8 mW benchmark and the leakage measurements).
9. **`05_load_switcher_source_selector/` and
   `05B_load_switcher_source_selector_reverse_pmos/`** — these are *stubs*, 11 files
   and 0.0 MB of results each: a `.asc`, a `models/` copy, and the failed log from
   Tier A. Circuit 5's verified behaviour lives in `04` (benchmark) and `05C`
   (instrumented comparison); 5B's question is answered by 05C's order table.
   **These two folders contribute no evidence and must not appear as "results".**
10. **`05E_Better_Q1_with_power_mux/`** (added during this session, 1 file, 11 KB) —
    a placeholder, not a study: the 05D deck with Q1 relabelled DMP6023LE-13 and an
    unconnected `Digital\or` symbol named `TPS2121`. No netlist, no model, no cases,
    no results, and it cannot be netlisted as it stands. **Keep the idea, do not
    present the artifact** — see §3.9. If it becomes a section it must be re-drawn
    and simulated first.
11. **13–14 duplicate copies of each `models/*.lib`.** Harmless (~250 KB) and
    functionally required, because every `.asc` contains `.lib models\...` relative
    to its own folder. Keep; never show.
11. **`_acl_recovery/`** (3 files) — created by me during this session to repair a
    Windows file-permission failure that blocked shell access to the workspace.
    Not part of the study. It holds a rollback script; say the word and I will
    remove it.

### Tier D — the presentation evidence set (~25 files)

Reference imagery: `References/Proposed circuit.jpg` (KiCad proposal — the circuit
as built), `References/ltspice_05D.jpg` (the LTspice abstraction — the circuit as
simulated), `References/abstracted_ltspice_schem.jpg`, `References/Echoes_V2.pdf`,
`References/Echoes_V2_bom.csv`, and `References/Marajoara_V3.kicad_sch` (the second
board the findings port to — §3.8; if it is presented at all it is one thumbnail and
one sentence, not a section).

Numerical evidence: `04/README.md` + `load_switcher_200ms.log`;
`05C/README-05C.md`, `results/05C_update_summary.{md,json}`,
`results/05C_states.csv`, `results/05C_analysis.txt`;
`05D/README-05D.md`, `results/05D_sweep.csv`, `results/05D_summary.{md,json}`.

Figures — there are **22 candidate PNGs**; I would carry 8:

| Keep | Why |
|---|---|
| `05D/05D_q4_tj.png` | The 150 °C crossing; answers 5D directly |
| `05D/05D_gate_bias.png` | V(VUSB) / VGS collapse — the failure mechanism |
| `05D/05D_r1_tradeoff.png` | R1 = 1 kΩ is the recommendation, in one picture |
| `05D/05D_limits.png` | How-hot-can-we-go, as a limit map |
| `05C/05C_update_thermal50.png` | The 2 A / 50 °C edge case |
| `05C/05C_update_boundaries.png` | Cell/cable band sensitivity |
| `05C/05C_pmos_loss_AB.png` | 5B: the order inversion, A/B |
| `04/load_switcher_currents_200ms.png` | Handover + the 9.8 A decoupling surge |

Drop: `05C_battery_current`, `05C_mode_swap`, `05C_shutdown_decay`,
`05C_update_battery_loss`, `05C_update_order`, `05C_update_collapse`,
`05C_update_transients`, `05C_update_bench`, `04/load_switcher_pmos_loss`,
`04/load_switcher_leakage_zoom`, and `05D/05D_efficiency`,
`05D/05D_transients`, `05D/05D_loss_breakdown`, `05D/05D_selector` — their content
is already in a table or in one of the eight above.

---

## 2. Context from the placeholder documentation

The documents are not prose — they are decision records. What each one fixed:

**`README.md`** establishes the use case (`Echoes_V2`, compact ESP32 audio board),
the LTspice↔KiCad reference mapping, and the rule that each schematic folder
carries its own `models/` copy so `.lib models\...` resolves without editing the
`.asc`. It is the only place that states the TP4056 is treated as absent
(unsoldered) for the benchmark, so VUSB supplies the load path only and no charge
current is modelled.

**`04/README.md`** froze the 1 A / 25 °C baseline: 200 ms cold-start sequence,
205.8 mW total PMOS loss, D9 429 mW on the USB path, 5.408 nA standby leakage.
Its closing calculation — 2000 mAh ÷ 5.4 nA ≈ 42,300 years, immediately followed by
"practical Li-ion self-discharge gives 23–35 months to 50 %" — sets the convention
that shelf life is quoted twice: circuit-only, and as actually limited by the cell.

**`05C/README-05C.md`** introduces the split-load method (one load at a time, 5 ms
offset) that makes the loss comparison fair, and the revision history v1→v11. Two
of those revisions are the ones to remember in the report: **v8** redefined the
reference as the PCB arrangement Q3/Q4 + D1, and **v10** added the boundary bands,
the stiff-gate order comparison and the fixed-sink 55/70/85 °C cases. The fixed
sink is the key methodological choice — the interactive `IloadUV` foldback would
have hidden the 85 °C brown-out.

**`05D/README-05D.md`** is the temperature study and carries the mechanism
argument. It fixes three things: R1 = 1 kΩ as the adopted default at the time of
writing (replacing the original 2.2 kΩ — **since superseded by the shipped
2 × 2.2 kΩ = 1.1 kΩ change of §3.4a, which lands within 1.5 °C of it and adds no
BOM line**), the stiff-gate family as a *diagnostic* rather than a build
("Diagnostic only: separates temperature-only loss from the leakage bias"), and
Tj = Tamb + RthJA·P with 125 °C/W (AO3401A SOT-23, 1 in² 2 oz Cu) and 45 °C/W
(SS34 in D_SMC) — explicitly *ignoring self-heating feedback*, hence optimistic.

**`waveforms/README.md`** declares the `.raw` files regenerable and not part of the
schematic. This is the documentary licence for Tier A.

Choices the documents encoded, worth carrying forward as design intent:

- Priority is enforced by *blocking the battery* when USB is present (the PMOS pair
  turns off because the gates sit on the 5 V node), not by a comparator. This is
  the "discrete understanding of a priority mux".
- The battery is isolated by Q1, behind the button latch, so the board leaks
  5.4 nA when off. **This is what makes the shelf-life number possible** — and it
  constrains where any replacement IC may sit (see §3.5).
- D9/D1 is an ORing element only; reverse blocking is not its job, and it was
  deliberately not replaced by a diode-OR because a diode cannot guarantee battery
  isolation when the PSU is available.
- All parts are common LCSC lines (PMOS C42456992, 2N7002K C65189, SS34 C8678,
  1N4148W C83528, C11 C2162971, BT3 C2888502).

---

## 3. Key findings to present

### 3.0 Operating envelope — 0 to 50 °C, set by the battery

**The battery is rated to 50 °C or less, so 50 °C is the top of the operating
envelope and 85 °C is not a requirement.** This governs how the temperature data is
presented and it simplifies the report considerably:

- **The requirement is 0–50 °C at 2 A.** That is the corner the design must meet, and
  the only one that needs a verdict.
- **70 °C and 85 °C are mechanism demonstrations, not operating points.** They exist
  to show *why* the discrete selector degrades — the leakage-versus-bleed collapse —
  and to establish how much margin exists above the envelope. They should be labelled
  as such, once, and not treated as conditions the design has to survive.
- **The 85 °C "feasible with the IC" claim is withdrawn.** It was the wrong selling
  point: with the battery capping ambient at 50 °C, no solution needs to work at
  85 °C, and arguing for one invites a requirement that does not exist.
- With USB present the battery is isolated, so its 50 °C rating technically does not
  bind — but the board sits in the same enclosure, so 50 °C remains the design ambient
  and the USB-path element (D1 at 87 °C) is inside it anyway.

What the envelope does to the headline: **the discrete solution qualifies at 2 A over
the full 0–50 °C envelope, but only after the gate bleed is halved.** At 50 °C the
2.2 kΩ original is 132 °C — a fail against any 100 °C derated limit — while the
1.1 kΩ (2 × 2.2 kΩ) is **94.7 °C**, which passes a 100 °C limit by 5 °C and the
150 °C rating by 55 °C. **The resistor change is the difference between compliant and
not**, which is a much stronger statement than "it saves some loss".

The honest residual: 5 °C of margin against a derated limit, with a first-order Tj
model that is optimistic because it ignores self-heating feedback, and a reverse-
leakage parameter that is a hand fit. That is thin, and it is the reason the bench
measurement of V(VUSB) at 50 °C (§4) is a sign-off item rather than a nice-to-have.

### 3.1 Efficiency — the battery path is fine, the USB path is not

At 1 A / 25 °C the battery path loses **210.7 mW** in the PMOS chain
(Q1 62.7 + Q3 73.4 + Q4 74.5 mW) and delivers **94.9 %** of the *battery-terminal*
power to the load — but only **92.2 %** measured from the *cell*, because the cell
resistance is inside the denominator. **The report must state which denominator it
uses**; the two figures coexist in the source documentation and look like a
contradiction.

The USB path is the weak one: **432 mW in D9/D1 alone plus ~0.37 W in the cable**,
81.9 % source-to-load. At 1 A the SS34 and cable together burn **~0.62 W where the
battery path burns 0.21 W** — a 3× penalty for being on USB. This is the single
most presentable efficiency fact in the study.

The accounting is trustworthy: the term-by-term balance at 31 ms closes,
4.1179 W delivered against 4.1171 W accounted (load, dummies, Q1–Q4, D1/D9, L1 ESR),
with the gate network at 78 µW. Q2 is 0.113 mW = 0.05 % — real but negligible.

Boundary sensitivity is large and belongs on the same page:
cell 50 → 150 mΩ costs **2.3 points** at 1 A / 25 °C; cable 150 → 450 mΩ costs
**7.9 points**. At 2 A / 85 °C the same bands cost 4.6 and 13.6 points. The cable
is a bigger lever than the cell.

### 3.2 Temperature stability — degradation is a *temperature-driven bias* failure, not a thermal-resistance limit

The honest headline: the discrete selector is **not temperature-stable**, and the
cause is not conduction loss rising with temperature.

Q1 is nearly flat over the whole sweep (244 → 274 mW, +12 %). The Q3/Q4 pair
carries everything: 508 mW at 0 °C → 675 mW at 50 °C → 1133 mW at 70 °C → 3071 mW
at 85 °C. Cell-to-load efficiency falls 86.1 → 83.8 % over 0–50 °C (2.3 points) and
to **55.4 %** at 85 °C.

The mechanism, which is the intellectual centre of the report: the Q3/Q4 gates sit
on the `VUSB` node, held down by the bleed resistor alone. With USB absent, the
only current into that node is **D1's reverse leakage from the load**, which pulls
the gate *up* and destroys the PMOS drive:

| T | leakage into gate node | V(VUSB) | VGS(Q3/Q4) | Q4 |
|---:|---:|---:|---:|---:|
| 25 °C | ≈0.52 mA | 0.524 V | −3.21 V | 280 mW |
| 50 °C | ≈1.18 mA | 1.184 V | −2.52 V | 346 mW |
| 70 °C | ≈1.98 mA | 1.982 V | −1.63 V | 638 mW |
| 85 °C | ≈2.14 mA | 2.141 V | −1.43 V | 2482 mW |

It is self-limiting and then catastrophic: as V(VUSB) rises the pair turns off, the
load voltage falls, D1's reverse voltage shrinks, leakage saturates near 2 mA — and
at 85 °C the gate node has reached the source, so the pair can no longer pass the
load and Q4 absorbs the difference. The rail does not settle, it **collapses**.

The stiff-gate diagnostic proves the attribution: with VGS held, the pair is
516 mW at 25 °C and only **568 mW at 85 °C** (Tj 121 °C). Temperature alone costs
~10 %; the leakage-driven bias costs the rest. This is the finding that justifies
the IC recommendation.

### 3.3 Battery shelf life — excellent, and only because of where the switch sits

Standby leakage is **5.408 nA** before power-up and **5.57 nA** after shutdown;
Q1 and Q2 are both off and the battery is isolated. Circuit-only that is
2000 mAh ÷ 5.4 nA ≈ **42,300 years** — a meaningless number, which is the point:
the circuit is not the limiting factor. Practical life is set by cell
self-discharge at 2–3 %/month → **23–35 months to 50 %**, 3.5–5 months to 90 %,
and in practice by the BMS quiescent current.

The load decoupling does its job at the same time: at the 60 ms USB-out event
V(Load) dips only to **3.8887 V** from 3.964 V, then decays at 11.43 mV/ms
(τ ≈ 0.35 s) — no brownout at handover, and the MCU survives the loss of either
source. Total battery energy over the 100 ms run is **0.1887 J**.

### 3.4 Load driving limits — where the ceiling actually is

At 2 A the discrete chain works to **50 °C** and is at the rating by **70 °C**:

| limit | ambient reached (1.1 kΩ) | margin at 50 °C |
|---|---:|---|
| Tj = 150 °C (AO3401A absolute) | 67.5 °C | 55 °C |
| Tj = 125 °C (industrial) | 62.6 °C | 31 °C |
| Tj = 100 °C (derated design) | 52.8 °C | 5 °C |

So 50 °C is the last ambient with derating margin, ~63 °C is the industrial
ceiling, ~67.5 °C is the absolute ceiling, and 85 °C is not an operating point
(Tj 406 °C, efficiency 57.1 %).

The R1 trade-off is the design lever, and it is non-monotonic — **above 2.2 kΩ it
gets worse, not safer**, because more of the leakage current survives. The
reference row is the **as-built hardware: two 2.2 kΩ in parallel = 1.1 kΩ**, which
reuses a resistor already in the BOM instead of adding a 1 kΩ line (see §3.4a):

| gate bleed | Tj=150 °C crossing | Tj=125 °C | Tj @50 °C | Q4 @50 °C | loss on USB |
|---:|---:|---:|---:|---:|---:|
| 470 Ω | 83.4 °C | — | 87 °C | 298 mW | 39.2 mW |
| 1 kΩ (single part) | 70.0 °C | 64.5 °C | 93 °C | 346 mW | 18.5 mW |
| **1.1 kΩ = 2 × 2.2 kΩ (adopted)** | **67.5 °C** | **62.6 °C** | **94.7 °C** | **358 mW** | **16.8 mW** |
| 1.5 kΩ | 60.7 °C | — | 102 °C | 420 mW | 12.3 mW |
| 2.2 kΩ (original) | 51.5 °C | — | 132 °C | 655 mW | 8.4 mW |
| 3.3 kΩ | 41.6 °C | — | 296 °C | 1.97 W | 5.6 mW |
| 4.7 kΩ | 30.1 °C | — | 361 °C | 2.49 W | 3.9 mW |

The knee is at 1–1.1 kΩ: 309 mW saved in Q4 and 39 °C of junction at 50 °C
against the original 2.2 kΩ, for ~10 mW of USB-present static loss. Even 470 Ω is
4 °C short at 85 °C, so **a passive bleed cannot cover 85 °C at all** — that needs
the IC or an active pull-down.

### 3.4a Two 2.2 kΩ in parallel — measured, not interpolated

Supply-chain change: the gate bleed becomes **2 × 2.2 kΩ in parallel (1.1 kΩ)**,
reusing the existing 2.2 kΩ line instead of introducing a 1 kΩ part.

Re-run of the 05D single-channel deck (2 A fixed sink, one SS34, Tj = Tamb +
125 °C/W·P(Q4)). A 1 kΩ control at 50 °C reproduced `05D_summary.json` exactly
(Q4 345.88 mW, Tj 93.24 °C, V(VUSB) 1.18417 V), so the deck is faithful:

| T | V(Load) | V(VUSB) | VGS(Q3/Q4) | Q1 | Q3 | Q4 | Tj(Q4) | eff |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 25 °C | 3.592 V | 0.572 V | −3.16 V | 253 mW | 276 mW | 283 mW | 60 °C | 89.7 % |
| 40 °C | 3.559 V | 0.946 V | −2.77 V | 258 | 305 | 316 | 80 °C | 88.8 % |
| 45 °C | 3.542 V | 1.104 V | −2.61 V | 260 | 319 | 333 | 87 °C | 88.4 % |
| **50 °C** | **3.520 V** | **1.278 V** | **−2.42 V** | **262** | **338** | **358** | **95 °C** | **87.8 %** |
| 55 °C | 3.488 V | 1.468 V | −2.22 V | 264 | 364 | 393 | 104 °C | 87.0 % |
| 60 °C | 3.442 V | 1.671 V | −1.99 V | 266 | 401 | 448 | 116 °C | 85.9 % |
| 65 °C | 3.364 V | 1.880 V | −1.76 V | 268 | 455 | 546 | 133 °C | 84.0 % |
| 70 °C | 3.210 V | 2.073 V | −1.52 V | 269 | 534 | 774 | 167 °C | 80.2 % |
| 75 °C | 2.810 V | 2.151 V | −1.43 V | 267 | 575 | 1523 | 265 °C | 70.6 % |
| 85 °C | 2.284 V | 2.141 V | −1.43 V | 274 | 590 | 2565 | 406 °C | 57.1 % |

Efficiency above is battery-terminal to load (87.8 % at 50 °C); on the 05D cell
denominator it is **83.6 % vs 83.8 % at 1 kΩ**.

**Verdict: the change is essentially free.** Against a 1 kΩ single part it costs
**1.5 °C of junction at 50 °C** (94.7 vs 93.2 °C), **2.5 °C of ceiling** (67.5 vs
70.0 °C crossing) and **0.2 efficiency points**, while drawing **1.7 mW less** on
USB (16.8 vs 18.5 mW). Against the original 2.2 kΩ it buys **37 °C** of junction
and 296 mW in Q4. 85 °C remains uncovered (Tj 406 °C), but that is outside the
battery envelope of §3.0 and is therefore **not a gap to close** — it is the cliff
that explains why the margin at 50 °C is as thin as it is.

Note this makes the `05C` deck's gate network (R1 2.2 k ∥ R13 2.2 k = 1.1 kΩ) the
**same network as the new hardware**; the only reason 05C read 148 °C at that
corner is its second reverse-biased SS34. With one diode, the same 1.1 kΩ is 95 °C.

The USB path is *not* the failure driver and should be presented as the counterpoint:
D1's forward loss **falls** with temperature (1087 → 828 → 645 mW from 0 → 50 → 85 °C,
Schottky Vf NTC), its junction is 87 °C at 50 °C in SMC, and USB efficiency
*improves* (74.8 → 77.3 → 79.1 %). The one thing that worsens is hot-plug inrush:
2.25 A at 0 °C → 2.62 A at 50 °C → **4.82 A at 85 °C**.

### 3.5 The named edge case: 2 A at 50 °C

This corner is reported three different ways in the source material, and resolving
it is the most important service the combined report can do.

| source | gate bleed | SS34s reverse-biased | Q4 | Tj(Q4) | verdict in source |
|---|---|---:|---:|---:|---|
| `05D` 1 kΩ single part | 1.0 kΩ | 1 | 346 mW | **93 °C** | reference |
| **`05D` 2 × 2.2 kΩ — new hardware** | **1.1 kΩ** | **1** | **358 mW** | **95 °C** | measured, §3.4a |
| `05D` R1 = 2.2 kΩ as-built original | 2.2 kΩ | 1 | 655 mW | **132 °C** | (comparison row) |
| `05C` seq_2A_50C | 2.2 k ∥ 2.2 k = 1.1 kΩ + Rfb 100 k | **2** + Rfb | 784 mW | **148 °C** | "thermal risk, not qualified" |

These are not contradictory once the gate node is accounted for; they are three
different circuits. The `05C` benchmark deck carries **two** reverse-biased SS34s
(D1 and D9) into one shared gate node plus the model-only Rfb pull-up, so it
injects roughly twice the leakage of the production board and is a **pessimistic
bound**. The production board (`Echoes_V2.net`) has **one** SS34 and a single
2.2 kΩ gate bleed (R13; R1 2.2 k feeds the D2 LED and only adds bleed above the
LED forward voltage). With two 2.2 kΩ in parallel the as-built corner is
**Tj ≈ 95 °C**, measured.

Recommended statement for the report:

> At 2 A / 50 °C the as-built gate bleed (2.2 kΩ) leaves the junction at **132 °C** —
> inside the 150 °C rating but **outside a 125 °C industrial rating and inside no
> useful derating margin**. Halving the bleed to 1.1 kΩ with two 2.2 kΩ in parallel
> — no new part number — brings it to **95 °C (63 % of rating)**, at the cost of
> 1.5 °C against an ideal 1 kΩ and 0.2 efficiency points. The `05C` figure of
> 148 °C is retained as the pessimistic bound; the 95 °C figure is the design
> intent **conditional on the parallel-resistor change and ≥1 in² of 2 oz copper**.

Two documentation faults to correct rather than inherit:

1. `README-05C.md` claims production leakage will make the failure *worse* than
   simulated. The deck has two diodes, production has one, so the simulated 148 °C
   is pessimistic, not optimistic. `05D` resolves the direction correctly. **The
   two READMEs disagree on the sign of the error**; the combined report must pick
   one and say why.
2. The model's reverse leakage (`Isr=0.2m`, `Nr=4` in `SS34.lib`) is a **hand fit,
   not a vendor model** — its own header says so, and 0.52 mA at 25 °C sits at the
   datasheet *maximum* (0.5 mA), not typical. Everything temperature-related rests
   on this one parameter.

### 3.6 Circuit 5B — inverting the order changes nothing that matters

This is a clean, negative result and should be presented as such.

With a **stiff gate** the two orders are identical to three digits: 126.5 vs
126.5 mW at 1 A / 25 °C; 566.2 vs 566.2 mW at 2 A / 85 °C. With the **real** gate
they are *also* identical everywhere the part is usable — 135.9 vs 135.9 mW at
1 A / 25 °C, 177.8 vs 177.8 at 1 A / 55 °C, 278.7 vs 278.7 at 1 A / 70 °C,
757.3 vs 757.3 at 2 A / 55 °C. Only at 85 °C, i.e. after the bias has already
collapsed, does common-drain come out 21–22 % lower
(1 A: 1197.9 → 944.2 mW; 2 A: 3162.4 → 2453.6 mW) — and only because **Q6's body
diode takes over**. It is still 2.45 W and still a failure.

Conclusion: **keep the PCB common-source order.** Inverting the pair buys nothing
in the qualified range and "wins" only by invoking a parasitic diode inside the
regime that must be prevented. That is the answer to 5B, and it is why the 05B
folder's own simulation — which aborted on a stale `.meas` and produced no data —
is safely superseded by this table.

### 3.7 Final proposal

**Discrete (as understanding, not as the recommendation).** The topology works and
uses common parts. It enforces priority by blocking the battery when USB is
present, it isolates the battery at 5.4 nA, it holds the rail through handover, and
it costs 210.7 mW at 1 A / 25 °C. Its limits are structural, not marginal: the
selector's bias is a leakage-versus-bleed divider with no defined operating point,
which is why the same circuit reads 93 °C, 132 °C and 148 °C at one corner and
why efficiency falls 2.3 points by 50 °C and 31 points by 85 °C.

**Integrated (the alternative for margin, not for range).** TI **TPS2121** — 2.7–22 V,
4.5 A, 56 mΩ, **224 mW at 2 A**, adjustable current limit 1–4.5 A, OV supervisor, PR1
priority pin, VQFN-HR 2.5 × 2 mm, LCSC C485916. It replaces Q3/Q4, D1, Rfb and the
entire leakage-sensitive gate node, and 2 A is 44 % of its rating. At the 50 °C corner
it is **≈2× better than the discrete chain (488 vs 937 mW)**, and — the part that
matters inside a battery-limited envelope — it has **no failure mode to characterise
and no leakage-dependent bias to measure on the bench**. The discrete meets the
requirement with 5 °C of margin and a model assumption; the IC meets it with ~60 °C.
That, and not temperature range, is the argument for it.

Three honest qualifications to carry into the report, because they are the
objections reviewers will raise:

1. **TPS2121 does not win on RDS(on).** At 2 A the **LM66200** is the lower-loss
   part (40 mΩ → 160 mW vs 56 mΩ → 224 mW) with ~200× lower quiescent current
   (1.32 µA vs 300 µA) at roughly half the price. TPS2121 wins on voltage range,
   current headroom and protection features. **"TPS2121 is more efficient" is not a
   datasheet fact** and must not appear in the report as one.
2. **The 300 µA quiescent current is a *running* cost, not a standby cost — because
   the latch stays.** Q1 and the button latch are out of scope for the IC, so the
   selector sits behind Q1 and is unpowered whenever the board is off. Standby
   remains the discrete 5.4 nA and the decades-long shelf life is unaffected. The
   300 µA therefore only flows while the board is on, where it is 1.5 mW against a
   ~4 W path (0.04 %) — irrelevant. **This removes the only objection to TPS2121
   and it also means quiescent current is *not* the criterion for choosing between
   the two ICs here.** It becomes decisive only if a future variant must sense the
   sources with the latch open — then LM66200's 1.32 µA is the only option.
3. **LM66200's envelope is 2.5 A / 5.5 V — but the 5.5 V half of that is not a real
   differentiator.** The downstream **AP2112K** already limits VUSB to ~6 V, so a
   rail that would exceed 5.5 V destroys the regulator regardless of which mux is
   fitted. The design assumes a good 5 V / 3 A source; that assumption is enforced by
   the regulator, not by the mux. What remains as genuine differentiators are
   **current headroom (2.5 A vs 4.5 A at a 2 A load)** and **protection (ILIM, OV,
   priority)** — and on both TPS2121 wins. LM66200 is therefore not the pick for this
   design; it is noted only as the lower-loss, lower-Iq, lower-cost option *if* the
   current is capped well below 2 A.

**Report scope — the discrete solution is the subject.** TPS2121 is the superior
*embedded* option and is documented as the forward-looking alternative, but **the
discrete version is what powers the current project**: it is properly constrained
and assumes a good VUSB 5 V / 3 A source. The report therefore leads with the
discrete selector, qualifies it, and presents the IC as the answer for a future
revision or for a board with a heavier load — not as a criticism of the shipped
design. The 05D report's framing ("both are far better than the discrete solution")
should not be carried over verbatim; it reads as a verdict on a design that was
correctly scoped for its load.

**Scope of the replacement — settled.** The IC replaces **Q3 + Q4, the SS34
(`D9`/`D1`) and the whole gate-bias network (R1, R13, Rfb)**. The latch stays:
Q1, Q2, R4, R10, the button and its diodes are untouched. Configuration:

```
battery -> Q1 (latch, reverse block) -> IC IN1
USB ----------------------------------> IC IN2
                                        IC OUT -> Load -> C11 220 uF
```

Consequences, all of which strengthen the case:

- The Schottky is deleted, so the **single largest loss in the USB path goes with
  it**: 432 mW at 1 A, 832 mW at 2 A / 50 °C, 87 °C junction in SMC. USB efficiency
  at 2 A / 50 °C rises from **76.1 % to ≈84 %**; at 1 A / 25 °C from 81.9 % to ≈88 %.
- The leakage-sensitive gate node ceases to exist, so the **temperature-dependent
  bias collapse of §3.2 has no mechanism left**. This is not a mitigation; it is
  removal of the cause.
- **Q1 becomes the dominant loss element** — exactly as expected. At 2 A it is
  253 mW at 25 °C and 274 mW at 85 °C (+8 % over the whole sweep), because its gate
  is hard-driven by Q2 against R4 and its RDS(on) is well defined. Its junction is
  **83 °C at 50 °C ambient and 119 °C at 85 °C** — inside the 150 °C rating
  throughout. The loss moves from a leakage-biased element to a hard-driven one,
  and that is the whole improvement.

Estimated 2 A budget (Q1 from the 05D simulation; IC from datasheet RDS(on) = 56 mΩ,
constant; Iq 300 µA):

| T amb | Q1 | IC | Iq | total semi | discrete total | eff (cell) | Tj(Q1) |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 25 °C | 253 mW | 224 mW | 1.5 mW | **478 mW** | 808 mW | **89.3 %** | 57 °C |
| 50 °C | 262 mW | 224 mW | 1.5 mW | **488 mW** | 937 mW | **89.2 %** | 83 °C |
| 70 °C | 269 mW | 224 mW | 1.5 mW | **495 mW** | 1402 mW | **89.1 %** | 104 °C |
| 85 °C | 274 mW | 224 mW | 1.5 mW | **500 mW** | 3345 mW | **89.2 %** | 119 °C |

Efficiency becomes **flat within 0.2 points across the whole 0–50 °C envelope**
(89.2–89.3 %), against 85.4 → 83.8 % for the discrete. More to the point, the margin
problem disappears: at the 50 °C corner the IC's junction is 50 + ~16 = **66 °C**
against a 125 °C rating, and Q1 is 83 °C against 150 °C. **Neither element is close to
a limit anywhere inside the envelope.** The IC route is not attractive because it
extends the temperature range — the range is set by the battery — it is attractive
because it removes the 5 °C-of-margin, model-dependent corner entirely and gives ~60 °C
of headroom instead.

Arbitration detail: USB 5 V > battery 4.2 V always, so "highest voltage wins" and
"USB priority" coincide in normal operation — LM66200's automatic arbitration is
*not* a functional gap here. They diverge only at the 05C cable-band extreme, where
a 450 mΩ cable at 2 A drops the USB input to ≈4.05 V, below the battery: highest-V
arbitration would hand over to the battery where the discrete design would stay on
USB. Worth one line in the report.

**New risks introduced by going active** (the report must own these, since the
discrete had none of them):

1. **Switchover gap.** A diode-OR cannot droop; an active mux breaks before it makes.
   With C11 = 220 µF the droop is dV = I·t/C, so even a **100 µs** gap at 2 A costs
   only 0.9 V — comfortably covered. Worth one line with that number.
2. **Fault mode.** The discrete pair blocks in both directions by body diode even
   unpowered; the IC's reverse blocking is an active function of a healthy die. One
   line on this is the honest counterweight to "the IC removes the failure mode".
3. **Q1 becomes the sizing element.** At 2 A it is 83 °C at 50 °C ambient; any load
   increase must be evaluated on Q1 first, not on the selector. This is the finding
   that ports directly to Marajoara (§6).

Both ICs share the same −40…125 °C rating, so **temperature limits are not a
differentiator** between them — the differentiator is that the discrete circuit
*reaches* its limit at 67.5 °C while the IC does not approach it.

**Cost — state the crossover instead of hiding it.** Both ICs are ~R$12 each. The
discrete solution is not free either, but it is close to free *if the parts are
already on the assembly*: two SOT-23 PMOS, one SMC Schottky, and three 2.2 kΩ
resistors (now two of them in parallel for the gate bleed, reusing one BOM line).
The honest comparison is R$12 plus one placement against a near-zero marginal cost
plus the two things that do not appear on a BOM: **the discrete derates the load to
1 A at 50 °C / 2 A to ~50 °C, and it needs a bench characterisation of a
leakage-dependent bias before sign-off.** At low-to-moderate volume the R$12 is
decisive and the discrete is the right answer; the IC becomes compelling when the
2 A / 50 °C corner must be *qualified* rather than characterised, or when the
Schottky and its 832 mW / 87 °C junction go away with it. The report should say
which side of that line this product is on rather than assert one.

### 3.8 Marajoara_V3 — the same circuit at a larger load

`References/Marajoara_V3.kicad_sch` is a second, larger board that carries **the
same power path**: Q1/Q3/Q4 PMOS, an SS34 in the USB ORing position, a 2N7002 latch,
2.2 kΩ / 100 kΩ bias, 220 µF output caps and the same `V_REG` load rail — plus an
additional PMOS (Q18) and eight SS34 instances across the board. It is explicitly a
downstream consumer of this document's findings.

What transfers, and what does not:

- **Transfers directly:** the leakage-versus-bleed mechanism, the 1.1 kΩ gate bleed
  (2 × 2.2 kΩ, no new BOM line), the "above 2.2 kΩ is worse, not safer" result, and
  the observation that the selector's bias, not its conduction loss, sets the
  temperature limit.
- **Transfers with a caveat:** the 2 A budget. Marajoara carries ten WS2812B and
  three MAX98357A amplifiers, so its load may exceed the 2 A corner this study
  qualifies. **With the IC fitted, the sizing element becomes Q1, not the selector** —
  a SOT-23 PMOS at 2 A is already 83 °C at 50 °C ambient, so Marajoara's first question
  is whether Q1 needs a larger package before any mux choice is worth making.
- **Does not transfer:** the 05C split-load numbers, which are specific to one
  channel of one board.

Framed as a short "applies to" box in §6, this materially strengthens the report: it
shows the analysis is a transferable characterisation of the topology rather than a
one-off bench exercise.

### 3.9 05E — the "better Q1" placeholder, and the DMP6023LE question

`schematics/05E_Better_Q1_with_power_mux/05E_Better_Q1_with_power_mux.asc` appeared
during this session and is a **placeholder, not a study**: it is the 05D deck with
`Q1` relabelled **DMP6023LE-13** and an unconnected `Digital\or` symbol dropped on
the canvas and named `TPS2121`. There is no 05E netlist, no DMP6023LE model, no
`.cir` cases and no results; the annotation text and all the `.meas` lines still read
05D. **It cannot be presented as a result and cannot be netlisted in its current
state** — the OR-gate stub would emit a bogus digital element.

The *intent* is right and follows directly from §3.7: if the selector is kept
discrete, Q1 becomes the dominant loss, so Q1 is the device to upgrade. Package
SOT-223, 60 V, 18.2 A headline rating, RDS(on) ≈ **35 mΩ @ VGS = −4.5 V** (vs ≈ 63 mΩ
effective for the AO3401A at the same drive), Pd 2 W, Tj −55…150 °C.
Sources disagree on Id (18.2 A at Tc = 25 °C vs ~7 A with minimal copper) and give
**VGS(th) ≈ 3 V**, which needs confirming — see the caveat below.

Estimated effect at 2 A, comparing against the measured AO3401A Q1 loss. **Only the
25 °C and 50 °C rows are inside the operating envelope (§3.0); the 85 °C row is shown
only to complete the comparison and is not a requirement:**

| T amb | AO3401A Q1 (measured) | DMP6023LE Q1 (est.) | saving |
|---:|---:|---:|---:|
| 25 °C | 253 mW | ≈ 147 mW | ~106 mW |
| 50 °C | 262 mW | ≈ 161 mW | ~101 mW |
| 85 °C | 274 mW | ≈ 180 mW | ~94 mW |

**But it does not move the thermal verdict.** With the 1.1 kΩ bleed the discrete
2 A / 50 °C total becomes ≈ 836 mW instead of 937 mW — an 11 % improvement, while
Q4 remains 346 mW and Tj(Q4) remains ≈ 95 °C. **The pair, not Q1, sets the corner.**

Two consequences worth stating plainly in the report:

1. **The DMP6023LE is a good Q1 and a poor Q3/Q4.** Q1's gate is driven to 0 V
   against a ~4.0 V source, so it sees VGS ≈ −4.0 V and a low-RDS(on) part pays off.
   Q3/Q4's gate sits at V(VUSB), which is only **−2.42 V at 50 °C** — a part with
   VGS(th) near 3 V would have almost no overdrive there and would be *worse* than
   the AO3401A, whose VGS(th) is ≈ −0.9 V. **Do not fit the powerhouse to the pair.**
2. **It matters much more on Marajoara than on Echoes.** At 2 A and above, Q1 is the
   element that saturates first: at 3 A the AO3401A Q1 would be ≈ 617 mW and Tj
   ≈ 127 °C at 50 °C ambient, whereas a 40 mΩ SOT-223 part is ≈ 360 mW and ≈ 72 °C
   even on a mediocre 60 °C/W footprint. That is the 05E idea landing where it
   actually pays.

**Caveat to resolve before 05E is worth simulating.** Q1's gate is pulled to 0 V, so
VGS tracks the battery: **−4.0 V fresh, but only −3.0 V at end of discharge.** With a
60 V part whose VGS(th) is quoted as high as 3 V, the low-battery case has little or
no overdrive and RDS(on) is unspecified there. Before adopting: confirm VGS(th) max
and RDS(on) at VGS = −3.0 V from the datasheet, and check the 05E gate drive still
reaches it. If it does not, the DMP6023LE is only safe on a board that runs from USB
as well as battery, or with a lower-VGS(th) alternative.

---

## 4. Open items to settle before writing

1. **Denominator discipline** — decide once: efficiency from the cell terminal
   (92.2 %) or from the battery terminal (94.9 %), and USB from the 5 V source
   (81.9 %). Mixed use is already visible in the source docs.
2. **Which 2 A / 50 °C number is the headline** — resolved in favour of a band:
   **95 °C measured** for the new 2 × 2.2 kΩ hardware (§3.4a), **148 °C** as the
   pessimistic bound from the two-diode 05C deck.
3. **Scope of the IC replacement — resolved.** Q3+Q4, the SS34 and the whole bias
   network (R1, R13, Rfb) go; the latch stays. See §3.7. The remaining work is to
   *simulate* the IC configuration rather than estimate it (§3.7 table is Q1 from
   05D + datasheet RDS(on) arithmetic), and to qualify the IC's own junction at
   85 °C ambient.
4. **Fold the 1.1 kΩ result into the study properly.** It currently exists only as
   this note. `gen_05D_cases.py` has `R1_VALUES = (470, 1000, 1500, 2200, 3300, 4700)`
   — 1100 needs adding, then `run_05D.ps1` regenerates `05D_summary.json`, the
   crossings and all eight plots so the report cites generated data rather than a
   side run. (Also note `SS34_fit.lib` and `SS34_leak5.lib` are referenced by no
   deck; only `SS34.lib` is live.)
5. **Correct `README-05C.md`'s bench note** — it has the leakage-error sign
   backwards. Fix in the combined report or in the README, but not neither.
6. **State the migration break** — 255 files point at the old OneDrive tree, so
   no case is re-runnable from here as-is. Either repath or state that
   reproducibility was validated pre-migration.
7. **`gen_05C_cases.py` does not generate the 50 °C cases.** It emits 25 °C and
   85 °C only; `seq_1A_50C` / `seq_2A_50C` / `seq_2A_55C` / `seq_2A_70C` exist as
   hand-edited decks. The edge case the brief names is therefore the one case
   without a generator — worth fixing or disclosing.
8. **Tj is first-order** and ignores self-heating feedback, so every junction
   number is optimistic. The 150 °C and 406 °C values are projections at and beyond
   rating, not measured.
9. **Bench validation still owed** on V(VUSB) at 50 / 70 / 85 °C — the single
   measurement that would collapse the remaining uncertainty band. With 1.1 kΩ the
   predicted value at 50 °C is **1.278 V**.

---

## 5. Proposed report structure (for discussion)

An eight-section A4 document. **The discrete solution is the subject** (§3.7); the
envelope is **0–50 °C** (§3.0); and 5B/5C/5D are folded as agreed, each answering one
criterion rather than occupying a section.

1. **Cover + one-page summary** — the two images side by side (KiCad proposal and
   LTspice abstraction), the four criteria, the envelope, and the edge-case verdict in
   one box: *2 A / 50 °C, compliant with the 1.1 kΩ bleed, 5 °C of margin.*
2. **The circuit and the priority-mux principle** *(circuit 5)* — topology, the five
   roles (reverse block, latch, priority pair, ORing diode, decoupling), the BOM
   table, and the one-sentence statement of how priority is enforced. Includes the
   1 A / 25 °C loss split and the handover + 9.80 A decoupling surge.
3. **Efficiency** — battery path vs USB path, cell vs terminal denominators, and
   the cell/cable boundary bands *(5C)*.
4. **Temperature stability** — the leakage-versus-bleed mechanism, the sweep to 50 °C,
   the stiff-gate attribution, and why the failure is a temperature-driven bias
   failure rather than a thermal-resistance limit
   *(5D)*. The 70 °C and 85 °C points appear here only as the cliff.
5. **Battery shelf life** — 5.4 nA, the double quotation convention, and why the
   battery's 50 °C rating is what sets the whole envelope.
6. **Load driving limits** — the limit map at the 50 °C top of the envelope, the
   1.1 kΩ trade-off table, the 85 °C inrush counterpoint, and the "applies to
   Marajoara" box (§3.8).
7. **Does inverting the order help?** *(circuit 5B)* — the A/B table, the body-diode
   explanation, and the negative result.
8. **Verdict and forward path** *(5C + 5D)* — the three-corner reconciliation, the
   conditional compliance statement, then: the discrete is what ships; TPS2121 as the
   margin option with its configuration and one open qualification; LM66200 noted and
   dismissed on current headroom, not on voltage; and 05E / DMP6023LE as the optional
   Q1 upgrade (§3.9).

Where each circuit lands — **agreed: 5C gets no section of its own.** 5B already
carries the reverse-order result, 5D covers the hardware limits better, and 5C is
the source of *method and evidence quality* (split-load sequencing, the term-by-term
power balance, the boundary bands, the pessimistic bound). It is folded into §3, §6
and §8 and named explicitly there so a reader is not left looking for "5C" in the
contents.

| circuit | lands in | carries |
|---|---|---|
| **5** | §2, §3 | topic, topology, the 1 A benchmark, decoupling and handover |
| **5B** | §7 | the order inversion — a complete, self-contained negative result |
| **5C** | §3, §6, §8 | simulation depth: boundaries, power balance, pessimistic bound |
| **5D** | §4, §6, §8 | the temperature mechanism, the R1 lever, the limit map |

If the audience needs the progression visible, tag each heading with the circuit
number rather than splitting the argument.
