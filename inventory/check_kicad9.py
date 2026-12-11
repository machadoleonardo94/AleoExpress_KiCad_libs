#!/usr/bin/env python3
"""Fail if any library or pack file was saved by a KiCad newer than 9.0.

The canonical library has to stay openable by KiCad 9, because that is what the
existing projects run. KiCad 10 reads 9 files, but not the other way round, and
one save from KiCad 10 silently upgrades a file. This guard runs in a second and
is meant for a pre-commit hook.

Usage:  python inventory/check_kicad9.py
Exit 0 when everything is still 9.x, 1 otherwise.
"""
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

# highest format each KiCad 9.0.x writes
LIMITS = {
    ".kicad_sym": 20241209,
    ".kicad_mod": 20241229,
    ".kicad_sch": 20250114,
}

TARGETS = [
    (REPO / "symbols", "*.kicad_sym"),
    (REPO / "footprints", "*.kicad_mod"),
    (REPO / "footprints", "**/*.kicad_mod"),
    (REPO / "Combined_Common_Components_Pack", "*.kicad_sch"),
]

VERSION = re.compile(r"\(version (\d{8})\)")
GENERATOR = re.compile(r'\(generator_version "([^"]+)"')


def main():
    seen = set()
    failures = []
    checked = 0
    for folder, pattern in TARGETS:
        for p in folder.glob(pattern):
            if p in seen or not p.is_file():
                continue
            seen.add(p)
            head = p.read_text(encoding="utf-8", errors="replace")[:600]
            m = VERSION.search(head)
            g = GENERATOR.search(head)
            version = int(m.group(1)) if m else 0
            gen = g.group(1) if g else "?"
            checked += 1
            limit = LIMITS.get(p.suffix, 0)
            if version > limit:
                failures.append((p, version, limit, gen, "format newer than KiCad 9"))
            elif gen.split(".")[0].isdigit() and int(gen.split(".")[0]) >= 10:
                failures.append((p, version, limit, gen, "written by KiCad 10+"))

    print(f"checked {checked} files")
    if failures:
        print(f"FAIL: {len(failures)} file(s) are not KiCad 9 compatible")
        for p, v, limit, gen, why in failures:
            print(f"  {p.relative_to(REPO)}  version={v} limit={limit} generator={gen}  ({why})")
        return 1
    print("OK: every file is KiCad 9 format")
    return 0


if __name__ == "__main__":
    sys.exit(main())
