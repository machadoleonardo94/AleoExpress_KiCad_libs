#!/usr/bin/env python3
"""Decode MPNs into part facts and reconcile the catalog's Value/Description.

Supplier part numbers encode the part. For the families used here that is
deterministic, so no page scraping is needed:

  UNI-ROYAL resistor  0402WGF2001TCE  -> 0402, 1/16W, 1%, 2k
  Yageo capacitor     CC0805KRX7R9BB104 -> 0805, 10%, 100nF
  Kemet capacitor     C0805C104J5RALTU  -> 0805, 5%,  100nF
  Samsung capacitor   CL21A106KAYNNNE   -> 0805, 10%, 10uF
  Polymer capacitor   35TKV220M8X10.5   -> 35V, 220uF, 8x10.5

If the decoded value and case agree with the catalog, the Description is stale
and gets rewritten. If they disagree, the part and the MPN are different things:
that row is written to inventory/mpn_decisions.csv for a human decision and is
never edited automatically.

Usage:  python inventory/decode_mpn.py [--write]
"""
import csv
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_inventory import parse_sexpr, kids, text_of
from check_codes import parse_value, SIZE
from clean_fields import block_end, direct_children, HEAD, escape

REPO = Path(__file__).resolve().parent.parent
PACK = REPO / "Combined_Common_Components_Pack"
OUT = REPO / "inventory" / "mpn_decisions.csv"
BACKUP = REPO / "inventory" / "backup_mpn"

POWER = {"WH": 1 / 32, "WM": 1 / 20, "WG": 1 / 16, "WA": 1 / 10,
         "W8": 1 / 8, "W4": 1 / 4, "W2": 1 / 2, "07": 3 / 4, "1W": 1.0}
TOL = {"D": 0.5, "F": 1.0, "G": 2.0, "J": 5.0, "K": 10.0, "M": 20.0, "Z": 80.0}
CL_SIZE = {"05": "0402", "10": "0603", "21": "0805", "31": "1206", "32": "1210"}


def cap_pf(code):
    """104 -> 100nF: XY x 10^Z picofarads."""
    return int(code[:2]) * (10 ** int(code[2])) * 1e-12


def sig_exp(digits):
    """'2001' -> 2000, '510K' -> 5.1, '022K' -> 0.22."""
    if digits.startswith("R"):
        return float("0." + digits[1:])
    head, last = digits[:3], digits[3]
    exp = {"J": -1, "K": -2, "L": -3}.get(last)
    if exp is None:
        exp = int(last)
    return int(head) * (10 ** exp)


def dec_uniroyal(m):
    mt = re.match(r"^(\d{4})(W[A-Z0-9]|07|1W)([DFGJ])([0-9R][0-9JKL]{2}[0-9JKL])(.*)$", m)
    if not mt:
        return None
    size, pw, tol, val = mt.group(1), mt.group(2), mt.group(3), mt.group(4)
    return {"kind": "R", "size": size, "value": sig_exp(val), "tol": TOL[tol],
            "power": POWER.get(pw)}


def dec_yageo(m):
    mt = re.match(r"^CC(\d{4})([JKMZ])([A-Z0-9]+?)(\d{3})$", m)
    if not mt:
        return None
    return {"kind": "C", "size": mt.group(1), "tol": TOL[mt.group(2)],
            "value": cap_pf(mt.group(3))}


def dec_kemet(m):
    mt = re.match(r"^C(\d{4})C(\d{3})([A-Z])", m)
    if not mt:
        return None
    return {"kind": "C", "size": mt.group(1), "tol": TOL.get(mt.group(3)),
            "value": cap_pf(mt.group(2))}


def dec_samsung(m):
    mt = re.match(r"^CL(\d{2})([A-Z])(\d{3})([A-Z])", m)
    if not mt or mt.group(1) not in CL_SIZE:
        return None
    return {"kind": "C", "size": CL_SIZE[mt.group(1)], "tol": TOL.get(mt.group(4)),
            "value": cap_pf(mt.group(3))}


def dec_polymer(m):
    mt = re.match(r"^(\d{2})T[KZ]V(\d{3})M([\d.]+)X([\d.]+)", m)
    if not mt:
        return None
    return {"kind": "C", "size": "", "tol": 20.0,
            "value": int(mt.group(2)) * 1e-6, "volt": int(mt.group(1)),
            "case": f"{mt.group(3)}x{mt.group(4)}"}


DECODERS = (dec_uniroyal, dec_yageo, dec_kemet, dec_samsung, dec_polymer)


