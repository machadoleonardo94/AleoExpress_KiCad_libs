#!/usr/bin/env python3
"""Fill placeholder Datasheet fields from the part's LCSC code.

Real parts carry Datasheet = "~" until someone pastes a link. Every one of them
has an LCSC code, and LCSC publishes a stable PDF URL per code, so the link can
be derived instead of hunted. Existing real URLs are never touched, and library
symbol definitions are left alone (a symbol is not a part).

Usage:  python inventory/backfill_datasheets.py [--write]
"""
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_inventory import parse_sexpr, kids, text_of
from clean_fields import block_end, direct_children, HEAD, escape

REPO = Path(__file__).resolve().parent.parent
PACK = REPO / "Combined_Common_Components_Pack"
BACKUP = REPO / "inventory" / "backup_datasheet"
URL = "https://www.lcsc.com/datasheet/{code}.pdf"
LCSC = re.compile(r"^C\d{4,}$")


def walk_edits(text, start = 0):
    """Edits for every symbol instance block under start."""
    edits = []
    end = block_end(text, start)
    for tag, s, e in direct_children(text, start, end):
        if tag != "symbol":
            if tag == "lib_symbols":
                continue  # definitions describe a symbol, not an orderable part
            continue
        block = text[s:e]
        if "lib_id" not in block:
            continue
        fields = {}
        for t2, s2, e2 in direct_children(text, s, e):
            if t2 != "property":
                continue
            m = HEAD.match(text[s2:e2])
            if m:
                fields[m.group(1)] = (m.group(2), s2, e2, m.end())
        ds = fields.get("Datasheet")
        lc = fields.get("LCSC")
        if not ds or not lc:
            continue
        dval = ds[0].strip()
        lval = lc[0].strip()
        if dval in ("", "~") and LCSC.match(lval):
            url = URL.format(code=lval)
            s2, e2, hend = ds[1], ds[2], ds[3]
            edits.append((s2, e2, f'(property "Datasheet" "{escape(url)}"' + text[s2:e2][hend:]))
    return edits


def main(write):
    filled = 0
    files = 0
    for path in sorted(PACK.rglob("*.kicad_sch")):
        text = path.read_text(encoding="utf-8")
        edits = walk_edits(text)
        if not edits:
            continue
        files += 1
        filled += len(edits)
        print(f"{path.name:38s} {len(edits):3d} datasheets")
        if write:
            BACKUP.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, BACKUP / path.name)
            new = text
            for s, e, repl in sorted(edits, key=lambda x: x[0], reverse=True):
                new = new[:s] + repl + new[e:]
            path.write_text(new, encoding="utf-8")
    print(f"\nfiles: {files}, datasheets filled: {filled}")
    print("written" if write else "dry run, nothing written")


if __name__ == "__main__":
    main("--write" in sys.argv)
