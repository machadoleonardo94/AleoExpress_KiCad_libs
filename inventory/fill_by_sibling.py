#!/usr/bin/env python3
"""Give code-less parts a code from a sibling row with the same value and case.

After the shared-code cleanup, several rows have no code but their value exists
elsewhere in the catalog as a properly sourced part (e.g. 22k 0805, 220k 0805,
1nF 0805). This adopts that part when the match is unique; ambiguous values are
left alone.

Usage:  python inventory/fill_by_sibling.py [--write]
"""
import re
import shutil
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_inventory import parse_sexpr, kids, text_of
from check_codes import family
from mine_boms import nval, package
from clean_fields import block_end, direct_children, HEAD, escape
from fix_remaining_parts import add_prop

REPO = Path(__file__).resolve().parent.parent
PACK = REPO / "Combined_Common_Components_Pack"
BACKUP = REPO / "inventory" / "backup_sibling"


def set_prop(text, span, name, value):
    _cur, s, e, hend = span
    return (s, e, f'(property "{name}" "{escape(value)}"' + text[s:e][hend:])


def main(write):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    index = defaultdict(list)
    for path in sorted(PACK.rglob("*.kicad_sch")):
        text = path.read_text(encoding="utf-8")
        end = block_end(text, 0)
        for tag, s, e in direct_children(text, 0, end):
            if tag != "symbol" or "lib_id" not in text[s:e]:
                continue
            p = {}
            for t2, s2, e2 in direct_children(text, s, e):
                if t2 == "property":
                    m = HEAD.match(text[s2:e2])
                    if m:
                        p[m.group(1)] = (m.group(2), s2, e2, m.end())
            if re.fullmatch(r"C\d{4,}", p.get("LCSC", ("",))[0].strip()):
                fp = p.get("Footprint", ("",))[0]
                key = (nval(p.get("Value", ("",))[0]), package(fp), family(fp))
                index[key].append((p["LCSC"][0], p.get("MPN", ("",))[0],
                                   p.get("Description", ("",))[0], path.stem))

    filled = 0
    for path in sorted(PACK.rglob("*.kicad_sch")):
        text = path.read_text(encoding="utf-8")
        edits = []
        end = block_end(text, 0)
        for tag, s, e in direct_children(text, 0, end):
            if tag != "symbol" or "lib_id" not in text[s:e]:
                continue
            p = {}
            for t2, s2, e2 in direct_children(text, s, e):
                if t2 == "property":
                    m = HEAD.match(text[s2:e2])
                    if m:
                        p[m.group(1)] = (m.group(2), s2, e2, m.end())
            if p.get("LCSC", ("",))[0].strip():
                continue
            fp = p.get("Footprint", ("",))[0]
            key = (nval(p.get("Value", ("",))[0]), package(fp), family(fp))
            cands = {c[0] for c in index.get(key, [])}
            if len(cands) != 1:
                continue
            code, mpn, desc, src = index[key][0]
            edits.append(set_prop(text, p["LCSC"], "LCSC", code) if "LCSC" in p
                         else add_prop(text, p, "LCSC", code))
            if mpn:
                edits.append(set_prop(text, p["MPN"], "MPN", mpn) if "MPN" in p
                             else add_prop(text, p, "MPN", mpn))
            if desc and "Description" in p:
                edits.append(set_prop(text, p["Description"], "Description", desc))
            filled += 1
            print(f"  {path.stem:16s} {p.get('Reference', ('',))[0]:6s} {p.get('Value', ('',))[0]:10s} <- {code} ({src})")
        if edits:
            if write:
                BACKUP.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, BACKUP / path.name)
                new = text
                for s2, e2, r in sorted(edits, key=lambda x: x[0], reverse=True):
                    new = new[:s2] + r + new[e2:]
                path.write_text(new, encoding="utf-8")

    print(f"\nrows filled from siblings: {filled}")
    print("written" if write else "dry run, nothing written")


if __name__ == "__main__":
    main("--write" in sys.argv)
