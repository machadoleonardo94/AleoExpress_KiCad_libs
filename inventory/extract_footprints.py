#!/usr/bin/env python3
"""Extract a footprint from a .kicad_pcb board into a standalone .kicad_mod.

The missing AleoExpress footprints already exist as placed footprints on older
boards. This rebuilds them as library footprints instead of redrawing them:
board-only fields (uuid, position, path, sheet data) are dropped, the reference
becomes REF**, and the result is written to a staging folder.

kicad-cli fp upgrade then rewrites each one to the current KiCad format.

Usage:  python inventory/extract_footprints.py
"""
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
STAGE = REPO / "inventory" / "staging"

JOBS = [
    (
        Path(r"C:\Github\Brewers_control_panel\zero-crossing\zero-crossing.kicad_pcb"),
        "Library:HEATSINK-TH_L34.0-W12.0",
        "HEATSINK-TH_L34.0-W12.0",
    ),
    (
        Path(r"C:\Github\EquiC0r3X\PCBs Desenvolvimento\Painel_STM_Eclusa\Painel_STM_Eclusa.kicad_pcb"),
        "Library:LED_Dual_3227",
        "LED_Dual_3227",
    ),
]

# top-level board fields that do not belong in a library footprint
BOARD_ONLY = ("uuid", "at", "path", "sheetname", "sheetfile", "locked", "placed")


def find_block(text, header):
    """Return the balanced s-expression starting at header, or None."""
    start = text.find(header)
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
                return text[start : i + 1]
        i += 1
    return None


def split_children(block):
    """Split the children of a (footprint ...) block at depth 1."""
    body = block[block.find(" ") :]  # drop the (footprint token
    out, depth, start, in_str, esc = [], 0, None, False, False
    for i, c in enumerate(body):
        if in_str:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                in_str = False
            continue
        if c == '"':
            in_str = True
        elif c == "(":
            if depth == 0:
                start = i
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0 and start is not None:
                out.append(body[start : i + 1])
                start = None
    return out


def build_mod(block, name):
    children = []
    for child in split_children(block):
        head = re.match(r"\(\s*([A-Za-z0-9_]+)", child)
        if head and head.group(1) in BOARD_ONLY:
            continue
        if child.lstrip().startswith('(property "Reference"'):
            child = re.sub(r'\(property "Reference" "[^"]*"',
                           '(property "Reference" "REF**"', child, count=1)
        children.append(child)
    head = (f'(footprint "{name}"\n'
            '\t(version 20241229)\n'
            '\t(generator "pcbnew")\n'
            '\t(generator_version "9.0")\n')
    return head + "\n".join("\t" + c for c in children) + "\n)\n"


def main():
    STAGE.mkdir(parents=True, exist_ok=True)
    failed = 0
    for board, fm_name, out_name in JOBS:
        if not board.exists():
            print(f"MISSING BOARD {board}")
            failed += 1
            continue
        text = board.read_text(encoding="utf-8", errors="replace")
        block = find_block(text, f'(footprint "{fm_name}"')
        if not block:
            print(f"NOT FOUND {fm_name} in {board.name}")
            failed += 1
            continue
        mod = build_mod(block, out_name)
        dest = STAGE / f"{out_name}.kicad_mod"
        dest.write_text(mod, encoding="utf-8")
        pads = len(re.findall(r"\(pad ", block))
        models = len(re.findall(r"\(model ", block))
        print(f"extracted {out_name}: {pads} pads, {models} models -> {dest.relative_to(REPO)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
