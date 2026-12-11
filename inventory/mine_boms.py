#!/usr/bin/env python3
"""Mine BOM files across C:/Github to fill missing LCSC / MPN / manufacturer data.

Every project under C:/Github keeps a production BOM. Those rows are real
orderable parts, so they beat a web search for filling the catalog's gaps.

Match order, strongest first:
  1. same MPN                     -> LCSC + manufacturer
  2. same Value + same Footprint  -> LCSC (+ MPN, manufacturer)
  3. same Value + same footprint stem (after the last ':')

Conflicting matches are reported as ambiguous instead of guessed.

Writes inventory/bom_candidates.csv and prints a summary.

Usage:  python inventory/mine_boms.py
"""
import csv
import io
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_inventory import parse_sexpr, kids, text_of

REPO = Path(__file__).resolve().parent.parent
PACK = REPO / "Combined_Common_Components_Pack"
GITHUB = Path(r"C:\Github")
OUT = REPO / "inventory" / "bom_candidates.csv"

SKIP = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist",
        "build", ".pio", "deepseek-harness"}

ALIASES = {
    "value": ("value", "comment", "val", "part", "component"),
    "footprint": ("footprint", "package", "footprint (mm)"),
    "lcsc": ("lcsc", "lcsc part", "lcsc part #", "lcsc#", "jlcpcb part #",
             "lcsc part number", "supplier part number 1"),
    "mpn": ("mpn", "manufacturer part number", "mfr. part number",
            "manufacturer part", "part number", "mfr part number"),
    "manufacturer": ("manufacturer", "mfr", "mfg", "brand"),
}


SIZE = re.compile(r"(0201|0402|0603|0805|1206|1210|1812|2010|2512)")
FAMILY = {"resistor": "R", "capacitor": "C", "led": "LED", "diode": "D",
          "inductor": "L", "fuse": "F", "crystal": "Y"}


def package(fp):
    """0805 from either Resistor_SMD:R_0805_2012Metric or a bare '0805'."""
    if not fp:
        return ""
    stem = fp.split(":")[-1]
    m = SIZE.search(stem)
    if m:
        return m.group(1)
    for hint in ("SOT-23-6", "TSOT-23-6", "SOT-23", "SOD-123", "SOD-323",
                 "SMA", "SMB", "SMC", "MELF", "SOIC-8", "DIP-4", "SIP-4"):
        if hint.lower() in stem.lower():
            return hint
    return stem.lower()


def family(fp):
    stem = fp.split(":")[-1].lower()
    for key, val in FAMILY.items():
        if stem.startswith(key):
            return val
    return ""


def norm(s):
    return re.sub(r"[\s\-_/]+", "", (s or "").lower())


def nval(v):
    """4k7 -> 4.7k, 100n -> 100nf, 0R22 -> 0.22, 1K -> 1k."""
    s = (v or "").strip().lower().replace("µ", "u").replace("Ω", "r").replace("ohm", "")
    s = s.replace(" ", "")
    m = re.fullmatch(r"(\d+)r(\d+)", s)
    if m:
        s = f"{m.group(1)}.{m.group(2)}"
    m = re.fullmatch(r"(\d+)k(\d+)", s)
    if m:
        s = f"{m.group(1)}.{m.group(2)}k"
    m = re.fullmatch(r"([\d.]+)(n|u|p)", s)
    if m:
        s = s + "f"
    return s


def read_bom(path):
    """Yield dict rows with normalised keys; returns [] on parse failure."""
    try:
        text = path.read_text(encoding="utf-8-sig", errors="replace")
    except Exception:
        return []
    sample = "\n".join(text.splitlines()[:8])
    delim = ","
    try:
        delim = csv.Sniffer().sniff(sample, delimiters=",;\t").delimiter
    except csv.Error:
        delim = ";" if sample.count(";") > sample.count(",") else ","
    try:
        rows = list(csv.reader(io.StringIO(text), delimiter=delim))
    except csv.Error:
        return []
    rows = [r for r in rows if any(c.strip() for c in r)]
    if len(rows) < 2:
        return []
    header_idx = None
    for i, r in enumerate(rows[:6]):
        cells = [c.strip().lower() for c in r]
        if any(c in ALIASES["value"] for c in cells):
            header_idx = i
            break
    if header_idx is None:
        return []
    header = [c.strip().lower() for c in rows[header_idx]]
    col = {}
    for key, names in ALIASES.items():
        for idx, h in enumerate(header):
            if h in names:
                col[key] = idx
                break
    if "value" not in col:
        return []
    out = []
    for r in rows[header_idx + 1:]:
        get = lambda k: r[col[k]].strip() if k in col and col[k] < len(r) else ""
        v = get("value")
        if not v:
            continue
        out.append({
            "value": v,
            "footprint": get("footprint"),
            "lcsc": get("lcsc"),
            "mpn": get("mpn"),
            "manufacturer": get("manufacturer"),
            "source": str(path.relative_to(GITHUB)),
        })
    return out


