#!/usr/bin/env python3
"""Flatten derived symbols inside the catalog sheets.

A schematic's lib_symbols must hold self-contained symbols; (extends ...) is a
library-file construct. The migration injected Diode:BAV21 and Diode:SS24 with
their extends intact, which KiCad cannot resolve when loading the sheet.

This replaces each derived definition with the flattened symbol (parent body +
child properties) and removes the parent definitions that were only there to
satisfy the reference.

Usage:  python inventory/flatten_sheet_symbols.py [--write]
"""
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_inventory import parse_sexpr, kids, text_of
from clean_fields import block_end
from migrate_catalog import flatten_derived

REPO = Path(__file__).resolve().parent.parent
PACK = REPO / "Combined_Common_Components_Pack"
BACKUP = REPO / "inventory" / "backup_flat"


def derived(text):
    root = parse_sexpr(text)
    ls = kids(root, "lib_symbols")
    if not ls:
        return []
    return [(s[1], kids(s, "extends")[0][1]) for s in kids(ls[0], "symbol") if kids(s, "extends")]


def span(text, name):
    start = text.find(f'(symbol "{name}"')
    if start < 0:
        return None
    return start, block_end(text, start)


def drop(text, s, e):
    ls = text.rfind("\n", 0, s) + 1
    return text[:ls] + text[e:]


def used_lib_ids(text):
    return {text_of(s, "lib_id") for s in kids(parse_sexpr(text), "symbol") if text_of(s, "lib_id")}


def main(write):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    for path in sorted(PACK.rglob("*.kicad_sch")):
        text = path.read_text(encoding="utf-8")
        pairs = derived(text)
        if not pairs:
            continue
        print(f"{path.name}")
        parents = set()
        for child, parent in pairs:
            sp = span(text, child)
            if not sp:
                print(f"  {child}: block not found")
                continue
            s, e = sp
            lib = child.split(":")[0]
            flat = flatten_derived(text[s:e], lib, child)
            text = text[:s] + flat + text[e:]
            parents.add(parent if ":" in parent else f"{lib}:{parent}")
            print(f"  flattened {child} from {parent}")

        # drop parent definitions that nothing references any more
        refs = {p for _, p in derived(text)}
        inst = used_lib_ids(text)
        for pname in sorted(parents):
            if pname in refs or pname in inst:
                print(f"  keeping {pname} (still referenced)")
                continue
            sp = span(text, pname)
            if sp:
                text = drop(text, *sp)
                print(f"  removed parent definition {pname}")

        if write:
            BACKUP.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, BACKUP / path.name)
            path.write_text(text, encoding="utf-8")

    print("\nwritten" if write else "\ndry run, nothing written")


if __name__ == "__main__":
    main("--write" in sys.argv)
