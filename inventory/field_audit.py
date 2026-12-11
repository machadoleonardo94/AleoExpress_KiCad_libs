#!/usr/bin/env python3
"""Audit every field name used by the catalog and the custom library.

For each field: how often it appears, how many of those are non-empty, example
values, and which symbols carry it. Always-blank fields are purge candidates.

Writes inventory/fields.csv and prints the table.

Usage:  python inventory/field_audit.py
"""
import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_inventory import parse_sexpr, kids, text_of

REPO = Path(__file__).resolve().parent.parent
PACK = REPO / "Combined_Common_Components_Pack"
SYMLIB = REPO / "symbols" / "ALeoExpress.kicad_sym"
OUT = REPO / "inventory" / "fields.csv"

SKIP = {"Reference", "Value", "Footprint", "Datasheet"}


def collect(blocks):
    stats = {}
    for sym in blocks:
        lid = text_of(sym, "lib_id") or sym[1]
        for p in kids(sym, "property"):
            if len(p) < 3:
                continue
            name, value = p[1], p[2]
            s = stats.setdefault(name, {"n": 0, "nonempty": 0, "examples": [],
                                        "symbols": set(), "values": Counter()})
            s["n"] += 1
            if value.strip():
                s["nonempty"] += 1
                s["values"][value.strip()] += 1
                if len(s["examples"]) < 2 and value.strip() not in s["examples"]:
                    s["examples"].append(value.strip()[:48])
            s["symbols"].add(lid)
    return stats


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    instances = []
    for f in sorted(PACK.rglob("*.kicad_sch")):
        root = parse_sexpr(f.read_text(encoding="utf-8", errors="replace"))
        instances += [s for s in kids(root, "symbol") if text_of(s, "lib_id")]

    libroot = parse_sexpr(SYMLIB.read_text(encoding="utf-8", errors="replace"))
    libsyms = kids(libroot, "symbol")

    cat = collect(instances)
    lib = collect(libsyms)

    rows = []
    for name in sorted(set(cat) | set(lib)):
        c = cat.get(name, {"n": 0, "nonempty": 0, "examples": [], "symbols": set(), "values": Counter()})
        l = lib.get(name, {"n": 0, "nonempty": 0, "examples": [], "symbols": set(), "values": Counter()})
        rows.append({
            "field": name,
            "catalog_count": c["n"],
            "catalog_nonempty": c["nonempty"],
            "catalog_blank": c["n"] - c["nonempty"],
            "library_count": l["n"],
            "library_nonempty": l["nonempty"],
            "distinct_values": len(c["values"]),
            "example": " | ".join(c["examples"]) or " | ".join(l["examples"]),
            "used_by": len(c["symbols"]),
        })
    rows.sort(key=lambda r: (-r["catalog_count"], r["field"]))

    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    print(f"{'field':28s} {'catalog':>7s} {'nonempty':>8s} {'blank':>6s} {'lib':>4s} {'distinct':>8s}  example")
    for r in rows:
        print(f"{r['field'][:28]:28s} {r['catalog_count']:7d} {r['catalog_nonempty']:8d} "
              f"{r['catalog_blank']:6d} {r['library_count']:4d} {r['distinct_values']:8d}  {r['example'][:44]}")
    print(f"\n{len(rows)} field names -> {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()
