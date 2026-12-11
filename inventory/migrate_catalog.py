#!/usr/bin/env python3
"""Migrate the Combined Common Component Pack to stock and ALeoExpress symbols.

Three operations, all textual and idempotent:

1. Remap instance lib_ids from legacy nicknames (1_Library_GF, New_Library,
   Symbols, Custom_symbols) to Device / Connector / Diode / Interface_Expansion
   / ALeoExpress.
2. Embed the target symbol definition in each sheet that lacks it, copied from
   the KiCad 9 stock library (same format as the v9 schematics) or from
   symbols/ALeoExpress.kicad_sym.
3. Repoint footprint properties that name libraries that do not exist.

Before writing anything the sheets are copied to inventory/backup/.

Usage:  python inventory/migrate_catalog.py [--write]
"""
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_inventory import parse_sexpr, kids, text_of
from clean_fields import block_end, direct_children, HEAD

REPO = Path(__file__).resolve().parent.parent
PACK = REPO / "Combined_Common_Components_Pack"
BACKUP = REPO / "inventory" / "backup"
ALEO = REPO / "symbols" / "ALeoExpress.kicad_sym"
K9 = Path(r"C:\Program Files\KiCad\9.0\share\kicad\symbols")

MAP = {
    ("1_Library_GF", "R_SMD_0805"): "Device:R",
    ("1_Library_GF", "C_THT_RECT"): "Device:C",
    ("1_Library_GF", "TestPoint"): "Connector:TestPoint",
    ("1_Library_GF", "XL6019"): "ALeoExpress:XL6019",
    ("1_Library_GF", "BAV21W"): "Diode:BAV21",
    ("New_Library", "FM8002A"): "ALeoExpress:FM8002A",
    ("New_Library", "TP4056"): "ALeoExpress:TP4056",
    ("New_Library", "XL4001E1_C2988027"): "ALeoExpress:XL4001E1_C2988027",
    ("New_Library", "TF-CARD XG8P H1.5"): "ALeoExpress:TF-CARD XG8P H1.5",
    ("New_Library", "USB_C_Receptacle_USB2.0_8P"): "ALeoExpress:USB_C_Receptacle_USB2.0_8P",
    ("New_Library", "Conn_01x04_Socket"): "ALeoExpress:Conn_01x04_Socket",
    ("New_Library", "Heat Sink 34X12-25"): "ALeoExpress:Heat Sink 34X12-25",
    ("Symbols", "TP5100_C379389"): "ALeoExpress:TP5100_C379389",
    ("Symbols", "LED_Dual"): "ALeoExpress:LED_Dual",
    ("Custom_symbols", "ESP32-C3-DevKitM-1"): "ALeoExpress:ESP32-C3-DevKitM-1",
    # Deferred to Gate 4: KiCad 9 calls this Interface_Expansion:MCP23017_SO and
    # only KiCad 10 has MCP23017x-x-SO. Rename it after the sheets are upgraded.
}

FOOTPRINT_FIX = {
    "Library:HEATSINK-TH_L34.0-W12.0": "Aleoexpress:HEATSINK-TH_L34.0-W12.0",
    "Library:LED_Dual_3227": "Aleoexpress:LED_Dual_3227",
    "Library:ESOP-8_L4.9-W3.9-P1.27-LS6.0-BL-EP": "Aleoexpress:ESOP-8_L4.9-W3.9-P1.27-LS6.0-BL-EP",
    "Library:Hirose_DF13C_CL535-0404-8-51_1x04-1MP_P1.25mm_Vertical":
        "Aleoexpress:Hirose_DF13C_CL535-0404-8-51_1x04-1MP_P1.25mm_Vertical",
    "Library:TF-SMD_TF-CARD-XG8P-H1.5": "Aleoexpress:TF-SMD_TF-CARD-XG8P-H1.5",
    "ALeoExpress:TF-SMD_TF-CARD-XG8P-H1.5": "Aleoexpress:TF-SMD_TF-CARD-XG8P-H1.5",
    "Library:USB-C-SMD_GT-USB-7101A": "Aleoexpress:USB-C-SMD_GT-USB-7101A",
    "Library:SOP-8_L4.9-W3.9-P1.27-LS6.0-BL-EP": "Aleoexpress:ESOP-8_L4.9-W3.9-P1.27-LS6.0-BL-EP",
    "Package_SO:SOP-8_3.9x4.9mm_P1.27mm": "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
    "Library:Fuseholder_Blade_Mini": "Fuse:Fuseholder_Blade_Mini_Keystone_3568",
    "Safeboat_footprints:TQFN-16_L4.0-W4.0-P0.65-BL-EP":
        "Package_DFN_QFN:TQFN-16-1EP_4x4mm_P0.65mm_EP2.1x2.1mm",
    "Capacitor_Tantalum_SMD:CP_EIA-3216-18_Kemet-A_Pad1.58x1.35mm_HandSolder":
        "Capacitor_Tantalum_SMD:CP_EIA-3216-18_Kemet-A_HandSolder",
    "Package_SO:SO-8_5.3x6.2mm_P1.27mm": "Package_SO:SOIC-8_5.3x6.2mm_P1.27mm",
}


