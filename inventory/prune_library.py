#!/usr/bin/env python3
"""Delete the library-only symbols that were dropped during review.

All thirteen were confirmed unused by the catalog. Their footprints stay in
Aleoexpress.pretty for other projects.

Usage:  python inventory/prune_library.py [--write]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_inventory import parse_sexpr, kids

REPO = Path(__file__).resolve().parent.parent
SYMLIB = REPO / "symbols" / "ALeoExpress.kicad_sym"

REMOVE = [
    "AW5005EDNR", "DT13-08PA", "DT13-12PA_C6423578", "EMMC04G-M627-Y02U", "GY-NEO-6M",
    "MAX-M8Q-0", "MT29F2G01ABAGDWB-IT{colon}G", "SIM7000E", "SIM7070G",
    "SMN-305-ARP7", "TF PUSH", "TJ4320GDP-ADJ", "IMU",
]


def find_block(text, needle):
    start = text.find(needle)
    if start < 0:
        return None
    depth, i, in_str, esc = 0, start, False, False
    while i < len(text):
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
                return (start, i + 1)
        i += 1
    return None


def main(write):
    text = SYMLIB.read_text(encoding="utf-8")
    before = len(kids(parse_sexpr(text), "symbol"))
    removed, missing = [], []
    for name in REMOVE:
        span = find_block(text, f'(symbol "{name}"')
        if not span:
            missing.append(name)
            continue
        start, end = span
        # swallow the indentation and trailing newline of the block
        line_start = text.rfind("\n", 0, start) + 1
        text = text[:line_start] + text[end:].lstrip("\r\n")
        removed.append(name)
    after = len(kids(parse_sexpr(text), "symbol")) if removed else before
    print(f"symbols: {before} -> {after} (removed {len(removed)}, not found {len(missing)})")
    for n in missing:
        print("  not found:", n)
    if write:
        SYMLIB.write_text(text, encoding="utf-8")
        print("written")
    else:
        print("dry run, nothing written")


if __name__ == "__main__":
    main("--write" in sys.argv)
