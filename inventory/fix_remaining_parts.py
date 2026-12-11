#!/usr/bin/env python3
"""Fill the last owner-confirmed codes and retire the 0603 placeholders.

Facts given by the owner:
  LM358     C5296727  Dual Operational Amplifiers
  FDS9926A  C903644
  SM4007    C78741   SOD-123FL

The 0603 parts exist only in example circuits, never in the stocked catalog, so
they are replaced by their 0805 equivalents and adopt that part's code, MPN and
description. One footprint caveat: KiCad has no SOD-123FL, so SM4007 moves from
MELF to D_SOD-123F, the closest stocked flat package.

Usage:  python inventory/fix_remaining_parts.py [--write]
"""
import shutil
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_inventory import parse_sexpr, kids, text_of
from decode_mpn import decode
from mine_boms import nval
from clean_fields import block_end, direct_children, HEAD, escape

REPO = Path(__file__).resolve().parent.parent
PACK = REPO / "Combined_Common_Components_Pack"
BACKUP = REPO / "inventory" / "backup_remaining"

BY_VALUE = {
    "LM358": ("C5296727", None, "Dual Operational Amplifiers"),
    "FDS9926A": ("C903644", None, None),
    "SM4007": ("C78741", None, None),
}
SM4007_FP = "Diode_SMD:D_SOD-123F"


def set_prop(text, span, name, value):
    _cur, s, e, hend = span
    return (s, e, f'(property "{name}" "{escape(value)}"' + text[s:e][hend:])


def add_prop(text, props, name, value):
    """Insert a property after Value when the field does not exist yet."""
    base = props.get("Value") or props.get("Footprint") or props.get("Reference")
    if not base:
        return None
    _cur, s, e, _hend = base
    ls = text.rfind("\n", 0, s)
    indent = text[ls + 1:s]
    block = (f'(property "{name}" "{escape(value)}"\n'
             f'{indent}\t(at 0 0 0)\n'
             f'{indent}\t(effects\n'
             f'{indent}\t\t(font\n{indent}\t\t\t(size 1.27 1.27)\n{indent}\t\t)\n'
             f'{indent}\t\t(hide yes)\n{indent}\t)\n{indent})')
    return (e, e, "\n" + indent + block)


def collect(path):
    text = path.read_text(encoding="utf-8")
    rows = []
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
        rows.append((s, e, props))
    return text, rows


def main(write):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    # reference: the stocked 0805 part for each value
    ref = {}
    for path in sorted(PACK.rglob("*.kicad_sch")):
        _text, rows = collect(path)
        for _s, _e, p in rows:
            fp = p.get("Footprint", ("",))[0]
            if "0805" not in fp or not p.get("LCSC", ("",))[0].strip():
                continue
            key = nval(p.get("Value", ("",))[0])
            mpn = p.get("MPN", ("",))[0]
            if mpn:
                d = decode(mpn)
                if d and d.get("size") and d["size"] != "0805":
                    continue  # the MPN describes a different case size
            cand = (p.get("LCSC", ("",))[0], mpn, p.get("Description", ("",))[0])
            if key not in ref or (not ref[key][1] and cand[1]):
                ref[key] = cand
    print(f"0805 reference values: {len(ref)}")

    touched = 0
    for path in sorted(PACK.rglob("*.kicad_sch")):
        text, rows = collect(path)
        edits = []
        for _s, _e, p in rows:
            value = p.get("Value", ("",))[0].strip()
            fp = p.get("Footprint", ("",))[0]
            code = p.get("LCSC", ("",))[0].strip()

            if value in BY_VALUE and not code:
                new_code, _mpn, desc = BY_VALUE[value]
                edits.append(set_prop(text, p["LCSC"], "LCSC", new_code) if "LCSC" in p
                             else add_prop(text, p, "LCSC", new_code))
                if desc and "Description" in p:
                    edits.append(set_prop(text, p["Description"], "Description", desc))
                if value == "SM4007" and "Footprint" in p and fp != SM4007_FP:
                    edits.append(set_prop(text, p["Footprint"], "Footprint", SM4007_FP))
                print(f"  {path.stem}: {p.get('Reference', ('',))[0]} {value} -> {new_code}")
                touched += 1

            elif "0603" in fp and not code:
                key = nval(value)
                if key not in ref:
                    print(f"  {path.stem}: {p.get('Reference', ('',))[0]} {value} 0603 -> no 0805 reference")
                    continue
                rcode, rmpn, rdesc = ref[key]
                new_fp = fp.replace("0603_1608Metric", "0805_2012Metric")
                edits.append(set_prop(text, p["Footprint"], "Footprint", new_fp))
                edits.append(set_prop(text, p["LCSC"], "LCSC", rcode) if "LCSC" in p
                             else add_prop(text, p, "LCSC", rcode))
                if rmpn:
                    edits.append(set_prop(text, p["MPN"], "MPN", rmpn) if "MPN" in p
                                 else add_prop(text, p, "MPN", rmpn))
                if rdesc and "Description" in p:
                    edits.append(set_prop(text, p["Description"], "Description", rdesc))
                print(f"  {path.stem}: {p.get('Reference', ('',))[0]} {value} 0603 -> 0805 {rcode}")
                touched += 1

        if edits:
            if write:
                BACKUP.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, BACKUP / path.name)
                new = text
                for s2, e2, r in sorted(edits, key=lambda x: x[0], reverse=True):
                    new = new[:s2] + r + new[e2:]
                path.write_text(new, encoding="utf-8")
            print(f"{path.name:30s} {len(edits)} edits")

    print(f"\nparts touched: {touched}")
    print("written" if write else "dry run, nothing written")


if __name__ == "__main__":
    main("--write" in sys.argv)