def find_block(text, needle):
    """Balanced block starting at needle."""
    start = text.find(needle)
    if start < 0:
        return None
    depth, i, in_str, esc = 0, start, False, False
    while i < len(text):
        c = text[i]
        if in_str:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                in_str = False
        elif c == '"':
            in_str = True
        elif c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return text[start : i + 1]
        i += 1
    return None


def lib_path(nick):
    if nick == "ALeoExpress":
        return ALEO
    return K9 / f"{nick}.kicad_sym"


def flatten_derived(child_block, lib, target):
    """Return a self-contained copy of a derived symbol.

    KiCad never stores (extends ...) inside a schematic's lib_symbols: it embeds
    the flattened symbol, parent graphics and pins included. This copies the
    parent body, renames it to the child, and overlays the child's properties.
    """
    m = re.search(r'\(extends "([^"]+)"\)', child_block)
    if not m:
        return child_block
    parent_bare = m.group(1).split(":")[-1]
    path = K9 / f"{lib}.kicad_sym"
    if not path.exists():
        raise FileNotFoundError(f"no parent library {path}")
    ptext = path.read_text(encoding="utf-8", errors="replace")
    pblock = find_block(ptext, f'(symbol "{parent_bare}"')
    if not pblock:
        raise LookupError(f"parent {parent_bare} not found in {path.name}")

    bare_target = target.split(":", 1)[1]
    pblock = pblock.replace(f'(symbol "{parent_bare}"', f'(symbol "{target}"', 1)
    pblock = re.sub(rf'\(symbol "{re.escape(parent_bare)}_', f'(symbol "{bare_target}_', pblock)

    child_props = {}
    for tag, s, e in direct_children(child_block, 0, len(child_block)):
        if tag == "property":
            hm = HEAD.match(child_block[s:e])
            if hm:
                child_props[hm.group(1)] = child_block[s:e]

    # overlay the child's properties onto the parent body
    edits = []
    for tag, s, e in direct_children(pblock, 0, len(pblock)):
        if tag != "property":
            continue
        hm = HEAD.match(pblock[s:e])
        if hm and hm.group(1) in child_props:
            edits.append((s, e, child_props.pop(hm.group(1))))
    for s, e, repl in sorted(edits, key=lambda x: x[0], reverse=True):
        pblock = pblock[:s] + repl + pblock[e:]

    if child_props:
        first_unit = None
        for tag, s, e in direct_children(pblock, 0, len(pblock)):
            if tag == "symbol":
                first_unit = s
                break
        idx = first_unit if first_unit is not None else pblock.rfind(")")
        add = "".join("\n\t\t" + b for b in child_props.values())
        pblock = pblock[:idx] + add + "\n" + pblock[idx:]
    return pblock


def definition(target):
    """Return the symbol definition text, renamed to Lib:Name.

    Derived symbols are flattened: KiCad's schematics embed the parent body, not
    an (extends ...) reference, so a plain copy of the child is not loadable.
    """
    lib, name = target.split(":", 1)
    path = lib_path(lib)
    if not path.exists():
        raise FileNotFoundError(f"no source library for {target}: {path}")
    text = path.read_text(encoding="utf-8", errors="replace")
    block = find_block(text, f'(symbol "{name}"')
    if not block:
        raise LookupError(f"{name} not found in {path.name}")
    # Only the top-level name is prefixed. Nested units keep the bare name
    # (R_0_1), which is what KiCad writes inside a schematic's lib_symbols.
    block = block.replace(f'(symbol "{name}"', f'(symbol "{target}"', 1)
    return flatten_derived(block, lib, target)


