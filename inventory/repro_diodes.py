#!/usr/bin/env python3
"""Reproduce the Diodes.kicad_sch truncation: run each migration pass on a copy
of the baseline sheet and report how many instances survive.

Usage:  python inventory/repro_diodes.py
"""
import importlib
import subprocess
import sys
import shutil
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_inventory import parse_sexpr, kids, text_of

REPO = Path(__file__).resolve().parent.parent
REL = "Combined_Common_Components_Pack/Diodes.kicad_sch"
BASE = subprocess.run(["git", "show", f"7b0d518:{REL}"],
                      capture_output=True, text=True, encoding="utf-8").stdout

MODULES = [
    "migrate_catalog", "clean_fields", "fix_field_names", "backfill_datasheets",
    "apply_bom_candidates", "decode_mpn", "fix_code_groups", "fix_51k",
    "fix_known_parts", "fix_remaining_parts", "fill_by_sibling",
]


def count(path):
    if not path.exists():
        return -1
    try:
        root = parse_sexpr(path.read_text(encoding="utf-8", errors="replace"))
        return len([s for s in kids(root, "symbol") if text_of(s, "lib_id")])
    except Exception:
        return -2


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print(f"baseline instances: {count_str(BASE)}")
    for name in MODULES:
        tmp = REPO / "inventory" / "repro" / name
        shutil.rmtree(tmp, ignore_errors=True)
        tmp.mkdir(parents=True, exist_ok=True)
        sheet = tmp / "Diodes.kicad_sch"
        sheet.write_text(BASE, encoding="utf-8")
        try:
            m = importlib.import_module(name)
        except Exception as e:
            print(f"{name:24s} import failed: {e}")
            continue
        m.PACK = tmp
        if hasattr(m, "SYMLIB"):
            m.SYMLIB = tmp / "ALeoExpress.kicad_sym"
            (tmp / "ALeoExpress.kicad_sym").write_text(
                (REPO / "symbols" / "ALeoExpress.kicad_sym").read_text(encoding="utf-8"), encoding="utf-8")
        if hasattr(m, "BACKUP"):
            m.BACKUP = tmp / "backup"
        if hasattr(m, "OUT"):
            m.OUT = tmp / "out.csv"
        before = count(sheet)
        try:
            m.main(True)
        except SystemExit:
            pass
        except Exception as e:
            print(f"{name:24s} raised {type(e).__name__}: {e}")
            continue
        after = count(sheet)
        mark = "  <-- LOSES INSTANCES" if after < before else ""
        print(f"{name:24s} {before:3d} -> {after:3d}{mark}")


def count_str(text):
    root = parse_sexpr(text)
    return len([s for s in kids(root, "symbol") if text_of(s, "lib_id")])


if __name__ == "__main__":
    main()
