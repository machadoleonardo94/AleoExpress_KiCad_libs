# Inventory summary

From 16 pack sheets, `symbols/ALeoExpress.kicad_sym` (31 symbols), `footprints/Aleoexpress.pretty` (31 footprints), checked against KiCad **10.0.4** stock libraries.

## Catalog

- distinct rows: **245**
- instances: **621**
- cheat-sheet rows (stock symbol): **232**
- library rows (custom symbol): **13**

## Symbol sources

- stock: 232
- aleo: 12
- missing: 1

## Footprint resolution

- ok: 229
- empty: 16

## 3D model paths

- variable: 216
- none: 23
- absolute: 6

## Recommended actions

- keep: 228
- none: 15
- review-symbol: 1
- assign-footprint: 1

## Field-name sprawl

| concept | spellings found | target |
|---|---|---|
| LCSC | `LCSC` | `LCSC` |
| MPN | `MPN` | `MPN` |
| Supplier | `Supplier`, `Supplier Part` | `Supplier` |
| Manufacturer | `Manufacturer` | `Manufacturer` |

Distinct property names across the pack: **17**.

## Data quality

- rows without an LCSC code: **39** of 245

One LCSC code used for several values (copy-paste risk):

| LCSC | values |
|---|---|
| `-` | TP_pad_1mm, TestPoint_Probe |
| `C17520` | 2.2k, 2k2 |
| `C42456992` | PMOS, XR5P04 |
| `C4382` | 5.6k, 5k6 |
| `C49023803` | 180º JST1.25mm 2P, Conn_01x02_Socket |
| `C49678` | 100n, 100nF |
| `C7433470` | 4P-1.25mm, 6P-1.25mm, Conn_01x04_Socket |
| `C84256` | LED, LED_RED |

## Files

- `inventory.csv` — one row per distinct part
- `missing.md` — unresolved parts with proposed fixes
- `build_inventory.py` — re-runnable, read-only
