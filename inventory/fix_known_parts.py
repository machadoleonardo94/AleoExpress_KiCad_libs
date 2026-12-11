#!/usr/bin/env python3
"""Apply part facts confirmed by the owner.

C17724    RES 5.1R 1% 125mW 0805   -> value was 5.1k
C111857   RES 220mR 5% 250mW 1206 -> value was 200mR
C0805C104J5RALTU is C2167095, a 100nF 50V X7R 0805, so it is not the MPN of the
1nF / 10nF / 47nF rows that inherited it; those lose the borrowed code and MPN
and get a description that matches what they actually are.

Usage:  python inventory/fix_known_parts.py [--write]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_inventory import parse_sexpr, kids, text_of
from check_codes import SIZE
from clean_fields import block_end, direct_children, HEAD, escape
import shutil

REPO = Path(__file__).resolve().parent.parent
PACK = REPO / "Combined_Common_Components_Pack"
BACKUP = REPO / "inventory" / "backup_known"

VALUE_BY_LCSC = {
    "C17724": "5.1",
    "C111857": "220mR 250mW",
}
BORROWED_MPN = "C0805C104J5RALTU"


def set_prop(text, span, name, value):
    _current, s, e, hend = span
    return (s, e, f'(property "{name}" "{escape(value)}"' + text[s:e][hend:])


def main(write):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    changed = 0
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
            lcsc = props.get("LCSC", ("",))[0].strip()
            mpn = props.get("MPN", ("",))[0].strip()
            value = props.get("Value", ("",))[0].strip()

            if lcsc in VALUE_BY_LCSC and "Value" in props:
                edits.append(set_prop(text, props["Value"], "Value", VALUE_BY_LCSC[lcsc]))
                changed += 1

            if mpn == BORROWED_MPN and value != "100nF":
                pkg = ""
                fp = props.get("Footprint", ("",))[0]
                m = SIZE.search(fp.split(":")[-1])
                pkg = m.group(1) if m else ("THT" if "THT" in fp or "Rect" in fp else "")
                if "LCSC" in props:
                    edits.append(set_prop(text, props["LCSC"], "LCSC", ""))
                if "MPN" in props:
                    edits.append(set_prop(text, props["MPN"], "MPN", ""))
                if "Description" in props:
                    desc = " ".join(x for x in ("CAP", value, pkg) if x)
                    edits.append(set_prop(text, props["Description"], "Description", desc))
                changed += 1
                print(f"  cleared borrowed code on {path.stem} {props.get('Value',('',))[0]}")

        if edits:
            if write:
                BACKUP.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, BACKUP / path.name)
                new = text
                for s2, e2, r in sorted(edits, key=lambda x: x[0], reverse=True):
                    new = new[:s2] + r + new[e2:]
                path.write_text(new, encoding="utf-8")
            print(f"{path.name:34s} {len(edits)} edits")

    print(f"\nparts touched: {changed}")
    print("written" if write else "dry run, nothing written")


if __name__ == "__main__":
    main("--write" in sys.argv)
