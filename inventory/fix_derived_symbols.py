#!/usr/bin/env python3
"""Inject missing parents for derived symbols inside the catalog sheets.

KiCad's stock library defines BAV21 as (extends "1N4001") and SS24 as
(extends "SB120"). The migration copied the child and renamed it to Diode:BAV21
but never brought the parent, so KiCad refused to load the schematic:
"No parent for extended symbol 1N4001".

Fix: inject the parent as Diode:<Parent> from the KiCad 9 stock library and
rewrite the child's extends reference to the prefixed name, which is how symbols
are keyed inside a schematic's lib_symbols.

Usage:  python inventory/fix_derived_symbols.py [--write]
"""
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_inventory import parse_sexpr, kids
from clean_fields import block_end
from migrate_catalog import definition, indent

REPO = Path(__file__).resolve().parent.parent
PACK = REPO / "Combined_Common_Components_Pack"
BACKUP = REPO / "inventory" / "backup_derived"


def derived(text):
    root = parse_sexpr(text)
    ls = kids(root, "lib_symbols")
    if not ls:
        return []
    out = []
    for sym in kids(ls[0], "symbol"):
        ext = kids(sym, "extends")
        if ext and len(ext[0]) > 1:
            out.append((sym[1], ext[0][1]))
    return out


def defs_of(text):
    ls = kids(parse_sexpr(text), "lib_symbols")
    return {s[1] for s in kids(ls[0], "symbol")} if ls else set()


def insert_into_lib_symbols(text, block_text):
    start = text.find("(lib_symbols")
    end = block_end(text, start)  # index just past the closing paren
    idx = end - 1
    return text[:idx] + indent(block_text) + "\n" + text[idx:]


def main(write):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    for path in sorted(PACK.glob("*.kicad_sch")):
        text = path.read_text(encoding="utf-8")
        pairs = derived(text)
        if not pairs:
            continue
        changed = False
        for child, parent in pairs:
            lib = child.split(":")[0]
            prefixed = parent if ":" in parent else f"{lib}:{parent}"
            if prefixed in defs_of(text):
                if parent != prefixed:
                    text = text.replace(f'(extends "{parent}")', f'(extends "{prefixed}")')
                    changed = True
                    print(f"  {path.stem}: {child} extends -> {prefixed}")
                continue
            block = definition(prefixed)
            text = insert_into_lib_symbols(text, block)
            text = text.replace(f'(extends "{parent}")', f'(extends "{prefixed}")')
            changed = True
            print(f"  {path.stem}: injected {prefixed}, rewired {child}")

        if changed:
            unresolved = [(c, p) for c, p in derived(text)
                          if (p if ":" in p else f"{c.split(':')[0]}:{p}") not in defs_of(text)]
            print(f"  {path.stem}: unresolved after fix: {unresolved}")
            if write:
                BACKUP.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, BACKUP / path.name)
                path.write_text(text, encoding="utf-8")

    print("written" if write else "dry run, nothing written")


if __name__ == "__main__":
    main("--write" in sys.argv)
