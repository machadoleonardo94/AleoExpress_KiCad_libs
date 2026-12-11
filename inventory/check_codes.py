#!/usr/bin/env python3
"""Find catalog parts whose LCSC code does not describe the part.

The Description field comes from the LCSC product page, so it is evidence about
what the code actually buys. When it disagrees with Value or Footprint, the code
is almost always wrong for that part (a code shared by several values is the
classic case). A wrong code is worse than no code, because it orders the wrong
part.

Checks per part:
  value     - resistance/capacitance/inductance in Description vs Value
  package   - case size in Description vs Footprint
  shared    - one code used by several distinct values

Writes inventory/code_issues.csv.

Usage:  python inventory/check_codes.py
"""
import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_inventory import parse_sexpr, kids, text_of

REPO = Path(__file__).resolve().parent.parent
PACK = REPO / "Combined_Common_Components_Pack"
OUT = REPO / "inventory" / "code_issues.csv"

SIZE = re.compile(r"\b(0201|0402|0603|0805|1206|1210|1812|2010|2512)\b")
R_DESC = re.compile(r"([\d.]+)\s*([kKmM]?)\s*Ω")
C_DESC = re.compile(r"([\d.]+)\s*([pnuµm]?)\s*F\b")
L_DESC = re.compile(r"([\d.]+)\s*([pnuµm]?)\s*H\b")

MULT = {"": 1, "k": 1e3, "K": 1e3, "M": 1e6, "m": 1e-3, "G": 1e9,
        "p": 1e-12, "n": 1e-9, "u": 1e-6, "µ": 1e-6}


def family(fp):
    full = (fp or "").lower()
    stem = full.split(":")[-1]
    if full.startswith("resistor") or re.match(r"^r_", stem):
        return "R"
    if full.startswith("capacitor") or re.match(r"^(c|cp)_", stem):
        return "C"
    if full.startswith("inductor") or re.match(r"^l_", stem):
        return "L"
    return ""


def parse_value(text, kind):
    """Numeric value in base units from a Value field like 4k7 / 100nF / 0R22."""
    if not text:
        return None
    s = text.strip().replace("µ", "u").replace("ω", "").replace("Ω", "").replace(" ", "")
    s = re.sub(r"[fFhH]$", "", s)
    m = re.fullmatch(r"(\d+)[rR](\d+)", s)
    if m:
        return float(f"{m.group(1)}.{m.group(2)}")
    m = re.fullmatch(r"(\d+)[kK](\d+)", s)
    if m:
        return float(f"{m.group(1)}.{m.group(2)}") * 1e3
    m = re.match(r"(\d+(?:\.\d+)?)([pnumkKM]?)", s)
    if not m:
        return None
    num, suf = float(m.group(1)), m.group(2)
    if kind == "R" and suf in ("u", "n", "p"):
        return None
    return num * MULT.get(suf, 1)


def parse_description(text, kind):
    """First value of the right kind inside a product description."""
    if not text:
        return None, ""
    pat = {"R": R_DESC, "C": C_DESC, "L": L_DESC}.get(kind)
    if not pat:
        return None, ""
    m = pat.search(text)
    if not m:
        return None, ""
    return float(m.group(1)) * MULT.get(m.group(2), 1), m.group(0)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    parts = []
    for f in sorted(PACK.rglob("*.kicad_sch")):
        root = parse_sexpr(f.read_text(encoding="utf-8", errors="replace"))
        for s in kids(root, "symbol"):
            lid = text_of(s, "lib_id")
            if not lid or lid.startswith("power:"):
                continue
            p = {x[1]: x[2] for x in kids(s, "property") if len(x) >= 3}
            parts.append({
                "sheet": f.stem, "lib_id": lid,
                "value": p.get("Value", "").strip(),
                "footprint": p.get("Footprint", "").strip(),
                "lcsc": p.get("LCSC", "").strip(),
                "desc": p.get("Description", "").strip(),
            })

    def vkey(p):
        kind = family(p["footprint"])
        v = parse_value(p["value"], kind)
        if v is None:
            return p["value"].lower()
        return f"{v:.6g}"

    by_code = defaultdict(set)
    for p in parts:
        if re.fullmatch(r"C\d{4,}", p["lcsc"]):
            by_code[p["lcsc"]].add(vkey(p))

    issues = []
    for p in parts:
        if not re.fullmatch(r"C\d{4,}", p["lcsc"]):
            continue
        kind = family(p["footprint"])
        if not kind or kind not in ("R", "C", "L"):
            continue
        v = parse_value(p["value"], kind)
        d, token = parse_description(p["desc"], kind)
        notes = []
        if v and d and abs(v - d) / max(v, d) > 0.01:
            notes.append(f"value {p['value']} vs desc {token}")
        fp_pkg = SIZE.search(p["footprint"].split(":")[-1])
        ds_pkg = SIZE.search(p["desc"])
        if fp_pkg and ds_pkg and fp_pkg.group(1) != ds_pkg.group(1):
            notes.append(f"package {fp_pkg.group(1)} vs desc {ds_pkg.group(1)}")
        if len(by_code[p["lcsc"]]) > 1:
            notes.append(f"code shared by {len(by_code[p['lcsc']])} values")
        if notes:
            issues.append({
                "sheet": p["sheet"], "value": p["value"], "footprint": p["footprint"],
                "lcsc": p["lcsc"], "description": p["desc"][:90],
                "issues": "; ".join(notes),
            })

    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["sheet", "value", "footprint", "lcsc",
                                          "description", "issues"])
        w.writeheader()
        w.writerows(issues)

    print(f"parts with a code: {sum(1 for p in parts if p['lcsc'])}")
    print(f"parts flagged: {len(issues)}")
    kinds = defaultdict(int)
    for i in issues:
        for n in i["issues"].split("; "):
            kinds[n.split()[0]] += 1
    print("by check:", dict(kinds))
    print()
    for i in issues[:15]:
        print(f"  {i['lcsc']:11s} {i['value'][:10]:10s} {i['issues'][:70]}")
    print(f"\ndetails: {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
