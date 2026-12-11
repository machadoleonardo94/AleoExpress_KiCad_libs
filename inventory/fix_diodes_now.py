#!/usr/bin/env python3
"""Re-apply the migration and field cleanup to the currently restored Diodes sheet.

The sheet was restored from an older revision, so it still carries the legacy
1_Library_GF:BAV21W nickname, old field spellings and no Diode:BAV21 definition.
This replays the same passes on a copy and writes the result back, without
touching the other sheets.

Usage:  python inventory/fix_diodes_now.py [--write]
"""
import importlib
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_inventory import parse_sexpr, kids, text_of

REPO = Path(__file__).resolve().parent.parent
PACK = REPO / "Combined_Common_Components_Pack"
TMP = REPO / "inventory" / "repro" / "diodes_fix"

ORDER = ["migrate_catalog", "clean_fields", "fix_field_names", "backfill_datasheets",
         "apply_bom_candidates", "fix_code_groups", "fill_by_sibling"]


def main(write):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    TMP.mkdir(parents=True, exist_ok=True)
    sheet = TMP / "Diodes.kicad_sch"
    shutil.copy2(PACK / "Diodes.kicad_sch", sheet)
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
            print(f"  {name}: {type(e).__name__}: {e}")

    text = sheet.read_text(encoding="utf-8")
    root = parse_sexpr(text)
    inst = [s for s in kids(root, "symbol") if text_of(s, "lib_id")]
    ls = kids(root, "lib_symbols")
    defs = {s[1] for s in kids(ls[0], "symbol")} if ls else set()
    print(f"\ninstances: {len(inst)}")
    print("legacy left:", sorted({text_of(s,'lib_id') for s in inst
                                  if text_of(s,'lib_id').split(':')[0] in
                                  {"1_Library_GF","New_Library","Symbols","Custom_symbols"}}))
    print("Diode:BAV21 definition:", "Diode:BAV21" in defs)
    for s in inst:
        p = {x[1]: x[2] for x in kids(s, "property") if len(x) >= 3}
        flags = []
        if not p.get("LCSC"): flags.append("no LCSC")
        if p.get("Datasheet") in ("~", ""): flags.append("no datasheet")
        print(f"  {p.get('Reference'):5s} {text_of(s,'lib_id'):24s} "
              f"MPN={p.get('MPN','')[:18]:18s} {'; '.join(flags)}")

    if write:
        shutil.copy2(PACK / "Diodes.kicad_sch", TMP / "Diodes.kicad_sch.before")
        sheet.replace(PACK / "Diodes.kicad_sch")
        print("\nwritten")
    else:
        print("\ndry run, nothing written")


if __name__ == "__main__":
    main("--write" in sys.argv)
