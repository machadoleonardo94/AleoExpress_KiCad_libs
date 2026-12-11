#!/usr/bin/env python3
"""Sanity-check the catalog: no content sheet may be empty.

The Diodes sheet was silently truncated to zero instances during a cleanup pass.
This guard makes that class of loss loud: every sheet except the known stub must
contain at least one placed part.

Usage:  python inventory/check_catalog.py
Exit 0 when healthy, 1 otherwise.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_inventory import parse_sexpr, kids, text_of

REPO = Path(__file__).resolve().parent.parent
PACK = REPO / "Combined_Common_Components_Pack"

# empty by design, never populated
STUBS = {"microcontrolers"}


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    empty, total = [], 0
    for f in sorted(PACK.rglob("*.kicad_sch")):
        root = parse_sexpr(f.read_text(encoding="utf-8", errors="replace"))
        n = len([s for s in kids(root, "symbol") if text_of(s, "lib_id")])
        total += n
        mark = ""
        if n == 0 and f.stem not in STUBS:
            empty.append(f.stem)
            mark = "  <-- EMPTY"
        print(f"  {f.stem:38s} {n:4d}{mark}")

    print(f"\ntotal instances: {total}")
    if empty:
        print(f"FAIL: content sheet(s) empty: {', '.join(empty)}")
        return 1
    print("OK: every content sheet has parts")
    return 0


if __name__ == "__main__":
    sys.exit(main())
