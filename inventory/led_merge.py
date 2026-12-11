#!/usr/bin/env python3
"""Promote the LT2835KYCT-BE1 LED into the canonical library, and trim dead footprints.

1. The canonical footprint gets a portable model block pointing at
   ${ALEOEXPRESS_3D}/LED-SMD_L3.5-W2.8-H0.8-RD_LT2835KYCT.step (the owner copied
   the STEP file into Step files/).
2. The symbol moves from the pack-local easyeda library into ALeoExpress.kicad_sym,
   with its footprint repointed and the LCSC code C729322 added.
3. VQFN-HR-12 (TPS2121, too expensive) and X2QFN-10 (ADS1115 goes back to the
   stock Analog_ADC:ADS1115IDGS / TSSOP-10) are removed from Aleoexpress.pretty.

Usage:  python inventory/led_merge.py [--write]
"""
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_inventory import parse_sexpr, kids
from clean_fields import block_end

REPO = Path(__file__).resolve().parent.parent
SYMLIB = REPO / "symbols" / "ALeoExpress.kicad_sym"
FPLIB = REPO / "footprints" / "Aleoexpress.pretty"
EASY_SYM = REPO / "Combined_Common_Components_Pack" / "libs" / "easyeda" / "easyeda.kicad_sym"
EASY_FP = REPO / "Combined_Common_Components_Pack" / "libs" / "easyeda" / "easyeda.pretty" / "LED-SMD_L3.5-W2.8-RD_LT2835KYCT.kicad_mod"
BACKUP = REPO / "inventory" / "backup_led"

SYMBOL = "LT2835KYCT-BE1"
FOOTPRINT = "LED-SMD_L3.5-W2.8-RD_LT2835KYCT"
CANON_FP = f"Aleoexpress:{FOOTPRINT}"
MODEL = f"${{ALEOEXPRESS_3D}}/{FOOTPRINT.replace('RD_LT2835', 'H0.8-RD_LT2835')}.step"
LCSC = "C729322"
TRIM = ("VQFN-HR-12_L2.5-W2.0-P0.50-BL", "X2QFN-10_L2.0-W1.5-P0.50-BL")


def main(write):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    # 1. model on the canonical footprint
    fp_path = FPLIB / f"{FOOTPRINT}.kicad_mod"
    fp_text = fp_path.read_text(encoding="utf-8")
    if "(model " in fp_text:
        print("canonical footprint already has a model")
    else:
        src = EASY_FP.read_text(encoding="utf-8")
        m = re.search(r'\(model\s+"', src)
        block = src[m.start():block_end(src, m.start())] if m else None
        if block is None:
            block = (f'(model "{MODEL}"\n\t\t(offset (xyz 0 0 0))\n\t\t(scale (xyz 1 1 1))\n'
                     f'\t\t(rotate (xyz 0 0 0))\n\t)')
        block = re.sub(r'^\(model\s+"[^"]*"', f'(model "{MODEL}"', block, count=1)
        idx = fp_text.rstrip().rfind(")")
        fp_text = fp_text[:idx] + "\t" + block + "\n" + fp_text[idx:]
        print(f"model added to {FOOTPRINT}")
        if write:
            BACKUP.mkdir(parents=True, exist_ok=True)
            shutil.copy2(fp_path, BACKUP / fp_path.name)
            fp_path.write_text(fp_text, encoding="utf-8")

    # 2. symbol into ALeoExpress
    lib_text = SYMLIB.read_text(encoding="utf-8")
    if f'(symbol "{SYMBOL}"' in lib_text:
        print("symbol already in ALeoExpress")
    else:
        src = EASY_SYM.read_text(encoding="utf-8")
        m = re.search(rf'\(symbol "{re.escape(SYMBOL)}"', src)
        block = src[m.start():block_end(src, m.start())] if m else None
        if not block:
            print("symbol not found in easyeda library")
        else:
            block = re.sub(r'("Footprint"\s*)"[^"]*"', rf'\1"{CANON_FP}"', block, count=1)
            lcsc = (f'\n\t\t(property "LCSC" "{LCSC}"\n'
                    f'\t\t\t(at 0 0 0)\n'
                    f'\t\t\t(effects (font (size 1.27 1.27)) (hide yes))\n\t\t)')
            idx = block.rstrip().rfind(")")
            block = block[:idx] + lcsc + "\n\t" + block[idx:]
            idx = lib_text.rstrip().rfind(")")
            lib_text = lib_text[:idx] + "\t" + block + "\n" + lib_text[idx:]
            print("symbol added to ALeoExpress.kicad_sym")
            if write:
                BACKUP.mkdir(parents=True, exist_ok=True)
                shutil.copy2(SYMLIB, BACKUP / SYMLIB.name)
                SYMLIB.write_text(lib_text, encoding="utf-8")

    # 3. trim dead footprints
    for stem in TRIM:
        p = FPLIB / f"{stem}.kicad_mod"
        if p.exists():
            print(f"trim {stem}")
            if write:
                p.unlink()

    # verify
    r = parse_sexpr(lib_text)
    print("\nsymbols after:", len(kids(r, "symbol")))
    print("written" if write else "dry run, nothing written")


if __name__ == "__main__":
    main("--write" in sys.argv)
