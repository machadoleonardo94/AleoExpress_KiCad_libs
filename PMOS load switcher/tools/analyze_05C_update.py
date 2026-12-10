"""Analyse the 05C update cases and write the benchmark tables.

Reads the ``.log`` measurement dumps and, where a source-node voltage is
needed, the matching ``.raw`` transient file.  Outputs:

* results/05C_update_benchmark.csv   - one row per case / sample point
* results/05C_update_order.csv       - the isolated PMOS-order comparison
* results/05C_update_summary.json    - everything the report builder needs
* results/05C_update_summary.md      - human-readable tables

Usage:  python tools/analyze_05C_update.py
"""
from __future__ import annotations

import csv
import json
import os
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from read_ltraw import read_raw  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SCHEM = ROOT / "schematics" / "05C_load_switcher_drain_source_compare"
CASES = SCHEM / "sim" / "cases"
RES = SCHEM / "results"
RES.mkdir(exist_ok=True)

PAIR_REF = ("Q3", "Q4")
PAIR_ALT = ("Q5", "Q6")


def parse_log(path: Path) -> dict:
    out = {}
    txt = path.read_text(encoding="utf-8", errors="replace")
    for m in re.finditer(r"^([a-z0-9_]+):.*?=([\-0-9.eE+]+) (?:at|FROM)", txt, re.M):
        out[m.group(1)] = float(m.group(2))
    return out


def at(t, v, x):
    return float(np.interp(x, t, v))


def source_powers(raw_path: Path):
    """Return exact battery/USB powers at 31 ms and 56 ms."""
    _, d = read_raw(raw_path)
    t = d["time"]
    out = {}
    for tm, tag in ((0.031, "31"), (0.056, "56")):
        vb = at(t, d["V(v_batt)"], tm)
        ib = -at(t, d["I(V1)"], tm)
        vu = at(t, d["V(vusb)"], tm)
        iu = -at(t, d["I(V2)"], tm)
        p001 = at(t, d["V(p001)"], tm)
        out[tag] = {"Vbatt": vb, "Ibatt": ib, "Pbatt": vb * ib,
                    "Vusb": vu, "Iusb": iu, "Pusb": p001 * iu,
                    "Pusb5": 5.0 * iu, "Vp001": p001,
                    "Vload": at(t, d["V(load)"], tm)}
    return out


def seq_row(name: str, log: dict, raw: Path | None) -> dict:
    src = source_powers(raw) if raw and raw.exists() else {}
    row = {"case": name}
    for tag in ("31", "56"):
        p = src.get(tag, {})
        iload = log.get(f"iload_{tag}", 0.0)
        vload = log.get(f"vload_{tag}", 0.0)
        row[f"Vload_{tag}"] = vload
        row[f"Iload_{tag}"] = iload
        row[f"Vusb_{tag}"] = log.get(f"vusb_{tag}", 0.0)
        row[f"Iusb_{tag}"] = p.get("Iusb", 0.0)
        row[f"Ibatt_{tag}"] = log.get(f"ibatt_{tag}", 0.0)
        row[f"Pbatt_{tag}"] = p.get("Pbatt", log.get(f"ibatt_{tag}", 0.0) * 4.2)
        row[f"Pusb_{tag}"] = p.get("Pusb", 0.0)
        row[f"Pusb5_{tag}"] = p.get("Pusb5", 0.0)
        if tag == "56":
            row["Pcable_56"] = p.get("Pusb5", 0.0) - p.get("Pusb", 0.0)
        row[f"Pload_{tag}"] = vload * iload
        for dev in ("Q1", "Q2", "Q3", "Q4", "Q5", "Q6"):
            row[f"P{dev}_{tag}"] = log.get(f"p{dev.lower()}_{tag}", 0.0)
        row[f"PD1_{tag}"] = log.get(f"pd1_{tag}", 0.0)
        row[f"PD9_{tag}"] = log.get(f"pd9_{tag}", 0.0)
        ref_pair = row[f"PQ3_{tag}"] + row[f"PQ4_{tag}"]
        pmos = row[f"PQ1_{tag}"] + row[f"PQ2_{tag}"] + ref_pair
        row[f"pair_{tag}"] = ref_pair
        row[f"pmos_{tag}"] = pmos
        if tag == "31":
            row["Pcell_31"] = 4.2 * row[f"Ibatt_{tag}"]
            row["Pcell_loss_31"] = row["Pcell_31"] - row[f"Pbatt_{tag}"]
            row["eff_31"] = row[f"Pload_{tag}"] / row[f"Pbatt_{tag}"] if row[f"Pbatt_{tag}"] else 0.0
            row["eff_cell_31"] = row[f"Pload_{tag}"] / row["Pcell_31"] if row["Pcell_31"] else 0.0
        else:
            row["eff_56"] = row[f"Pload_{tag}"] / row[f"Pusb_{tag}"] if row[f"Pusb_{tag}"] else 0.0
            row["eff_usb5_56"] = row[f"Pload_{tag}"] / row[f"Pusb5_{tag}"] if row[f"Pusb5_{tag}"] else 0.0
    row["surge_10ms"] = log.get("ibatt_pk_10", 0.0)
    row["inrush_50ms"] = log.get("iusb_pk_in", 0.0)
    row["handover_peak_60ms"] = log.get("ibatt_pk_60", 0.0)
    row["handover_min_60ms"] = log.get("ibatt_min_60", 0.0)
    row["vload_min_60ms"] = log.get("vload_min60", 0.0)
    return row


