#!/usr/bin/env python3
"""Restore the two 3D models that the canonicalisation pass had to drop.

The source files were on disk after all:
  SHT41   OneDrive Medisom MIC_V2 easyeda.3dshapes
  TQFN-16 Janjanbi easyeda.3dshapes

Each model is copied into "Step files/" and its original model block (offsets,
scale, rotation) is restored from inventory/backup_3d, rewritten to
${ALEOEXPRESS_3D}/<file>.

Usage:  python inventory/restore_models.py [--write]
"""
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from clean_fields import block_end

REPO = Path(__file__).resolve().parent.parent
FPLIB = REPO / "footprints" / "Aleoexpress.pretty"
MODELS = REPO / "Step files"
BACKUP = REPO / "inventory" / "backup_3d"
VAR = "${ALEOEXPRESS_3D}"

RESTORE = {
    "DFN-4_L1.5-W1.5-SHT41-AD1B-R2": (
        Path(r"C:\Users\macha\OneDrive\Documentos\Medisom\MIC_V2\libs\easyeda\easyeda.3dshapes\DFN-4_L1.5-W1.5-SHT41-AD1B-R2.step"),
        "DFN-4_L1.5-W1.5-SHT41-AD1B-R2.step",
    ),
    "TQFN-16_L3.0-W3.0-P0.50-BL-EP1.5": (
        Path(r"C:\Github\Janjanbi\Hardware\Janjanbi\libs\easyeda\easyeda.3dshapes\TQFN-16_L3.0-W3.0-P0.50-BL-EP1.5.step"),
        "TQFN-16_L3.0-W3.0-P0.50-BL-EP1.5.step",
    ),
}

# footprints whose model reference is wrong but whose file already sits in Step files/
REPLACE = {
    "LED_Dual_3227": "LED-SMD_4P-L3.2-W2.7_XL-3227SURUGC.step",
}


def extract_model(text):
    m = re.search(r'\(model\s+"', text)
    if not m:
        return None
    start = m.start()
    return text[start:block_end(text, start)]


def main(write):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    for stem, dest in REPLACE.items():
        target = FPLIB / f"{stem}.kicad_mod"
        if not target.exists():
            continue
        current = target.read_text(encoding="utf-8")
        if f"{VAR}/{dest}" in current:
            print(f"already wired: {stem}")
            continue
        m = re.search(r'\(model\s+"', current)
        if not m:
            print(f"no model block to replace: {stem}")
            continue
        start = m.start()
        end = block_end(current, start)
        block = current[start:end]
        block = re.sub(r'^\(model\s+"[^"]*"', f'(model "{VAR}/{dest}"', block, count=1)
        print(f"rewire {stem}: {dest}")
        if write:
            BACKUP.mkdir(parents=True, exist_ok=True)
            shutil.copy2(target, BACKUP / target.name)
            target.write_text(current[:start] + block + current[end:], encoding="utf-8")

    for stem, (src, dest_name) in RESTORE.items():
        target = FPLIB / f"{stem}.kicad_mod"
        backup = BACKUP / f"{stem}.kicad_mod"
        if not target.exists():
            print(f"missing footprint {stem}")
            continue
        current = target.read_text(encoding="utf-8")
        if "(model " in current:
            print(f"already has a model: {stem}")
            continue
        if not src.exists():
            print(f"missing source {src}")
            continue
        block = extract_model(backup.read_text(encoding="utf-8")) if backup.exists() else None
        if not block:
            block = (f'(model "{VAR}/{dest_name}"\n\t\t(offset\n\t\t\t(xyz 0 0 0)\n\t\t)\n'
                     f'\t\t(scale\n\t\t\t(xyz 1 1 1)\n\t\t)\n\t\t(rotate\n\t\t\t(xyz 0 0 0)\n\t\t)\n\t)')
        else:
            block = re.sub(r'^\(model\s+"[^"]*"', f'(model "{VAR}/{dest_name}"', block, count=1)

        # insert before the footprint's closing paren
        idx = current.rstrip().rfind(")")
        new = current[:idx] + "\t" + block + "\n" + current[idx:]
        print(f"restore {stem}: {dest_name}")
        if write:
            shutil.copy2(src, MODELS / dest_name)
            target.write_text(new, encoding="utf-8")

    print("written" if write else "dry run, nothing written")


if __name__ == "__main__":
    main("--write" in sys.argv)
