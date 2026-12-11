#!/usr/bin/env python3
"""Replace the stray 5.1R rows with the real 5.1k part.

The projects use 5.1k resistors. C17724 (a genuine 5.1R part) was a wrong
reference from drafting; the correct part is C27834 / 0805W8F5101T5E.

Every row still on C17724 becomes C27834, value 5.1k, with the correct MPN and
description. Rows already on C27834 just get the MPN/description corrected.

Usage:  python inventory/fix_51k.py [--write]
"""
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_inventory import parse_sexpr, kids, text_of
from clean_fields import block_end, direct_children, HEAD, escape

REPO = Path(__file__).resolve().parent.parent
PACK = REPO / "Combined_Common_Components_Pack"
BACKUP = REPO / "inventory" / "backup_51k"

NEW_CODE = "C27834"
NEW_MPN = "0805W8F5101T5E"
NEW_VALUE = "5.1k"
NEW_DESC = "RES 5.1kΩ ±1% 125mW 0805"


def set_prop(text, span, name, value):
    _cur, s, e, hend = span
    return (s, e, f'(property "{name}" "{escape(value)}"' + text[s:e][hend:])


def main(write):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    rows = 0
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
            if code not in ("C17724", NEW_CODE):
                continue
            for field, val in (("Value", NEW_VALUE), ("LCSC", NEW_CODE),
                               ("MPN", NEW_MPN), ("Description", NEW_DESC)):
                if field in props and props[field][0] != val:
                    edits.append(set_prop(text, props[field], field, val))
            rows += 1
            print(f"  {path.stem}: {props.get('Reference', ('',))[0]} {code} -> {NEW_CODE} {NEW_VALUE}")
        if edits:
            if write:
                BACKUP.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, BACKUP / path.name)
                new = text
                for s2, e2, r in sorted(edits, key=lambda x: x[0], reverse=True):
                    new = new[:s2] + r + new[e2:]
                path.write_text(new, encoding="utf-8")
            print(f"{path.name:30s} {len(edits)} edits")

    print(f"\nrows on 5.1k part: {rows}")
    print("written" if write else "dry run, nothing written")


if __name__ == "__main__":
    main("--write" in sys.argv)
