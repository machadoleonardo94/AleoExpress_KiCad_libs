#!/usr/bin/env python3
"""Align the Diodes sheet's symbols with the parts actually stocked.

Owner-confirmed parts:
  C22452   SS54  40V 5A SMA (DO-214AC)      -> Diode:SS54 not in KiCad; keep SS34 symbol
  C68978   BAV70 GP array 70V 200mA SOT-23  -> Diode:BAV70
  C2944161 BAT54S Schottky 30V SOT-23       -> replaces C47546 on the BAT54S row
  C5190156 SS24  40V 2A SMB                 -> Diode:SS24

Symbol changes inject the KiCad 9 definition when the sheet does not have it.

Usage:  python inventory/fix_diode_parts.py [--write]
"""
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_inventory import parse_sexpr, kids, text_of
from clean_fields import block_end, direct_children, HEAD, escape
from migrate_catalog import definition, insert_definition

REPO = Path(__file__).resolve().parent.parent
SHEET = REPO / "Combined_Common_Components_Pack" / "Diodes.kicad_sch"
BACKUP = REPO / "inventory" / "backup_diodes"

RULES = {
    "SS24": {"lib_id": "Diode:SS24",
             "desc": "SS24 40V 2A 550mV@2A SMB"},
    "BAV70": {"lib_id": "Diode:BAV70",
              "desc": "BAV70 diode array GP 70V 200mA SOT-23"},
    "BAT54S": {"lcsc": "C2944161",
               "desc": "BAT54S dual Schottky 30V SOT-23"},
    "SS54": {"desc": "SS54 40V 5A Schottky SMA"},
}


def set_prop(text, span, name, value):
    _cur, s, e, hend = span
    return (s, e, f'(property "{name}" "{escape(value)}"' + text[s:e][hend:])


def main(write):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    text = SHEET.read_text(encoding="utf-8")
    root = parse_sexpr(text)
    edits = []
    targets = []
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
        value = props.get("Value", ("",))[0].strip()
        rule = RULES.get(value)
        if not rule:
            continue
        ref = props.get("Reference", ("",))[0]
        if "lib_id" in rule:
            m = re.search(r'\(lib_id "[^"]*"\)', text[s:e])
            if m:
                edits.append((s + m.start(), s + m.end(), f'(lib_id "{rule["lib_id"]}")'))
                targets.append(rule["lib_id"])
                print(f"  {ref} {value}: lib_id -> {rule['lib_id']}")
        if "lcsc" in rule and "LCSC" in props:
            edits.append(set_prop(text, props["LCSC"], "LCSC", rule["lcsc"]))
            print(f"  {ref} {value}: LCSC -> {rule['lcsc']}")
        if "desc" in rule and "Description" in props:
            edits.append(set_prop(text, props["Description"], "Description", rule["desc"]))

    new = text
    for s2, e2, r in sorted(edits, key=lambda x: x[0], reverse=True):
        new = new[:s2] + r + new[e2:]

    root2 = parse_sexpr(new)
    ls = kids(root2, "lib_symbols")
    defs = {x[1] for x in kids(ls[0], "symbol")} if ls else set()
    for target in sorted(set(targets) - defs):
        new = insert_definition(new, target)
        print(f"  injected definition {target}")

    inst = [x for x in kids(parse_sexpr(new), "symbol") if text_of(x, "lib_id")]
    print(f"\ninstances: {len(inst)}")
    if write:
        BACKUP.mkdir(parents=True, exist_ok=True)
        shutil.copy2(SHEET, BACKUP / SHEET.name)
        SHEET.write_text(new, encoding="utf-8")
        print("written")
    else:
        print("dry run, nothing written")


if __name__ == "__main__":
    main("--write" in sys.argv)