def order_row(name: str, log: dict) -> dict:
    order = "ref" if "_ref_" in name else "alt"
    m = re.search(r"_(1A|2A)_(\d+C)_", name)
    gate = "stiff" if name.endswith("stiff") else "real"
    pair = (log.get("pq3", 0) + log.get("pq4", 0)) if order == "ref" else (
        log.get("pq5", 0) + log.get("pq6", 0))
    return {
        "case": name,
        "order": order,
        "gate": gate,
        "current": 1.0 if m.group(1) == "1A" else 2.0,
        "temp": int(m.group(2).rstrip("C")),
        "Ibatt": log.get("ibatt", 0.0),
        "Vload": log.get("vload", 0.0),
        "Vusb": log.get("vusb", 0.0),
        "Vmid": log.get("vmid", 0.0),
        "PQ1": log.get("pq1", 0.0),
        "Ppair": pair,
        "Ptotal": log.get("pq1", 0.0) + pair,
        "Pload": log.get("pload", 0.0),
        "Pbatt": log.get("pbatt", 0.0),
        "Vgs_a": log.get("vgs3", log.get("vgs5", 0.0)),
        "Vgs_b": log.get("vgs4", log.get("vgs6", 0.0)),
    }


def main() -> None:
    seq = []
    for p in sorted(CASES.glob("seq_*.log")):
        seq.append(seq_row(p.stem, parse_log(p), p.with_suffix(".raw")))
    bnd = []
    for p in sorted(CASES.glob("bnd_*.log")):
        bnd.append(seq_row(p.stem, parse_log(p), p.with_suffix(".raw")))
    order = [order_row(p.stem, parse_log(p)) for p in sorted(CASES.glob("order_*.log"))]

    # ---------------------------------------------------------------- CSV
    def write_csv(path: Path, rows: list[dict]):
        keys = list(rows[0].keys())
        with path.open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=keys)
            w.writeheader()
            for r in rows:
                w.writerow({k: (f"{v:.6g}" if isinstance(v, float) else v) for k, v in r.items()})

    write_csv(RES / "05C_update_benchmark.csv", seq + bnd)
    write_csv(RES / "05C_update_order.csv", order)

    data = {"seq": seq, "bnd": bnd, "order": order}
    (RES / "05C_update_summary.json").write_text(json.dumps(data, indent=2), encoding="utf-8")

    # ------------------------------------------------------------ markdown
    lines = ["# 05C update - benchmark tables", ""]
    lines.append("## Full sequence, fixed sinks (one channel loaded at a time)")
    lines.append("")
    lines.append("| case | 31 ms Vload | Ibatt | PMOS Q1+pair | P_cell | eff cell | 56 ms Vload | D1 | P_USB 5 V | eff USB |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for r in seq:
        lines.append(
            f"| {r['case']} | {r['Vload_31']:.3f} V | {r['Ibatt_31']:.3f} A | "
            f"{r['pmos_31']*1e3:.1f} mW | {r['Pcell_31']:.2f} W | "
            f"{r['eff_cell_31']*100:.1f} % | {r['Vload_56']:.3f} V | {r['PD1_56']*1e3:.0f} mW | "
            f"{r['Pusb5_56']:.2f} W | {r['eff_usb5_56']*100:.1f} % |")
    lines.append("")
    lines.append("## Isolated PMOS order comparison")
    lines.append("")
    lines.append("| case | order | gate | I | T | Vload | Vusb | Q1 | pair | total | Vgs pair |")
    lines.append("|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for r in order:
        lines.append(
            f"| {r['case']} | {r['order']} | {r['gate']} | {r['current']:.0f} A | {r['temp']} C | "
            f"{r['Vload']:.3f} V | {r['Vusb']:.3f} V | {r['PQ1']*1e3:.1f} mW | "
            f"{r['Ppair']*1e3:.1f} mW | {r['Ptotal']*1e3:.1f} mW | "
            f"{r['Vgs_a']:.2f} / {r['Vgs_b']:.2f} V |")
    lines.append("")
    lines.append("## Boundary sensitivity")
    lines.append("")
    lines.append("| case | battery R/L | cable R/L | Vload batt | PMOS batt | P_cell | eff cell | Vload USB | D1 | P_USB 5 V | eff USB |")
    lines.append("|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for r in bnd:
        name = r["case"]
        if "batt_low" in name:
            bl = "50 mOhm / 100 nH"
        elif "batt_high" in name:
            bl = "150 mOhm / 300 nH"
        else:
            bl = "100 mOhm / 100 nH"
        if "cable_low" in name:
            cl = "150 mOhm / 0.5 uH"
        elif "cable_high" in name:
            cl = "450 mOhm / 1.5 uH"
        else:
            cl = "300 mOhm / 1 uH"
        lines.append(
            f"| {name} | {bl} | {cl} | {r['Vload_31']:.3f} V | {r['pmos_31']*1e3:.0f} mW | "
            f"{r['Pcell_31']:.2f} W | {r['eff_cell_31']*100:.1f} % | {r['Vload_56']:.3f} V | "
            f"{r['PD1_56']*1e3:.0f} mW | {r['Pusb5_56']:.2f} W | {r['eff_usb5_56']*100:.1f} % |")
    (RES / "05C_update_summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print("\n".join(lines))
    print("wrote", RES / "05C_update_summary.json")


if __name__ == "__main__":
    main()