def indent(block, tabs=2):
    pad = "\t" * tabs
    return "\n".join(pad + line for line in block.splitlines())


def migrate_text(text):
    root = parse_sexpr(text)
    libs = kids(root, "lib_symbols")
    defs = {s[1] for s in kids(libs[0], "symbol")} if libs else set()

    used = [text_of(i, "lib_id") for i in kids(root, "symbol") if text_of(i, "lib_id")]
    wanted = set()
    for lid in used:
        if ":" in lid:
            lib, name = lid.split(":", 1)
            tgt = MAP.get((lib, name))
            if tgt:
                wanted.add(tgt)

    injected = []
    for tgt in sorted(wanted - defs):
        text = insert_definition(text, tgt)
        injected.append(tgt)

    remapped = 0
    for (lib, name), tgt in MAP.items():
        old = f'{lib}:{name}'
        n = text.count(f'(lib_id "{old}")')
        if n:
            text = text.replace(f'(lib_id "{old}")', f'(lib_id "{tgt}")')
            remapped += n
        text = text.replace(f'(lib_name "{old}")', f'(lib_name "{tgt}")')

    fixed = 0
    for old, new in FOOTPRINT_FIX.items():
        needle = f'(property "Footprint" "{old}"'
        n = text.count(needle)
        if n:
            text = text.replace(needle, f'(property "Footprint" "{new}"')
            fixed += n
    return text, injected, remapped, fixed


def insert_definition(text, target):
    block = definition(target)
    # insert before the closing paren of the (lib_symbols ...) block
    start = text.find("(lib_symbols")
    tail = find_block(text, "(lib_symbols")
    if not tail:
        raise LookupError("no lib_symbols block")
    end = start + len(tail) - 1  # index of the closing paren
    return text[:end] + indent(block) + "\n" + text[end:]


def validate(text, name):
    root = parse_sexpr(text)
    libs = kids(root, "lib_symbols")
    defs = {s[1] for s in kids(libs[0], "symbol")} if libs else set()
    missing = sorted({text_of(i, "lib_id") for i in kids(root, "symbol")
                      if text_of(i, "lib_id") and text_of(i, "lib_id") not in defs})
    legacy = sorted({lid for lid in (text_of(i, "lib_id") for i in kids(root, "symbol"))
                     if lid and lid.split(":")[0] in {"1_Library_GF", "New_Library", "Symbols", "Custom_symbols"}})
    return missing, legacy


def main(write):
    sheets = sorted(PACK.rglob("*.kicad_sch"))
    total = {"inj": 0, "map": 0, "fp": 0, "missing": 0, "legacy": 0}
    for sheet in sheets:
        original = sheet.read_text(encoding="utf-8")
        text, injected, remapped, fixed = migrate_text(original)
        if text == original:
            continue
        missing, legacy = validate(text, sheet.name)
        print(f"{sheet.name:38s} inject {len(injected):2d}  remap {remapped:3d}  fp {fixed:2d}"
              f"  missing {len(missing):2d}  legacy {len(legacy)}")
        if missing:
            print("   still missing:", ", ".join(missing))
        total["inj"] += len(injected)
        total["map"] += remapped
        total["fp"] += fixed
        total["missing"] += len(missing)
        total["legacy"] += len(legacy)
        if write:
            BACKUP.mkdir(parents=True, exist_ok=True)
            shutil.copy2(sheet, BACKUP / sheet.name)
            sheet.write_text(text, encoding="utf-8")
    print(f"\ntotals: injected {total['inj']}, remapped {total['map']}, footprints {total['fp']}, "
          f"missing {total['missing']}, legacy {total['legacy']}")
    print("written" if write else "dry run, nothing written")


if __name__ == "__main__":
    main("--write" in sys.argv)
