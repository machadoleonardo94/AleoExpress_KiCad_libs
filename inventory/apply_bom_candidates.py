#!/usr/bin/env python3
"""Apply the unambiguous BOM candidates to the catalog.

Only empty fields are filled; anything already present is left untouched.
Candidate file comes from inventory/mine_boms.py.

Usage:  python inventory/apply_bom_candidates.py [--write]
"""
import csv
import shutil
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_inventory import parse_sexpr, kids, text_of
from clean_fields import block_end, direct_children, HEAD, escape

REPO = Path(__file__).resolve().parent.parent
PACK = REPO / "Combined_Common_Components_Pack"
CSV = REPO / "inventory" / "bom_candidates.csv"
BACKUP = REPO / "inventory" / "backup_bom"

FIELDS = ("LCSC", "MPN", "Manufacturer")


def key(sheet, lib_id, value, footprint):
    return (sheet, lib_id, value.strip(), footprint.strip())


def main(write):
    wanted = defaultdict(dict)
    with CSV.open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            vals = {}
            if r["kind"] == "fill-lcsc" and r["confidence"] == "strong" and ";" not in r["proposed_lcsc"]:
                vals["LCSC"] = r["proposed_lcsc"]
            if r["kind"] == "enrich":
                if r["proposed_mpn"] and ";" not in r["proposed_mpn"]:
                    vals["MPN"] = r["proposed_mpn"]
                if r["proposed_manufacturer"] and ";" not in r["proposed_manufacturer"]:
                    vals["Manufacturer"] = r["proposed_manufacturer"]
            if vals:
                wanted[key(r["sheet"], r["lib_id"], r["value"], r["footprint"])].update(vals)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    filled = defaultdict(int)
    files = 0
    for path in sorted(PACK.rglob("*.kicad_sch")):
        text = path.read_text(encoding="utf-8")
        edits = []
        root_end = block_end(text, 0)
        for tag, s, e in direct_children(text, 0, root_end):
            if tag != "symbol":
                continue
            block = text[s:e]
            if "lib_id" not in block:
                continue
            lid = ""
            props = {}
            for t2, s2, e2 in direct_children(text, s, e):
                if t2 == "lib_id":
                    lid = text[s2:e2].split('"')[1] if '"' in text[s2:e2] else ""
                elif t2 == "property":
                    m = HEAD.match(text[s2:e2])
                    if m:
                        props[m.group(1)] = (m.group(2), s2, e2, m.end())
            if not lid:
                continue
            value = props.get("Value", ("", 0, 0, 0))[0]
            footprint = props.get("Footprint", ("", 0, 0, 0))[0]
            want = wanted.get(key(path.stem, lid, value, footprint))
            if not want:
                continue
            for field, newval in want.items():
                cur = props.get(field)
                if cur and cur[0].strip():
                    continue  # never overwrite
                if cur:
                    s2, e2, hend = cur[1], cur[2], cur[3]
                    repl = f'(property "{field}" "{escape(newval)}"' + text[s2:e2][hend:]
                    edits.append((s2, e2, repl))
                else:
                    # insert a new property right after Value
                    base = props.get("Value")
                    if not base:
                        continue
                    s2, e2, hend = base[1], base[2], base[3]
                    ls = text.rfind("\n", 0, s2)
                    indent = text[ls + 1:s2]
                    block_txt = (f'(property "{field}" "{escape(newval)}"\n'
                                 f'{indent}\t(at 0 0 0)\n'
                                 f'{indent}\t(effects\n{indent}\t\t(font\n{indent}\t\t\t(size 1.27 1.27)\n{indent}\t\t)\n{indent}\t\t(hide yes)\n{indent}\t)\n{indent})')
                    edits.append((e2, e2, "\n" + indent + block_txt))
                filled[field] += 1

        if edits:
            files += 1
            if write:
                BACKUP.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, BACKUP / path.name)
                new = text
                for s, e, repl in sorted(edits, key=lambda x: x[0], reverse=True):
                    new = new[:s] + repl + new[e:]
                path.write_text(new, encoding="utf-8")
            print(f"{path.name:38s} {len(edits):3d} fields")

    print(f"\nfiles: {files}, fields filled: {sum(filled.values())} {dict(filled)}")
    print("written" if write else "dry run, nothing written")


if __name__ == "__main__":
    main("--write" in sys.argv)
