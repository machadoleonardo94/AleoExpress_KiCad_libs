#!/usr/bin/env python3
"""Give each shared LCSC code to the one part that actually owns it.

Owner-confirmed facts:
  C95781   RES 1k 1% 125mW 0805
  C5349702 FIXED IND 22uH 2.5A 170mR SMD 7x6.6mm
  C5438847 CAP ALUM POLY 100uF 20% 35V TH

For every row carrying one of these codes:
  - the row whose value matches the owner keeps the code and gets the confirmed
    description
  - every other row loses the borrowed code and MPN, and gets a neutral
    description built from its own value, so it stays honest until it is given
    its real code

Usage:  python inventory/fix_code_groups.py [--write]
"""
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_inventory import parse_sexpr, kids, text_of
from check_codes import family
from clean_fields import block_end, direct_children, HEAD, escape

REPO = Path(__file__).resolve().parent.parent
PACK = REPO / "Combined_Common_Components_Pack"
BACKUP = REPO / "inventory" / "backup_groups"

OWNER = {
    "C95781": ("1k", "RES 1kΩ ±1% 125mW 0805"),
    "C5349702": ("22u", "FIXED IND 22uH 2.5A 170mΩ SMD,7x6.6mm"),
    "C5438847": ("100uF", "CAP ALUM POLY 100uF ±20% 35V TH"),
}
PREFIX = {"R": "RES", "C": "CAP", "L": "IND"}


def set_prop(text, span, name, value):
    _cur, s, e, hend = span
    return (s, e, f'(property "{name}" "{escape(value)}"' + text[s:e][hend:])


def main(write):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    kept = cleared = 0
    for path in sorted(PACK.rglob("*.kicad_sch")):
        text = path.read_text(encoding="utf-8")
        edits = []
        end = block_end(text, 0)
        for tag, s, e in direct_children(text, 0, end):
            if tag != "symbol" or "lib_id" not in text[s:e]:
                continue
            props = {}
            for t2, s2, e2 in direct_children(text, s, e):
                if t2 == "property":
                    m = HEAD.match(text[s2:e2])
                    if m:
                        props[m.group(1)] = (m.group(2), s2, e2, m.end())
            code = props.get("LCSC", ("",))[0].strip()
            if code not in OWNER:
                continue
            owner_val, owner_desc = OWNER[code]
            value = props.get("Value", ("",))[0].strip()
            if value == owner_val:
                if "Description" in props:
                    edits.append(set_prop(text, props["Description"], "Description", owner_desc))
                kept += 1
            else:
                kind = family(props.get("Footprint", ("",))[0])
                neutral = f"{PREFIX.get(kind, 'PART')} {value}".strip()
                for field in ("LCSC", "MPN"):
                    if field in props:
                        edits.append(set_prop(text, props[field], field, ""))
                if "Description" in props:
                    edits.append(set_prop(text, props["Description"], "Description", neutral))
                cleared += 1
                print(f"  {path.stem}: cleared {code} from {value}")

        if edits:
            if write:
                BACKUP.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, BACKUP / path.name)
                new = text
                for s2, e2, r in sorted(edits, key=lambda x: x[0], reverse=True):
                    new = new[:s2] + r + new[e2:]
                path.write_text(new, encoding="utf-8")
            print(f"{path.name:34s} {len(edits)} edits")

    print(f"\nrows keeping their code: {kept}, rows cleared: {cleared}")
    print("written" if write else "dry run, nothing written")


if __name__ == "__main__":
    main("--write" in sys.argv)
