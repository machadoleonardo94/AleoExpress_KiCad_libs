# AleoExpress KiCad libraries

Canonical **KiCad 9** library for AleoExpress in-house parts, plus the *Combined Common
Component Pack* — a catalog of stocked parts carrying LCSC codes, MPNs and matching
footprints, meant to be copied from rather than wired into a board.

Existing projects run KiCad 9, so the canonical format is 9.x. KiCad 10 opens these
files; KiCad 9 cannot open anything saved by 10.

## Layout

| Path | Contents |
|---|---|
| `symbols/ALeoExpress.kicad_sym` | in-house symbols (32) |
| `footprints/Aleoexpress.pretty/` | in-house footprints (30) |
| `Step files/` | 3D models referenced as `${ALEOEXPRESS_3D}/…` |
| `Combined_Common_Components_Pack/` | the catalog project, one sheet per category |
| `inventory/` | audit, migration and reconciliation tooling plus reports |
| `Componentes em estoque.xlsx` | stock count sheet (stale; repopulated when counting) |

## Install

1. Clone or copy this repository anywhere.

2. Define the 3D model path once, in *Preferences → Configure Paths*:

   | Name | Path |
   |---|---|
   | `ALEOEXPRESS_3D` | `<repo>\Step files` |

3. Add the libraries to your **global** tables (*Preferences → Manage Symbol/Footprint
   Libraries*):

   ```
   (lib (name "ALeoExpress")(type "KiCad")(uri "<repo>/symbols/ALeoExpress.kicad_sym")(options "")(descr "AleoExpress in-house symbols"))
   (lib (name "Aleoexpress")(type "KiCad")(uri "<repo>/footprints/Aleoexpress.pretty")(options "")(descr "AleoExpress in-house footprints"))
   ```

   Symbol library nickname is `ALeoExpress`, footprint library nickname is `Aleoexpress`.

4. Or just open `Combined_Common_Components_Pack/`: its project-level `sym-lib-table` and
   `fp-lib-table` resolve both libraries relative to the repository, so the catalog works
   on any machine without touching the global tables.

## The catalog

One sheet per category (resistors, capacitors, transistors, regulators, connectors, ICs,
microcontrollers, optoelectronics, misc circuits). Each part carries `LCSC`, `MPN`,
`Manufacturer`, `Footprint`, `Datasheet` and a decoded `Description`. Stock symbols are
used wherever they exist — `Device:R`, `Device:C`, `Diode:BAV21`, `Analog_ADC:ADS1115IDGS` —
and `ALeoExpress` only holds parts KiCad does not ship.

## Validating a change

```powershell
python inventory\check_kicad9.py        # every file must still be 9.x
python inventory\check_codes.py         # LCSC codes must not contradict value/package
python inventory\build_inventory.py     # refresh inventory.csv / missing.md / summary.md
```

`check_kicad9.py` is the important one: it fails if any file was saved by KiCad 10. It is
worth wiring as a pre-commit hook.

## Format policy

- The canonical library stays in KiCad 9 format. Never save `symbols/`, `footprints/` or
  the catalog from KiCad 10.
- A KiCad 10 artifact, when needed, is **generated**: copy the tree, then
  `kicad-cli sym upgrade`, `kicad-cli fp upgrade` and `kicad-cli sch upgrade`. It is never
  edited by hand.
