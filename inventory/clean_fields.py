#!/usr/bin/env python3
"""Purge dead fields and merge duplicate spellings across the catalog.

Rules settled in review:
  purge  - always-blank fields (ASSEMBLY, SUPPLIER n, TYPE, CPN, Package, ...)
  merge  - Mfr. Part Number / Manufacturer Part / Part Number / Codigo de
           Compra -> MPN;  Sup. Part Number -> Supplier Part;
           LCSC Part -> LCSC;  LCSC Part Name -> Description;
           LCSC 2 -> Equivalent;  Field6 -> Color

A symbol that already has the target field keeps it, unless it is blank; then
the first non-empty value from the merged group wins. Duplicates never survive.

Usage:  python inventory/clean_fields.py [--write]
"""
import re
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PACK = REPO / "Combined_Common_Components_Pack"
SYMLIB = REPO / "symbols" / "ALeoExpress.kicad_sym"
BACKUP = REPO / "inventory" / "backup_clean"

CANON = {
    "Mfr. Part Number": "MPN",
    "Manufacturer Part": "MPN",
    "Part Number": "MPN",
    "Código de Compra": "MPN",
    "Código de compra": "MPN",
    "Sup. Part Number": "Supplier Part",
    "LCSC Part": "LCSC",
    "LCSC Part Name": "Description",
    "LCSC 2": "Equivalent",
    "Field6": "Color",
}
PURGE = {
    "ASSEMBLY", "PART NUMBER", "SUPPLIER 1", "SUPPLIER 2", "SUPPLIER 3",
    "SUPPLIER PART NUMBER 1", "SUPPLIER PART NUMBER 2", "SUPPLIER PART NUMBER 3",
    "TYPE", "CPN", "MANUFACTURER PART NUMBER", "Sim.Library", "Sim.Name",
    "Sim.Params", "Sim.Type", "USEALL", "Package",
}

HEAD = re.compile(r'^\(property\s+"((?:[^"\\]|\\.)*)"\s+"((?:[^"\\]|\\.)*)"')


def unescape(s):
    return s.replace('\\"', '"').replace("\\\\", "\\")


def escape(s):
    return s.replace("\\", "\\\\").replace('"', '\\"')


def direct_children(text, start=0, end=None):
    """Yield (tag, start, end) for depth-1 children inside the block at start."""
    end = len(text) if end is None else end
    i = start + 1  # skip the block's own opening paren
    depth = 0
    child_start = None
    in_str = False
    esc = False
    while i < end:
        c = text[i]
        if in_str:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                in_str = False
        elif c == '"':
            in_str = True
        elif c == "(":
            if depth == 0:
                child_start = i
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0 and child_start is not None:
                m = re.match(r"\(\s*([A-Za-z0-9_]+)", text[child_start:i + 1])
                yield (m.group(1) if m else "", child_start, i + 1)
                child_start = None
        i += 1


def block_end(text, start):
    depth = 0
    in_str = False
    esc = False
    for i in range(start, len(text)):
        c = text[i]
        if in_str:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                in_str = False
        elif c == '"':
            in_str = True
        elif c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return i + 1
    return len(text)


def clean_symbol(text, start, end):
    """Return (edits, stats) for one symbol block."""
    props = []
    for tag, s, e in direct_children(text, start, end):
        if tag == "symbol":  # nested unit; not a property
            continue
        if tag != "property":
            continue
        m = HEAD.match(text[s:e])
        if not m:
            continue
        props.append((unescape(m.group(1)), unescape(m.group(2)), s, e))

    groups = {}
    order = []
    for name, value, s, e in props:
        if name in PURGE:
            continue
        canon = CANON.get(name, name)
        if canon not in groups:
            groups[canon] = []
            order.append(canon)
        groups[canon].append((name, value, s, e))

    edits = []
    stats = {"purged": 0, "merged": 0, "renamed": 0}
    for canon in order:
        items = groups[canon]
        value = next((v for _, v, _, _ in items if v.strip()), "")
        first = items[0]
        if first[0] != canon:
            stats["renamed"] += 1
        for extra in items[1:]:
            edits.append((extra[2], extra[3], ""))
            stats["merged"] += 1
        head = HEAD.match(text[first[2]:first[3]])
        new_head = f'(property "{canon}" "{escape(value)}"'
        edits.append((first[2], first[3], new_head + text[first[2]:first[3]][head.end():]))

    for name, value, s, e in props:
        if name in PURGE:
            edits.append((s, e, ""))
            stats["purged"] += 1
    return edits, stats


def clean_text(text):
    edits = []
    stats = {"purged": 0, "merged": 0, "renamed": 0}

    def walk(start):
        end = block_end(text, start)
        for tag, s, e in direct_children(text, start, end):
            if tag == "symbol":
                sub_edits, sub_stats = clean_symbol(text, s, e)
                edits.extend(sub_edits)
                for k in stats:
                    stats[k] += sub_stats[k]
                walk(s)
            elif tag == "lib_symbols":
                walk(s)

    walk(0)
    return edits, stats


def apply_edits(text, edits):
    for s, e, repl in sorted(edits, key=lambda x: x[0], reverse=True):
        if repl == "":
            # swallowing a whole property block: take its indentation with it
            ls = text.rfind("\n", 0, s) + 1
            if text[ls:s].strip() == "":
                s = ls
        text = text[:s] + repl + text[e:]
    return text


def main(write):
    targets = sorted(PACK.rglob("*.kicad_sch")) + [SYMLIB]
    totals = {"purged": 0, "merged": 0, "renamed": 0}
    changed = 0
    for path in targets:
        text = path.read_text(encoding="utf-8")
        edits, stats = clean_text(text)
        if not edits:
            continue
        new = apply_edits(text, edits)
        changed += 1
        for k in totals:
            totals[k] += stats[k]
        print(f"{path.name:38s} purge {stats['purged']:4d}  merge {stats['merged']:3d}  rename {stats['renamed']:3d}")
        if write:
            BACKUP.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, BACKUP / path.name)
            path.write_text(new, encoding="utf-8")
    print(f"\nfiles changed: {changed}  " + "  ".join(f"{k}: {v}" for k, v in totals.items()))
    print("written" if write else "dry run, nothing written")


if __name__ == "__main__":
    main("--write" in sys.argv)
