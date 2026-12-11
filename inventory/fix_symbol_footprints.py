#!/usr/bin/env python3
"""Repoint ALeoExpress symbol footprint fields at libraries that exist.

Every remap below was decided during review. The script is idempotent: it
replaces exact property values and prints how many times each one matched, then
lists symbols whose footprint still does not resolve so nothing hides.

Usage:  python inventory/fix_symbol_footprints.py [--write]
Without --write it reports only.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

REPO = Path(__file__).resolve().parent.parent
SYMLIB = REPO / "symbols" / "ALeoExpress.kicad_sym"

FIX = {
    # files that exist in Aleoexpress.pretty, only the nickname was stale
    "Library:HEATSINK-TH_L34.0-W12.0": "Aleoexpress:HEATSINK-TH_L34.0-W12.0",
    "Library:LED_Dual_3227": "Aleoexpress:LED_Dual_3227",
    "Library:ESOP-8_L4.9-W3.9-P1.27-LS6.0-BL-EP": "Aleoexpress:ESOP-8_L4.9-W3.9-P1.27-LS6.0-BL-EP",
    "Library:Hirose_DF13C_CL535-0404-8-51_1x04-1MP_P1.25mm_Vertical":
        "Aleoexpress:Hirose_DF13C_CL535-0404-8-51_1x04-1MP_P1.25mm_Vertical",
    "Library:TF-SMD_TF-CARD-XG8P-H1.5": "Aleoexpress:TF-SMD_TF-CARD-XG8P-H1.5",
    "ALeoExpress:TF-SMD_TF-CARD-XG8P-H1.5": "Aleoexpress:TF-SMD_TF-CARD-XG8P-H1.5",
    "Library:USB-C-SMD_GT-USB-7101A": "Aleoexpress:USB-C-SMD_GT-USB-7101A",
    "easyeda:LGA-14_L3.0-W2.5-P0.50-TL": "Aleoexpress:LGA-14_L3.0-W2.5-P0.50-TL",
    # decided part by part
    "Library:SOP-8_L4.9-W3.9-P1.27-LS6.0-BL-EP": "Aleoexpress:ESOP-8_L4.9-W3.9-P1.27-LS6.0-BL-EP",
    "Package_SO:SOP-8_3.9x4.9mm_P1.27mm": "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
    "Library:Fuseholder_Blade_Mini": "Fuse:Fuseholder_Blade_Mini_Keystone_3568",
    "Safeboat_footprints:TQFN-16_L4.0-W4.0-P0.65-BL-EP":
        "Package_DFN_QFN:TQFN-16-1EP_4x4mm_P0.65mm_EP2.1x2.1mm",
}


def main(write):
    text = SYMLIB.read_text(encoding="utf-8")
    total = 0
    for old, new in FIX.items():
        needle = f'(property "Footprint" "{old}"'
        n = text.count(needle)
        if n:
            text = text.replace(needle, f'(property "Footprint" "{new}"')
            total += n
        print(f"{n:2d}x  {old}  ->  {new}")
    print(f"replacements: {total}")

    if write:
        SYMLIB.write_text(text, encoding="utf-8")
        print(f"written: {SYMLIB.relative_to(REPO)}")
    else:
        print("dry run, nothing written")

    # remaining symbols whose footprint still does not resolve
    from build_inventory import parse_sexpr, kids, resolve_footprint
    root = parse_sexpr(text)
    bad = []
    for sym in kids(root, "symbol"):
        props = {p[1]: p[2] for p in kids(sym, "property") if len(p) >= 3}
        fp = props.get("Footprint", "")
        if not fp:
            bad.append((sym[1], "<none>", "empty"))
            continue
        status, *_ = resolve_footprint(fp)
        if status != "ok":
            bad.append((sym[1], fp, status))
    print(f"\nunresolved symbol footprints: {len(bad)}")
    for name, fp, status in bad:
        print(f"  {name:34s} {status:9s} {fp}")


if __name__ == "__main__":
    main("--write" in sys.argv)