def catalog_parts():
    parts = []
    for f in sorted(PACK.rglob("*.kicad_sch")):
        root = parse_sexpr(f.read_text(encoding="utf-8", errors="replace"))
        for s in kids(root, "symbol"):
            lid = text_of(s, "lib_id")
            if not lid or lid.startswith("power:"):
                continue
            p = {x[1]: x[2] for x in kids(s, "property") if len(x) >= 3}
            parts.append({
                "lib_id": lid,
                "sheet": f.stem,
                "value": p.get("Value", "").strip(),
                "footprint": p.get("Footprint", "").strip(),
                "lcsc": p.get("LCSC", "").strip(),
                "mpn": p.get("MPN", "").strip(),
                "manufacturer": p.get("Manufacturer", "").strip(),
            })
    return parts


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    boms, rows = [], []
    for root, dirs, files in os.walk(GITHUB):
        dirs[:] = [d for d in dirs if d not in SKIP]
        for f in files:
            low = f.lower()
            if low.endswith(".csv") and ("bom" in low or "bill" in low):
                p = Path(root) / f
                if REPO in p.parents:
                    continue  # never mine our own output
                boms.append(p)
    for b in boms:
        rows += read_bom(b)
    print(f"BOM files: {len(boms)}, parsed rows: {len(rows)}")
    by_lcsc = sum(1 for r in rows if r["lcsc"])
    by_mpn = sum(1 for r in rows if r["mpn"])
    print(f"rows with LCSC: {by_lcsc}, with MPN: {by_mpn}")

    idx_mpn = defaultdict(list)
    idx_pkg = defaultdict(list)
    idx_lcsc = defaultdict(list)
    for r in rows:
        if r["mpn"]:
            idx_mpn[norm(r["mpn"])].append(r)
        if r["value"] and r["footprint"]:
            idx_pkg[(nval(r["value"]), package(r["footprint"]))].append(r)
        if re.fullmatch(r"C\d{4,}", r["lcsc"] or ""):
            idx_lcsc[r["lcsc"]].append(r)

    parts = catalog_parts()
    need = [p for p in parts if not p["lcsc"]]
    print(f"catalog parts: {len(parts)}, missing LCSC: {len(need)}")

    out = []
    for p in need:
        hits, how = [], ""
        if p["mpn"] and idx_mpn.get(norm(p["mpn"])):
            hits, how = idx_mpn[norm(p["mpn"])], "mpn"
        else:
            key = (nval(p["value"]), package(p["footprint"]))
            cands = idx_pkg.get(key, [])
            fam = family(p["footprint"])
            if fam and cands:
                same = [c for c in cands if not family(c["footprint"]) or family(c["footprint"]) == fam]
                if same:
                    cands = same
            if cands:
                hits, how = cands, "value+package"

        code_count = Counter(h["lcsc"] for h in hits if re.fullmatch(r"C\d{4,}", h["lcsc"] or ""))
        codes = [c for c, _ in code_count.most_common(3)]
        mpns = sorted({h["mpn"] for h in hits if h["mpn"]})
        mfrs = sorted({h["manufacturer"] for h in hits if h["manufacturer"]})
        confidence = "none"
        note = ""
        if codes:
            confidence = "strong" if len(code_count) == 1 else "ambiguous"
            note = ", ".join(f"{c} x{n}" for c, n in code_count.most_common(3))
        elif mpns:
            confidence = "mpn-only"
        out.append({
            "kind": "fill-lcsc",
            "sheet": p["sheet"],
            "lib_id": p["lib_id"],
            "value": p["value"],
            "footprint": p["footprint"],
            "current_mpn": p["mpn"],
            "proposed_lcsc": ";".join(codes),
            "proposed_mpn": ";".join(mpns[:2]),
            "proposed_manufacturer": ";".join(mfrs[:2]),
            "match": how,
            "confidence": confidence,
            "source": hits[0]["source"] if hits else "",
            "note": note,
        })

    # reverse lookup: a known LCSC code can recover MPN and manufacturer
    enrich = 0
    for p in parts:
        if not re.fullmatch(r"C\d{4,}", p["lcsc"] or ""):
            continue
        if p["mpn"] and p["manufacturer"]:
            continue
        hits = idx_lcsc.get(p["lcsc"], [])
        mpns = sorted({h["mpn"] for h in hits if h["mpn"]})
        mfrs = sorted({h["manufacturer"] for h in hits if h["manufacturer"]})
        if not mpns and not mfrs:
            continue
        enrich += 1
        out.append({
            "kind": "enrich",
            "sheet": p["sheet"],
            "lib_id": p["lib_id"],
            "value": p["value"],
            "footprint": p["footprint"],
            "current_mpn": p["mpn"],
            "proposed_lcsc": p["lcsc"],
            "proposed_mpn": ";".join(mpns[:2]),
            "proposed_manufacturer": ";".join(mfrs[:2]),
            "match": "lcsc",
            "confidence": "strong",
            "source": hits[0]["source"],
            "note": f"{len(mpns)} MPN, {len(mfrs)} manufacturer",
        })
    print(f"enrich candidates (LCSC -> MPN/manufacturer): {enrich}")

    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader()
        w.writerows(out)

    c = Counter(o["confidence"] for o in out)
    print("\nfill result:", dict(c))
    for o in out:
        if o["confidence"] in ("strong", "ambiguous"):
            print(f"  {o['confidence']:9s} {o['value'][:20]:20s} {o['proposed_lcsc'][:24]:24s} <- {o['source']}")
    print(f"\ndetails: {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
