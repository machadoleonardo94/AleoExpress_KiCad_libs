#!/usr/bin/env python3
"""Make the footprint library's 3D model paths portable.

Rules:
  repo Step files/*            -> ${ALEOEXPRESS_3D}/<file>
  external model on disk       -> copied into Step files/ and rewritten the same way
  ${KICAD9_3DMODEL_DIR}/...    -> kept (stock model)
  ${KICAD8_3DMODEL_DIR}/...    -> promoted to KICAD9
  missing / ${KIPRJMOD}/...    -> the model block is removed and reported

${ALEOEXPRESS_3D} is documented in the README; it points at this repo's
"Step files" folder.

Usage:  python inventory/canonicalize_3d.py [--write]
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

EXTERNAL = {
    "CONN-SMD_7P-P0.80_HCTL_HC-0.8-7PLT.wrl":
        Path(r"C:\Users\macha\OneDrive\Documentos\Medisom\MIC_V2\libs\easyeda\easyeda.3dshapes\CONN-SMD_7P-P0.80_HCTL_HC-0.8-7PLT.wrl"),
    "LGA-14_L2.5-W3.0-H0.9-P0.50.wrl":
        Path(r"C:\Github\lux-et-tenebris\Hardware\lux_minimus\libs\easyeda\easyeda.3dshapes\LGA-14_L2.5-W3.0-H0.9-P0.50.wrl"),
    "QFN-24_L4.0-W4.0-H0.9-P0.50.wrl":
        Path(r"C:\Github\EquiC0r3X\PCBs Desenvolvimento\Ethernet_PRO\Hardware\Ethernet_PRO\libs\easyeda\easyeda.3dshapes\QFN-24_L4.0-W4.0-H0.9-P0.50.wrl"),
    "RJ45-TH_HC-WK88-H16-DB.wrl":
        Path(r"C:\Github\EquiC0r3X\PCBs Desenvolvimento\Ethernet_PRO\Hardware\Ethernet_PRO\libs\easyeda\easyeda.3dshapes\RJ45-TH_HC-WK88-H16-DB.wrl"),
    "WSOF-6_L1.6-W2.6-H0.8-P0.50.wrl":
        Path(r"C:\Users\macha\OneDrive\Documentos\Medisom\MIC_V2\libs\easyeda\easyeda.3dshapes\WSOF-6_L1.6-W2.6-H0.8-P0.50.wrl"),
}


def decide(path):
    """Return (new_path or None, reason)."""
    p = path.replace("\\", "/")
    low = p.lower()
    if "${kicad9_3dmodel_dir}" in low:
        return path, "stock"
    if "${kicad8_3dmodel_dir}" in low:
        return path.replace("${KICAD8_3DMODEL_DIR}", "${KICAD9_3DMODEL_DIR}"), "stock-promoted"
    if "aleoexpress_kicad_libs/step files/" in low:
        name = p.split("Step files/", 1)[-1].split("step files/", 1)[-1]
        return f"{VAR}/{name}", "repo"
    base = Path(p).name
    if base in EXTERNAL and EXTERNAL[base].exists():
        return f"{VAR}/{base}", "vendored"
    return None, "missing"


def main(write):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    copied = []
    for name, src in EXTERNAL.items():
        if src.exists() and not (MODELS / name).exists():
            copied.append((src, MODELS / name))

    stats = {"repo": 0, "vendored": 0, "stock": 0, "stock-promoted": 0, "missing": 0}
    changed = 0
    for mod in sorted(FPLIB.glob("*.kicad_mod")):
        text = mod.read_text(encoding="utf-8")
        edits = []
        for m in re.finditer(r'\(model\s+"([^"]*)"', text):
            start = m.start()
            end = block_end(text, start)
            new, why = decide(m.group(1))
            stats[why] = stats.get(why, 0) + 1
            if why == "missing":
                edits.append((start, end, ""))
                print(f"  drop model  {mod.stem[:34]:34s} {m.group(1)[:60]}")
            elif new != m.group(1):
                head = f'(model "{new}"'
                edits.append((start, end, head + text[start:end][len(m.group(0)):]))
        if edits:
            changed += 1
            if write:
                BACKUP.mkdir(parents=True, exist_ok=True)
                shutil.copy2(mod, BACKUP / mod.name)
                new_text = text
                for s, e, r in sorted(edits, key=lambda x: x[0], reverse=True):
                    new_text = new_text[:s] + r + new_text[e:]
                mod.write_text(new_text, encoding="utf-8")

    if write:
        for src, dst in copied:
            shutil.copy2(src, dst)

    print(f"\nmodels by kind: {stats}")
    print(f"footprints changed: {changed}, models copied: {len(copied)}")
    for src, dst in copied:
        print(f"  copy {dst.name}")
    print("written" if write else "dry run, nothing written")


if __name__ == "__main__":
    main("--write" in sys.argv)
