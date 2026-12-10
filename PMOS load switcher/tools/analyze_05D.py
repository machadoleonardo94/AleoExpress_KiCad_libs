"""Analyse the 05D temperature sweep and write the tables.

Reads the LTspice ``.log`` measurement dumps plus the ``.raw`` files (for the
source-node powers) and outputs:

* results/05D_sweep.csv      - one row per case
* results/05D_summary.json   - rows, thermal crossings, selector table
* results/05D_summary.md     - human-readable tables

The first-order junction temperature used throughout is the 05C convention:

    Tj = Tamb + RthJA * P

with RthJA = 125 C/W for the AO3401A SOT-23 (1 in^2, 2 oz Cu) and
45 C/W for the SS34 in the SMC footprint.  This neglects self-heating
feedback, so it is optimistic; the sweep itself (device temp = ambient) is
the measured curve, the Tj column is a first-order projection.

Usage:  python tools/analyze_05D.py
"""
from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from read_ltraw import read_raw  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SCHEM = ROOT / "schematics" / "05D_overheating_performance_degradation"
CASES = SCHEM / "sim" / "cases"
RES = SCHEM / "results"
RES.mkdir(exist_ok=True)

RTH_JA_FET = 125.0   # C/W, AO3401A SOT-23, 1 in2 2 oz Cu
RTH_JA_SMC = 45.0    # C/W, SS34 in D_SMC
VBATT = 4.2
ILOAD = 2.0

FAMILIES = {
    "base": r"05D_(\d+)C$",
    "stiff": r"05D_stiff_(\d+)C$",
}


def parse_log(path: Path) -> dict:
    out: dict[str, float] = {}
    txt = path.read_text(encoding="utf-8", errors="replace")
    for m in re.finditer(r"^([a-z0-9_]+):.*?=([\-0-9.eE+]+) (?:at|FROM)", txt, re.M):
        out[m.group(1)] = float(m.group(2))
    return out


def at(t, v, x):
    return float(np.interp(x, t, v))


def sources(raw_path: Path) -> dict:
    _, d = read_raw(raw_path)
    t = d["time"]
    out = {}
    for tm, tag in ((0.031, "31"), (0.056, "56")):
        vb = at(t, d["V(v_batt)"], tm)
        ib = -at(t, d["I(V1)"], tm)
        p001 = at(t, d["V(p001)"], tm)
        iu = -at(t, d["I(V2)"], tm)
        out[tag] = {
            "Vbatt": vb, "Ibatt": ib,
            "Vusb": at(t, d["V(vusb)"], tm),
            "Vload": at(t, d["V(load)"], tm),
            "Vp001": p001, "Iusb": iu,
            "Pusb": p001 * iu, "Pusb5": 5.0 * iu,
        }
    return out


