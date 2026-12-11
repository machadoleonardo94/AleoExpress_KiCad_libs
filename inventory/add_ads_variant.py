#!/usr/bin/env python3
"""Add the ADS1115IRUGR (X2QFN) variant beside the existing IDGS/TSSOP entry.

One stock symbol serves both packages; the package choice lives in the
instance's Value, Footprint and LCSC fields. This duplicates the existing U17
entry as U19 with fresh UUIDs and the IRUGR-specific fields, so the catalog
carries both stocked parts.

Requires footprints/Aleoexpress.pretty/X2QFN-10_L2.0-W1.5-P0.50-BL.kicad_mod to
exist (restored from git separately).

Usage:  python inventory/add_ads_variant.py [--write]
"""
import re
import shutil
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_inventory import parse_sexpr, kids, text_of
from clean_fields import block_end, direct_children, HEAD

REPO = Path(__file__).resolve().parent.parent
SHEET = REPO / "Combined_Common_Components_Pack" / "Integrated_Circuits.kicad_sch"
BACKUP = REPO / "inventory" / "backup_ads"

OLD_REF = "U17"
NEW_REF = "U19"
NEW_VALUE = "ADS1115IRUGR"
NEW_FP = "Aleoexpress:X2QFN-10_L2.0-W1.5-P0.50-BL"
NEW_LCSC = "C2651328"
NEW_DESC = "Ultra-Small 16-Bit ADC, I2C, X2QFN-10"


def set_prop(text, name, value):
    pat = re.compile(rf'(\(property "{re.escape(name)}" ")[^"]*(")')
    return pat.sub(lambda m: m.group(1) + value + m.group(2), text, count=1)


def main(write):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    text = SHEET.read_text(encoding="utf-8")
    end = block_end(text, 0)
    block = None
    for tag, s, e in direct_children(text, 0, end):
        if tag != "symbol" or "lib_id" not in text[s:e]:
            continue
        chunk = text[s:e]
        if f'(property "Reference" "{OLD_REF}"' in chunk:
            block = chunk
            break
    if not block:
        print(f"{OLD_REF} not found")
        return
    if f'(property "Reference" "{NEW_REF}"' in text:
        print(f"{NEW_REF} already exists")
        return

    new = block
    new = re.sub(r'\(uuid "[^"]*"\)', lambda m: f'(uuid "{uuid.uuid4()}")', new)
    new = new.replace(f'"{OLD_REF}"', f'"{NEW_REF}"')
    new = set_prop(new, "Value", NEW_VALUE)
    new = set_prop(new, "Footprint", NEW_FP)
    new = set_prop(new, "LCSC", NEW_LCSC)
    new = set_prop(new, "Description", NEW_DESC)
    # move the copy aside so it does not sit on top of U17
    m = re.search(r"\(at ([\d.-]+) ([\d.-]+) 0\)", new)
    if m:
        new = new[:m.start()] + f"(at {float(m.group(1)) + 30:g} {m.group(2)} 0)" + new[m.end():]

    idx = text.rstrip().rfind(")")
    out = text[:idx] + "\t" + new + "\n" + text[idx:]
    print(f"add {NEW_REF}: {NEW_VALUE} / {NEW_FP} / {NEW_LCSC}")
    if write:
        BACKUP.mkdir(parents=True, exist_ok=True)
        shutil.copy2(SHEET, BACKUP / SHEET.name)
        SHEET.write_text(out, encoding="utf-8")
        r = parse_sexpr(out)
        print("symbols in sheet after:", sum(1 for s in kids(r, "symbol") if text_of(s, "lib_id")))
    print("written" if write else "dry run, nothing written")


if __name__ == "__main__":
    main("--write" in sys.argv)