def decode(mpn):
    for d in DECODERS:
        try:
            r = d(mpn)
        except Exception:
            r = None
        if r:
            return r
    return None


def fmt(kind, v):
    if v is None:
        return ""
    if kind == "R":
        if v >= 1e6:
            return f"{v/1e6:g}M"
        if v >= 1e3:
            return f"{v/1e3:g}k"
        return f"{v:g}"
    for unit, scale in (("m", 1e-3), ("u", 1e-6), ("n", 1e-9), ("p", 1e-12)):
        if v >= scale:
            return f"{v/scale:g}{unit}F"
    return f"{v:g}F"


def describe(d):
    val = fmt(d["kind"], d["value"])
    if d["kind"] == "R":
        pw = d.get("power")
        pws = f" {pw*1000:g}mW" if pw else ""
        return f"RES {val}Ω ±{d['tol']:g}%{pws} {d['size']}".strip()
    if d.get("volt"):
        return f"CAP {val} {d['volt']}V ±{d['tol']:g}% {d.get('case','')}".strip()
    tol = f" ±{d['tol']:g}%" if d.get("tol") else ""
    return f"CAP {val}{tol} {d['size']}".strip()


def main(write):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    decisions = []
    fixes = 0
    for path in sorted(PACK.rglob("*.kicad_sch")):
        text = path.read_text(encoding="utf-8")
        edits = []
        end = block_end(text, 0)
        for tag, s, e in direct_children(text, 0, end):
            if tag != "symbol" or "lib_id" not in text[s:e]:
                continue
            props = {}
            for t2, s2, e2 in direct_children(text, s, e):
                if t2 == "property":
                    m = HEAD.match(text[s2:e2])
                    if m:
                        props[m.group(1)] = (m.group(2), s2, e2, m.end())
            mpn = props.get("MPN", ("",))[0].strip()
            if not mpn:
                continue
            d = decode(mpn)
            if not d:
                continue
            value = props.get("Value", ("",))[0].strip()
            fp = props.get("Footprint", ("",))[0].strip()
            cat_val = parse_value(value, d["kind"])
            fp_pkg = SIZE.search(fp.split(":")[-1])
            cat_pkg = fp_pkg.group(1) if fp_pkg else ""
            if cat_val is None:
                agree = False
            elif cat_val == 0 or d["value"] == 0:
                agree = cat_val == d["value"]
            else:
                agree = abs(cat_val - d["value"]) / max(cat_val, d["value"]) <= 0.01
            size_ok = not d["size"] or not cat_pkg or d["size"] == cat_pkg

            row = {"sheet": path.stem, "value": value, "footprint": fp.split(":")[-1],
                   "mpn": mpn, "decoded": describe(d),
                   "decoded_value": fmt(d["kind"], d["value"]), "decoded_size": d["size"],
                   "catalog_value": value, "catalog_size": cat_pkg,
                   "verdict": ""}
            if agree and size_ok:
                row["verdict"] = "description-stale"
                desc = props.get("Description")
                if desc and desc[0] != describe(d):
                    s2, e2, hend = desc[1], desc[2], desc[3]
                    edits.append((s2, e2, f'(property "Description" "{escape(describe(d))}"'
                                           + text[s2:e2][hend:]))
                    fixes += 1
            elif not agree:
                row["verdict"] = "value-mismatch"
            else:
                row["verdict"] = "size-mismatch"
            decisions.append(row)

        if edits:
            if write:
                BACKUP.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, BACKUP / path.name)
                new = text
                for s2, e2, r in sorted(edits, key=lambda x: x[0], reverse=True):
                    new = new[:s2] + r + new[e2:]
                path.write_text(new, encoding="utf-8")

    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(decisions[0].keys()))
        w.writeheader()
        w.writerows(decisions)

    from collections import Counter
    print("decoded parts:", len(decisions), dict(Counter(d["verdict"] for d in decisions)))
    print("description fixes applied:", fixes if write else f"would apply {fixes}")
    print("\nvalue mismatches (manual decisions):")
    for d in decisions:
        if d["verdict"] != "description-stale":
            print(f"  {d['verdict']:15s} {d['value'][:10]:10s} vs {d['decoded_value']:8s} "
                  f"{d['mpn'][:24]:24s} {d['sheet']}")
    print(f"\ndetails: {OUT.relative_to(REPO)}")
    print("written" if write else "dry run, nothing written")


if __name__ == "__main__":
    main("--write" in sys.argv)