def case_row(name: str, fam: str, temp: int, r1: int = 1000) -> dict:
    log = parse_log(CASES / f"{name}.log")
    src = sources(CASES / f"{name}.raw") if (fam != "stiff" and (CASES / f"{name}.raw").exists()) else {}
    row = {"case": name, "family": fam, "T": temp, "R1": r1}

    if fam == "stiff":
        row.update({
            "Vload": log.get("vload", 0.0), "Vusb": 0.0, "Vgs": log.get("vgs", 0.0),
            "Vq1s": log.get("vq1s", 0.0), "Vmid": log.get("vmid", 0.0),
            "Ibatt": log.get("ibatt", 0.0), "Iload": ILOAD,
            "Q1": log.get("pq1", 0.0), "Q2": 0.0,
            "Q3": log.get("pq3", 0.0), "Q4": log.get("pq4", 0.0),
            "D1": 0.0, "D1rev": 0.0, "VusbU": np.nan,
            "VloadU": np.nan, "Iusb": 0.0, "Pusb": 0.0, "Pusb5": 0.0, "D1usb": np.nan,
        })
    else:
        s56 = src.get("56", {})
        row.update({
            "Vload": log.get("vload_31", 0.0),
            "Vusb": log.get("vusb_31", 0.0),
            "Vgs": log.get("vgs_31", 0.0),
            "Vq1s": log.get("vq1s_31", 0.0),
            "Vmid": log.get("vmid_31", 0.0),
            "Ibatt": log.get("ibatt_31", 0.0),
            "Iload": ILOAD,
            "Q1": log.get("pq1_31", 0.0),
            "Q2": log.get("pq2_31", 0.0),
            "Q3": log.get("pq3_31", 0.0),
            "Q4": log.get("pq4_31", 0.0),
            "D1": 0.0,
            "D1rev": log.get("pd1_31", 0.0),
            "VusbU": log.get("vusb_56", 0.0),
            "VloadU": log.get("vload_56", 0.0),
            "Iusb": s56.get("Iusb", 0.0),
            "Pusb": s56.get("Pusb", 0.0),
            "Pusb5": s56.get("Pusb5", 0.0),
            "D1usb": log.get("pd1_56", 0.0),
            "surge10": log.get("ibatt_pk_10", 0.0),
            "inrush50": log.get("iusb_pk_in", 0.0),
        })

    row["pair"] = row["Q3"] + row["Q4"]
    row["Ptot"] = row["Q1"] + row["Q2"] + row["pair"]
    row["TjQ4"] = temp + RTH_JA_FET * row["Q4"]
    row["TjQ3"] = temp + RTH_JA_FET * row["Q3"]
    row["Pcell"] = VBATT * row["Ibatt"]
    row["Pout"] = row["Vload"] * ILOAD
    row["eff_cell"] = row["Pout"] / row["Pcell"] if row["Pcell"] else np.nan
    row["eff_usb"] = (row["VloadU"] * ILOAD) / row["Pusb5"] if row["Pusb5"] else np.nan
    row["TjD1"] = (temp + RTH_JA_SMC * row["D1usb"]) if row["D1usb"] == row["D1usb"] else np.nan
    # R1 is the only deliberate bleed: VUSB^2 / R1 on battery, and on the USB rail.
    row["Pr1_batt"] = (row["Vusb"] ** 2 / r1) if r1 else 0.0
    row["Pr1_usb"] = ((row["VusbU"] ** 2 / r1)
                      if (r1 and row["VusbU"] == row["VusbU"]) else np.nan)
    row["Ptot_r1"] = row["Ptot"] + row["Pr1_batt"]
    row["Pusb_r1"] = (row["D1usb"] + row["Pr1_usb"]
                      if row["D1usb"] == row["D1usb"] and row["Pr1_usb"] == row["Pr1_usb"]
                      else np.nan)
    return row


def crossing(rows: list[dict], field: str, limit: float) -> float | None:
    """Linear interpolation of the ambient where field(T) = limit."""
    pts = sorted(((r["T"], r[field]) for r in rows if r[field] == r[field]), key=lambda p: p[0])
    for (t0, y0), (t1, y1) in zip(pts, pts[1:]):
        if (y0 - limit) * (y1 - limit) <= 0 and y1 != y0:
            return t0 + (limit - y0) * (t1 - t0) / (y1 - y0)
    if pts and pts[0][1] > limit:
        return float("-inf")
    return None


