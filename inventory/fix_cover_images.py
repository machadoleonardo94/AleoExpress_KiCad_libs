#!/usr/bin/env python3
"""Replace the cover stamps with correctly scaled ones.

The source PNGs carry 120 DPI metadata, so KiCad sized them ~2.4x larger than
intended. This normalises them to 300 DPI (also shrinking the embedded bytes a
little), removes the existing (image ...) blocks, and re-inserts each stamp
scaled to 90% of its sheet box.

Usage:  python inventory/fix_cover_images.py [--write]
"""
import base64
import io
import shutil
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_inventory import parse_sexpr, kids
from clean_fields import block_end

REPO = Path(__file__).resolve().parent.parent
PACK = REPO / "Combined_Common_Components_Pack"
ROOT = PACK / "Combined_Common_Components_Pack.kicad_sch"
COVER = PACK / "Sheets_cover"
BACKUP = REPO / "inventory" / "backup_images"

MAP = {
    "Resistors": "Resistors.png",
    "Capacitors": "Capacitors.png",
    "Diodes": "Diodes.png",
    "Transistors": "Transistors.png",
    "Optoelectronics": "Optoelectronics.jpeg",
    "Inductors": "Inductors.jpeg",
    "Regulators": "Regulators.png",
    "Connectors": "Connectors.jpg",
    "Microcontrollers": "Microcontrollers.jpg",
    "Misc circuits": "Misc.jpeg",
}
DPI = 300.0
FILL = 0.90


def strip_images(text):
    out = text
    while True:
        i = out.find("(image")
        if i < 0:
            return out
        e = block_end(out, i)
        ls = out.rfind("\n", 0, i) + 1
        out = out[:ls] + out[e:]
        if out[ls:ls + 2] == "\r\n":
            out = out[:ls] + out[ls + 2:]
        elif out[ls:ls + 1] == "\n":
            out = out[:ls] + out[ls + 1:]


def main(write):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    from PIL import Image
    text = strip_images(ROOT.read_text(encoding="utf-8"))

    boxes = {}
    for sh in kids(parse_sexpr(text), "sheet"):
        props = {p[1]: p[2] for p in kids(sh, "property") if len(p) >= 3}
        at, size = kids(sh, "at"), kids(sh, "size")
        if at and size:
            boxes[props.get("Sheetname", "")] = (float(at[0][1]), float(at[0][2]),
                                                 float(size[0][1]), float(size[0][2]))

    blocks = []
    for sheet_name, img_name in MAP.items():
        p = COVER / img_name
        if sheet_name not in boxes or not p.exists():
            print(f"  skip {sheet_name}: box={sheet_name in boxes} image={p.exists()}")
            continue
        x, y, w, h = boxes[sheet_name]
        with Image.open(p) as im:
            im.load()
            px_w, px_h = im.size
            buf = io.BytesIO()
            im.convert("RGBA").save(buf, "PNG", dpi=(DPI, DPI), optimize=True)
        nat_w = px_w / DPI * 25.4
        nat_h = px_h / DPI * 25.4
        scale = min(w * FILL / nat_w, h * FILL / nat_h)
        cx, cy = x + w / 2, y + h / 2
        data = base64.b64encode(buf.getvalue()).decode("ascii") if write else ""
        blocks.append((f'(image\n\t\t(at {cx:.3f} {cy:.3f})\n\t\t(scale {scale:.4f})\n'
                       f'\t\t(uuid "{uuid.uuid4()}")\n\t\t(data "{data}")\n\t)'))
        print(f"  {sheet_name}: {px_w}x{px_h} @300dpi = {nat_w:.1f}x{nat_h:.1f} mm, "
              f"scale {scale:.3f} -> {nat_w*scale:.1f}x{nat_h*scale:.1f} mm")

    idx = text.rstrip().rfind(")")
    text = text[:idx] + "\t" + "\n\t".join(blocks) + "\n" + text[idx:]
    if write:
        BACKUP.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT, BACKUP / ROOT.name)
        ROOT.write_text(text, encoding="utf-8")
        print("written")
    else:
        print("dry run, nothing written")


if __name__ == "__main__":
    main("--write" in sys.argv)
