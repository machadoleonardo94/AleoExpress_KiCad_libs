#!/usr/bin/env python3
"""Trim leading or trailing whitespace from schematic and library field names.

KiCad warns: "This schematic contains symbols that have leading or trailing
white space field names". The names in question are things like
"Manufacturer " (trailing space). Values are untouched.

Backups go to inventory/backup_fields/ before anything is rewritten.

Usage:  python inventory/fix_field_names.py [--write]
"""
import re
import shutil
import sys
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PACK = REPO / "Combined_Common_Components_Pack"
SYMLIB = REPO / "symbols" / "ALeoExpress.kicad_sym"
BACKUP = REPO / "inventory" / "backup_fields"

PROP = re.compile(r'\(property "((?:[^"\\]|\\.)*)"')


def main(write):
    targets = sorted(PACK.rglob("*.kicad_sch")) + [SYMLIB]
    changed_files = 0
    names = Counter()
    for path in targets:
        text = path.read_text(encoding="utf-8")
        hits = Counter()

        def repl(m):
            name = m.group(1)
            trimmed = name.strip()
            if trimmed != name:
                hits[name] += 1
                return f'(property "{trimmed}"'
            return m.group(0)

        new = PROP.sub(repl, text)
        if hits:
            changed_files += 1
            names.update(hits)
            print(f"{path.name:38s} {sum(hits.values()):3d}  " +
                  ", ".join(f"{k!r}" for k in hits))
            if write:
                BACKUP.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, BACKUP / path.name)
                path.write_text(new, encoding="utf-8")
    print(f"\nfiles changed: {changed_files}, properties renamed: {sum(names.values())}")
    for k, v in names.most_common():
        print(f"  {v:4d}x {k!r} -> {k.strip()!r}")
    print("written" if write else "dry run, nothing written")


if __name__ == "__main__":
    main("--write" in sys.argv)
