#!/usr/bin/env python3
"""Point the root sheet's Sheetfile properties at the moved sheet files.

The catalogue sheets now live in Sheets_catalogue/. Sheet links are relative
paths stored per sheet symbol, so each one needs the new prefix.

Usage:  python inventory/fix_sheet_paths.py [--write]
"""
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_inventory import parse_sexpr, kids

REPO = Path(__file__).resolve().parent.parent
PACK = REPO / "Combined_Common_Components_Pack"
ROOT = PACK / "Combined_Common_Components_Pack.kicad_sch"
SUBDIR = "Sheets_catalogue"
BACKUP = REPO / "inventory" / "backup_paths"


def main(write):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    text = ROOT.read_text(encoding="utf-8")
    changed = 0
    for sh in kids(parse_sexpr(text), "sheet"):
        props = {p[1]: p[2] for p in kids(sh, "property") if len(p) >= 3}
        old = props.get("Sheetfile", "")
        if not old:
            continue
        if (PACK / old).exists():
            continue
        new = f"{SUBDIR}/{old}"
        if not (PACK / new).exists():
            print(f"  MISSING {old}: not at pack root nor in {SUBDIR}/")
            continue
        needle = f'(property "Sheetfile" "{old}"'
        if needle in text:
            text = text.replace(needle, f'(property "Sheetfile" "{new}"')
            changed += 1
            print(f"  {props.get('Sheetname','?'):20s} {old} -> {new}")

    parse_sexpr(text)  # syntax check
    print(f"\nlinks updated: {changed}")
    if write:
        BACKUP.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT, BACKUP / ROOT.name)
        ROOT.write_text(text, encoding="utf-8")
        print("written")
    else:
        print("dry run, nothing written")


if __name__ == "__main__":
    main("--write" in sys.argv)
