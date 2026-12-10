# References — Echoes_V2 use case

This folder holds the human-readable references for the load decoupler
and voltage source selector report.

| File | Purpose |
|---|---|
| `Echoes_V2.pdf` | Echoes_V2 product schematic / use case |
| `Echoes_V2.kicad_sch` | KiCad 9 source for the use case |
| `Proposed circuit.jpg` | KiCad proposed circuit; used on report page 1 |
| `abstracted_ltspice_schem.jpg` | Abstracted LTspice schematic print; used on report page 6 |
| `Echoes_V2.net` | Extracted KiCad SPICE netlist (reference) |
| `Echoes_V2_bom.csv` | Extracted KiCad BOM with values and LCSC codes |

The abstracted LTspice print uses **D1** for the SS34 USB ORing diode;
the KiCad reference is **D9**. Its loss at 1.0022 A is **0.429 W**
(0.4283 V drop). The corrected `.asc` at
`schematics/04_load_switcher/Load switcher.asc` uses the KiCad references
Q1/Q3/Q4/Q2, R8/R10/R13/R16/R17, D6/D7/D9/D10, C11 and BT3.

The final report is at the workspace root:
[`Load decoupler and voltage source selector circuit - combined report.PDF`](../Load%20decoupler%20and%20voltage%20source%20selector%20circuit%20-%20combined%20report.PDF).

