#!/usr/bin/env python3
"""Adopt the STEP models dropped in libs/easyeda into the library.

The files are copied into "Step files/" (the ${ALEOEXPRESS_3D} root) and the
footprint that matches is repointed. The USB-C model replaces the existing file
of the same name; the ESOP-8 model gets its own name so old absolute references
in other projects keep resolving.

WS2812B-2020 and RM065 have no AleoExpress footprint yet, so their models are
only staged for when those symbols get one.

Usage:  python inventory/adopt_easyeda_steps.py [--write]
"""
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from clean_fields import block_end

REPO = Path(__file__).resolve().parent.parent
PACK = REPO / "Combined_Common_Components_Pack"
SRC = PACK / "libs" / "easyeda" / "easyeda.3dshapes"
DST = REPO / "Step files"
FPLIB = REPO / "footprints" / "Aleoexpress.pretty"
BACKUP = REPO / "inventory" / "backup_steps"

COPIES = [
    "ESOP-8_L4.9-W3.9-H1.6-LS6.0-P1.27.step",
    "LED-SMD_4P-L2.0-W2.0-H0.8-TL_WS2812B-2020.step",
    "RES-ADJ-SMD_RM065-V1.step",
    "USB-C-SMD_GT-USB-7101A.step",
]

# footprint stem -> new model file
REPOINT = {
    "ESOP-8_L4.9-W3.9-P1.27-LS6.0-BL-EP": "ESOP-8_L4.9-W3.9-H1.6-LS6.0-P1.27.step",
}


def main(write):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    for name in COPIES:
        src = SRC / name
        if not src.exists():
            print(f"  missing source {name}")
            continue
        dst = DST / name
        state = "replace" if dst.exists() else "add"
        print(f"  {state} {name} ({src.stat().st_size/1024:.0f} KB)")
        if write:
            if dst.exists():
                BACKUP.mkdir(parents=True, exist_ok=True)
                shutil.copy2(dst, BACKUP / dst.name)
            shutil.copy2(src, dst)

    for stem, model in REPOINT.items():
        fp = FPLIB / f"{stem}.kicad_mod"
        if not fp.exists():
            print(f"  no footprint {stem}")
            continue
        text = fp.read_text(encoding="utf-8")
        m = re.search(r'\(model\s+"[^"]*"', text)
        if not m:
            print(f"  {stem}: no model block to repoint")
            continue
        new = f'(model "${{ALEOEXPRESS_3D}}/{model}"'
        if m.group(0) == new:
            print(f"  {stem}: already on {model}")
            continue
        text = text[:m.start()] + new + text[m.end():]
        print(f"  {stem}: model -> {model}")
        if write:
            BACKUP.mkdir(parents=True, exist_ok=True)
            shutil.copy2(fp, BACKUP / fp.name)
            fp.write_text(text, encoding="utf-8")

    print("\nwritten" if write else "\ndry run, nothing written")


if __name__ == "__main__":
    main("--write" in sys.argv)