def main() -> None:
    raws = list(CASES.glob("05D_*.raw"))
    if not raws:
        sys.exit("ERROR: no .raw files in sim/cases; USB source powers cannot be computed.\n"
                 "       Run `python tools/gen_05D_cases.py --run` first.")
    rows: list[dict] = []
    for p in sorted(CASES.glob("05D_*.log")):
        m = re.match(r"05D_r1_(\d+)_(\d+)C$", p.stem)
        if m:
            rows.append(case_row(p.stem, "r1", int(m.group(2)), r1=int(m.group(1))))
            continue
        for fam, pat in FAMILIES.items():
            if re.search(pat, p.stem):
                temp = int(re.search(pat, p.stem).group(1))
                rows.append(case_row(p.stem, fam, temp))
                break

    order = {f: i for i, f in enumerate(list(FAMILIES) + ["r1"])}
    rows.sort(key=lambda r: (order[r["family"]], r["T"]))

    fields = ["case", "family", "T", "R1", "Vload", "Vusb", "Vgs", "Vq1s", "Vmid",
              "Ibatt", "Iload", "Q1", "Q2", "Q3", "Q4", "pair", "Ptot",
              "TjQ4", "TjQ3", "D1rev", "TjD1", "VusbU", "VloadU", "Iusb",
              "Pusb", "Pusb5", "D1usb", "Pcell", "Pout", "eff_cell",
              "eff_usb", "surge10", "inrush50", "Pr1_batt", "Pr1_usb", "Ptot_r1", "Pusb_r1"]
    with (RES / "05D_sweep.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{v:.6g}" if isinstance(v, float) else v) for k, v in r.items()})

    by_fam = {fam: [r for r in rows if r["family"] == fam] for fam in FAMILIES}
    crossings = {}
    for fam, rs in by_fam.items():
        if not rs:
            continue
        crossings[fam] = {
            "Tj150": crossing(rs, "TjQ4", 150.0),
            "Tj125": crossing(rs, "TjQ4", 125.0),
            "Tj100": crossing(rs, "TjQ4", 100.0),
        }

    # Selector comparison at 2 A (conduction only, one channel on).
    sel = []
    for name, rds, iq in (("TPS2121", 0.056, 300e-6), ("LM66200", 0.040, 1.32e-6)):
        p = ILOAD ** 2 * rds
        sel.append({"part": name, "rds_mohm": rds * 1e3, "p_cond_mW": p * 1e3,
                    "p_iq_mW": 5.0 * iq * 1e3, "p_total_mW": (p + 5 * iq) * 1e3,
                    "imax_A": 4.5 if name == "TPS2121" else 2.5,
                    "vin_max_V": 22 if name == "TPS2121" else 5.5})

    summary = {"rows": rows, "crossings": crossings, "selectors": sel}
    (RES / "05D_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    # ------------------------------------------------------------ markdown
    L = ["# 05D temperature sweep - 2 A, single channel", ""]
    L.append("First-order Tj = Tamb + 125 C/W * P(Q4) (AO3401A); D1 = 45 C/W (SMC).")
    L.append("")
    L.append("| T | Vload | Vusb | Vgs | Q1 | Q3 | Q4 | pair | Tj(Q4) | eff batt | D1 USB | Tj(D1) | eff USB |")
    L.append("|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for r in by_fam["base"]:
        L.append(
            f"| {r['T']} C | {r['Vload']:.3f} V | {r['Vusb']:.3f} V | {r['Vgs']:.2f} V | "
            f"{r['Q1']*1e3:.0f} | {r['Q3']*1e3:.0f} | {r['Q4']*1e3:.0f} | {r['pair']*1e3:.0f} | "
            f"{r['TjQ4']:.0f} C | {r['eff_cell']*100:.1f} % | {r['D1usb']*1e3:.0f} mW | "
            f"{r['TjD1']:.0f} C | {r['eff_usb']*100:.1f} % |")
    L.append("")
    L.append("## Thermal crossings (ambient where Tj(Q4) reaches the limit)")
    L.append("")
    L.append("| family | 150 C | 125 C | 100 C |")
    L.append("|---|---:|---:|---:|")
    for fam, c in crossings.items():
        def fmt(x):
            if x is None:
                return "n/a"
            if x == float("-inf"):
                return "< first point"
            return f"{x:.1f} C"
        L.append(f"| {fam} | {fmt(c['Tj150'])} | {fmt(c['Tj125'])} | {fmt(c['Tj100'])} |")
    L.append("")
    L.append("## Load-selector comparison at 2 A")
    L.append("")
    L.append("| part | RDS(on) | conduction | Iq | total | Imax | Vin max |")
    L.append("|---|---:|---:|---:|---:|---:|---:|")
    for s in sel:
        L.append(f"| {s['part']} | {s['rds_mohm']:.0f} mOhm | {s['p_cond_mW']:.0f} mW | "
                 f"{s['p_iq_mW']:.2f} mW | {s['p_total_mW']:.0f} mW | {s['imax_A']} A | {s['vin_max_V']} V |")
    (RES / "05D_summary.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    print("wrote", RES / "05D_summary.json")


if __name__ == "__main__":
    main()
