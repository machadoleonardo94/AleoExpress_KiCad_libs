# Missing and broken parts

- catalog rows: **245**  |  instances parsed: **621**

Two confidence levels: **remap** is safe to apply, **review** is a guess that needs a human decision.

## Symbols not in KiCad 10 stock and not in ALeoExpress

### Safe remap (0)

none

### Needs a decision (1)

| symbol | lib | value | LCSC | inst. | candidate | why it is not safe |
|---|---|---|---|---:|---|---|
| `MCP23017_SO` | Interface_Expansion | MCP23017_SO | C506653 | 1 | `Interface_Expansion:MCP23017x-x-SO` | similar stock name, not equivalent |

### Author a new ALeoExpress symbol (0)

none

### Removed by decision (0)

none

## Footprint references that do not resolve

none

## ALeoExpress footprints no catalog part references

### Claimed by an ALeoExpress symbol (11)

Not used by the catalog, but the custom library still needs them.

- `CONN-SMD_7P-P0.80_HCTL_HC-0.8-7PLT`
- `DFN-4_L1.5-W1.5-SHT41-AD1B-R2`
- `INMP441 Module`
- `LGA-14_L3.0-W2.5-P0.50-TL`
- `MAX98357A`
- `QFN-24_L4.0-W4.0-P0.50-BL-EP2.6`
- `RJ25_Wayconn_MJEA-660X1_Horizontal`
- `RJ45-TH_HC-WK88-H16-DB`
- `TQFN-16_L3.0-W3.0-P0.50-BL-EP1.5`
- `WS2812B_PTH_staggered`
- `WSOF-6_L2.6-W1.6-P0.50-TL-EP`

### Kept for other projects (9)

Used with generic symbols outside this catalog; keep.

- `18650-1S`
- `A7670G`
- `DS1307`
- `INMP441 Chip`
- `LED-SMD_L3.5-W2.8-RD_LT2835KYCT`
- `MPU6050`
- `Speaker_4R_3W_35x25mm`
- `VQFN-HR-12_L2.5-W2.0-P0.50-BL`
- `X2QFN-10_L2.0-W1.5-P0.50-BL`

### Unexplained (0)

No symbol and no decision. Review for deletion.

none
