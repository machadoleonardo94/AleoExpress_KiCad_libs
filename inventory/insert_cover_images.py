#!/usr/bin/env python3
"""Embed cover images inside the root sheet's sheet boxes.

Each catalogue box is ~35 x 21.6 mm with the sheet name above and the file name
below, so the interior is free. The image is embedded (KiCad stores it as
base64 in the .kicad_sch) and scaled to 90% of the box, centred.

MAP maps a sheet name to an image in Sheets_cover/.

Usage:  python inventory/insert_cover_images.py [--write]
"""
import base64
import shutil
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_inventory import parse_sexpr, kids

REPO = Path(__file__).resolve().parent.parent
PACK = REPO / "Combined_Common_Components_Pack"
ROOT = PACK / "Combined_Common_Components_Pack.kicad_sch"
COVER = PACK / "Sheets_cover"
BACKUP = REPO / "inventory" / "backup_images"

# sheet name in the root -> image file
MAP = {
    "Diodes": "Diode Package Size Comparison.png",
    "Resistors": "Resistor Size Comparison Catalog.png",
}
DPI = 300.0
FILL = 0.90


def main(write):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    text = ROOT.read_text(encoding="utf-8")
    root = parse_sexpr(text)
    boxes = {}
    for sh in kids(root, "sheet"):
        props = {p[1]: p[2] for p in kids(sh, "property") if len(p) >= 3}
        at = kids(sh, "at")
        size = kids(sh, "size")
        if at and size:
            boxes[props.get("Sheetname", "")] = (
                float(at[0][1]), float(at[0][2]), float(size[0][1]), float(size[0][2]))

    from PIL import Image
    added = 0
    blocks = []
    for sheet_name, img_name in MAP.items():
        img_path = COVER / img_name
        if sheet_name not in boxes:
            print(f"  no box named {sheet_name}")
            continue
        if not img_path.exists():
            print(f"  missing image {img_name}")
            continue
        if img_name in text:
            print(f"  {sheet_name}: already embedded")
            continue
        x, y, w, h = boxes[sheet_name]
        with Image.open(img_path) as im:
            px_w, px_h = im.size
        nat_w = px_w / DPI * 25.4
        nat_h = px_h / DPI * 25.4
        scale = min(w * FILL / nat_w, h * FILL / nat_h)
        cx, cy = x + w / 2, y + h / 2
        data = base64.b64encode(img_path.read_bytes()).decode("ascii")
        block = (f'(image\n\t\t(at {cx:.3f} {cy:.3f})\n\t\t(scale {scale:.4f})\n'
                 f'\t\t(uuid "{uuid.uuid4()}")\n\t\t(data "{data}")\n\t)')
        blocks.append(block)
        added += 1
        print(f"  {sheet_name}: {px_w}x{px_h}px -> {nat_w*scale:.1f}x{nat_h*scale:.1f} mm at ({cx:.1f},{cy:.1f}) scale {scale:.3f}")

    if not blocks:
        print("nothing to insert")
        return
    idx = text.rstrip().rfind(")")
    text = text[:idx] + "\t" + "\n\t".join(blocks) + "\n" + text[idx:]
    parse_sexpr(text)
    print(f"\nimages inserted: {added}")
    if write:
        BACKUP.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT, BACKUP / ROOT.name)
        ROOT.write_text(text, encoding="utf-8")
        print("written")
    else:
        print("dry run, nothing written")


if __name__ == "__main__":
    main("--write" in sys.argv)
