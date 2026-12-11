#!/usr/bin/env python3
"""Rebuild Diodes.kicad_sch from the last good version and replay the cleanup.

The sheet was truncated during an early cleanup write: instances after the
lib_symbols block were lost, leaving definitions but no placed parts. Commit
1452286 still has all 12.

The rebuild runs the same passes, scoped to a temp copy, then (with --write)
puts the result back into the pack.

Usage:  python inventory/restore_diodes.py [--write]
"""
import importlib
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_inventory import parse_sexpr, kids, text_of

REPO = Path(__file__).resolve().parent.parent
PACK = REPO / "Combined_Common_Components_Pack"
REL = "Combined_Common_Components_Pack/Diodes.kicad_sch"
GOOD_REV = "1452286"
TMP = REPO / "inventory" / "repro" / "restore"

ORDER = ["migrate_catalog", "clean_fields", "fix_field_names", "backfill_datasheets",
         "apply_bom_candidates", "decode_mpn", "fix_code_groups", "fix_51k",
         "fix_known_parts", "fix_remaining_parts", "fill_by_sibling"]


def main(write):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    src = subprocess.run(["git", "show", f"{GOOD_REV}:{REL}"],
                         capture_output=True, text=True, encoding="utf-8").stdout
    if not src:
        sys.exit(f"could not read {GOOD_REV}:{REL}")
    shutil.rmtree(TMP, ignore_errors=True)
    TMP.mkdir(parents=True)
    sheet = TMP / "Diodes.kicad_sch"
    sheet.write_text(src, encoding="utf-8")
    (TMP / "ALeoExpress.kicad_sym").write_text(
        (REPO / "symbols" / "ALeoExpress.kicad_sym").read_text(encoding="utf-8"), encoding="utf-8")

    for name in ORDER:
        m = importlib.import_module(name)
        m.PACK = TMP
        if hasattr(m, "SYMLIB"):
            m.SYMLIB = TMP / "ALeoExpress.kicad_sym"
        if hasattr(m, "BACKUP"):
            m.BACKUP = TMP / "backup"
        if hasattr(m, "OUT"):
            m.OUT = TMP / "out.csv"
        try:
            m.main(True)
        except SystemExit:
            pass
        except Exception as e:
            print(f"  {name} skipped: {type(e).__name__}: {e}")

    text = sheet.read_text(encoding="utf-8")
    root = parse_sexpr(text)
    inst = [s for s in kids(root, "symbol") if text_of(s, "lib_id")]
    print(f"\nrebuilt instances: {len(inst)}")
    for s in inst:
        p = {x[1]: x[2] for x in kids(s, "property") if len(x) >= 3}
        print(f"  {p.get('Reference'):5s} {text_of(s,'lib_id'):28s} {p.get('Value','')[:16]:16s} LCSC={p.get('LCSC','')}")

    if write:
        shutil.copy2(PACK / "Diodes.kicad_sch", TMP / "Diodes.kicad_sch.before")
        sheet.replace(PACK / "Diodes.kicad_sch")
        print(f"\nwritten to {REL}")
    else:
        print("\ndry run, nothing written")


if __name__ == "__main__":
    main("--write" in sys.argv)
