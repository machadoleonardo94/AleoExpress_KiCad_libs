"""Analyse the 05F load x temperature matrix.

Reads the LTspice ``.log`` measurement dumps from ``cases/`` and writes:

* results/05F_matrix.csv   - one row per (load, temperature) point
* results/05F_summary.json - rows, boundaries, headline numbers
* results/05F_summary.md   - compact tables for review

First-order junction temperatures use the 05D/05C convention:

    Tj = Tamb + RthJA * P

RthJA = 125 C/W for the AO3401A SOT-23 (1 in^2, 2 oz Cu) and 45 C/W for the
SS34 in D_SMC.  The sweep itself simulates the device at the ambient
temperature; Tj is a projection that ignores self-heating feedback, so it is
optimistic.

Usage:  python tools/analyze_05F.py
"""
from __future__ import annotations

import csv
import json
import math
import re
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCHEM = ROOT / "schematics" / "05F_load_and_temperatures_steps"
CASES = SCHEM / "cases"
RES = SCHEM / "results"
RES.mkdir(parents=True, exist_ok=True)

RTH_JA_FET = 125.0   # C/W, AO3401A SOT-23, 1 in2 2 oz Cu
RTH_JA_SMC = 45.0    # C/W, SS34 in D_SMC
VBATT = 4.2
VRAIL_MIN = 2.7      # the deck's own load-UV floor

TEMPS = (25, 40, 50, 75, 85, 95)
LOADS = tuple(i / 10 for i in range(5, 31))   # 0.5 .. 3.0 A


def parse_log(path: Path) -> dict[str, float]:
    out: dict[str, float] = {}
    txt = path.read_text(encoding="utf-8", errors="replace")
    for line in txt.splitlines():
        m = re.match(
            r"^([a-z0-9_]+):.*?=\s*([-+0-9.eE]+)\s+(?:at|from)\b", line, re.I)
        if not m:
            continue
        try:
            val = float(m.group(2))
        except ValueError:
            continue
        if math.isfinite(val):
            out[m.group(1).lower()] = val
    return out


def num(d: dict, key: str, default: float = math.nan) -> float:
    return d.get(key.lower(), default)


def row_for(path: Path) -> dict:
    m = re.match(r"05F_(\d+)mA_(\d+)C$", path.stem)
    if not m:
        raise ValueError(f"unexpected case name {path.stem}")
    load_ma, temp = int(m.group(1)), int(m.group(2))
    d = parse_log(path)
    r: dict[str, float | int | str] = {
        "case": path.stem,
        "T": temp,
        "I": load_ma / 1000.0,
        "I_mA": load_ma,
    }
    for src, dst in (
        ("vload_31", "Vload"), ("vusb_31", "Vusb"), ("vgs_31", "Vgs"),
        ("vq1s_31", "Vq1s"), ("vmid_31", "Vmid"), ("vbatt_31", "Vbatt"),
        ("ibatt_31", "Ibatt"), ("iload_31", "Iload31"),
        ("pq1_31", "Q1"), ("pq2_31", "Q2"), ("pq3_31", "Q3"),
        ("pq4_31", "Q4"), ("pd1_31", "D1rev"),
        ("vload_56", "Vload56"), ("vusb_56", "Vusb56"),
        ("ibatt_56", "Ibatt56"), ("iusb_56", "Iusb56"),
        ("iload_56", "Iload56"),
        ("vp001_56", "Vp00156"), ("pd1_56", "D1usb"),
        ("ibatt_pk_10", "surge10"), ("iusb_pk_in", "inrush50"),
    ):
        r[dst] = num(d, src)

    r["pair"] = r["Q3"] + r["Q4"]
    r["Ptot"] = r["Q1"] + r["Q2"] + r["pair"]
    r["TjQ1"] = temp + RTH_JA_FET * r["Q1"]
    r["TjQ3"] = temp + RTH_JA_FET * r["Q3"]
    r["TjQ4"] = temp + RTH_JA_FET * r["Q4"]
    r["Tjmax"] = max(r["TjQ1"], r["TjQ3"], r["TjQ4"])
    r["Pout"] = r["Vload"] * r["Iload31"]
    r["Pcell"] = VBATT * r["Ibatt"]
    r["Pcell_term"] = r["Vbatt"] * r["Ibatt"]
    r["eff_cell"] = r["Pout"] / r["Pcell"] if r["Pcell"] else math.nan
    r["eff_cell_term"] = (r["Pout"] / r["Pcell_term"]
                          if r["Pcell_term"] else math.nan)
    r["Pout56"] = r["Vload56"] * r["Iload56"]
    r["Pusb5"] = 5.0 * r["Iusb56"]
    r["eff_usb"] = (r["Pout56"] / r["Pusb5"]) if r["Pusb5"] else math.nan
    r["Pr1_batt"] = r["Vusb"] ** 2 / 1000.0
    r["TjD1"] = temp + RTH_JA_SMC * r["D1usb"]

    r["rail_ok"] = r["Vload"] >= VRAIL_MIN
    r["t100"] = r["Tjmax"] <= 100.0
    r["t125"] = r["Tjmax"] <= 125.0
    r["t150"] = r["Tjmax"] <= 150.0
    r["d1_ok"] = r["TjD1"] <= 150.0
    r["safe"] = bool(r["t100"] and r["rail_ok"] and r["d1_ok"])
    r["rated"] = bool(r["t150"] and r["rail_ok"] and r["d1_ok"])
    return r


def crossing_load(rows: list[dict], field: str, limit: float,
                  decreasing: bool = False) -> float:
    """Largest load that still meets ``field <= limit`` (or >= for Vload)."""
    pts = sorted((r["I"], r[field]) for r in rows
                 if isinstance(r[field], (int, float)) and math.isfinite(r[field]))
    if not pts:
        return math.nan
    prev = None
    for x, y in pts:
        bad = (y < limit) if decreasing else (y > limit)
        if bad:
            if prev is None:
                return 0.0
            x0, y0 = prev
            if y == y0:
                return x0
            return x0 + (limit - y0) * (x - x0) / (y - y0)
        prev = (x, y)
    return pts[-1][0]


def crossing_temp(rows: list[dict], field: str, limit: float) -> float:
    """Ambient where ``field`` reaches ``limit`` at the largest load."""
    pts = sorted((r["T"], r[field]) for r in rows
                 if isinstance(r[field], (int, float)) and math.isfinite(r[field]))
    prev = None
    for x, y in pts:
        if y > limit:
            if prev is None:
                return float("-inf")
            x0, y0 = prev
            return x0 + (limit - y0) * (x - x0) / (y - y0)
        prev = (x, y)
    return float("inf")


def fmt(v: float, nd: int = 0) -> str:
    if isinstance(v, float) and not math.isfinite(v):
        return "n/a"
    return f"{v:.{nd}f}"


def fmt_temp(v: float) -> str:
    if v == float("-inf"):
        return "< 25 C ambient"
    if v == float("inf"):
        return "> 95 C ambient"
    return f"{v:.1f} C ambient"


def main() -> None:
    logs = sorted(CASES.glob("05F_*mA_*C.log"))
    if not logs:
        raise SystemExit(f"ERROR: no case logs in {CASES}; run the matrix first.")
    rows = [row_for(p) for p in logs]
    rows.sort(key=lambda r: (r["T"], r["I"]))
    by_t = {t: sorted((r for r in rows if r["T"] == t), key=lambda r: r["I"])
            for t in TEMPS}

    fields = [
        "case", "T", "I", "I_mA", "Vload", "Vusb", "Vgs", "Vq1s", "Vmid",
        "Vbatt", "Ibatt", "Iload31", "Q1", "Q2", "Q3", "Q4", "pair", "Ptot",
        "TjQ1", "TjQ3", "TjQ4", "Tjmax", "D1rev", "Vload56", "Vusb56",
        "Ibatt56", "Iusb56", "Vp00156", "D1usb", "TjD1", "Pout", "Pcell",
        "Pcell_term", "eff_cell", "eff_cell_term", "Pout56", "Pusb5",
        "eff_usb", "Pr1_batt", "surge10", "inrush50", "rail_ok", "t100",
        "t125", "t150", "d1_ok", "safe", "rated",
    ]
    with (RES / "05F_matrix.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{v:.6g}" if isinstance(v, float) else v)
                        for k, v in r.items()})

    boundaries = {}
    for t in TEMPS:
        rs = by_t[t]
        boundaries[t] = {
            "max_load_tj100": crossing_load(rs, "Tjmax", 100.0),
            "max_load_tj125": crossing_load(rs, "Tjmax", 125.0),
            "max_load_tj150": crossing_load(rs, "Tjmax", 150.0),
            "max_load_rail": crossing_load(rs, "Vload", VRAIL_MIN,
                                           decreasing=True),
            "max_load_d1": crossing_load(rs, "TjD1", 150.0),
        }
        boundaries[t]["max_load_safe"] = min(
            boundaries[t]["max_load_tj100"],
            boundaries[t]["max_load_rail"],
            boundaries[t]["max_load_d1"],
        )
        boundaries[t]["max_load_rated"] = min(
            boundaries[t]["max_load_tj150"],
            boundaries[t]["max_load_rail"],
            boundaries[t]["max_load_d1"],
        )

    at_3a = [r for r in rows if r["I"] == 3.0]
    fixed_load = {
        "3A_Tj100": crossing_temp(at_3a, "Tjmax", 100.0),
        "3A_Tj125": crossing_temp(at_3a, "Tjmax", 125.0),
        "3A_Tj150": crossing_temp(at_3a, "Tjmax", 150.0),
    }

    # Selected-load matrices for the markdown report.
    selected = (0.5, 1.0, 1.5, 2.0, 2.5, 3.0)

    def grid(field: str, scale: float = 1.0, nd: int = 1) -> list[list[str]]:
        out = []
        for i in selected:
            row = []
            for t in TEMPS:
                r = next(x for x in by_t[t] if abs(x["I"] - i) < 1e-9)
                v = r[field] * scale
                row.append(fmt(v, nd))
            out.append(row)
        return out

    def md_table(title: str, field: str, scale: float = 1.0, nd: int = 1,
                 unit: str = "") -> list[str]:
        L = [f"## {title}", "",
             "| load | " + " | ".join(f"{t} C" for t in TEMPS) + " |",
             "|---:|" + "---:|" * len(TEMPS)]
        for i, cells in zip(selected, grid(field, scale, nd)):
            L.append(f"| {i:.1f} A | " + " | ".join(cells) + " |")
        if unit:
            L.append("")
            L.append(f"Values in {unit}.")
        L.append("")
        return L

    L = ["# 05F load x temperature matrix", "",
         "156 transient points: 0.5-3.0 A in 100 mA steps x "
         "25, 40, 50, 75, 85, 95 C.", "",
         "First-order Tj = Tamb + 125 C/W * P(FET), D1 = 45 C/W (SMC). "
         "Fixed current sink; rail floor 2.7 V.  Self-heating feedback is "
         "not included, so Tj is optimistic.", ""]
    L += md_table("Q4 junction temperature vs load and ambient", "TjQ4",
                  nd=0, unit="degrees C")
    L += md_table("Battery-path efficiency (4.2 V cell)", "eff_cell",
                  scale=100.0, nd=1, unit="percent")
    L += md_table("Load voltage at 31 ms", "Vload", nd=2, unit="volts")
    L += md_table("D1 (SS34) junction temperature on USB", "TjD1",
                  nd=0, unit="degrees C")

    L += ["## Maximum load that stays inside each limit", "",
          "| ambient | Tj<=100 C | Tj<=125 C | Tj<=150 C | Vload>=2.7 V | "
          "D1 Tj<=150 C | safe | rated |",
          "|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for t in TEMPS:
        b = boundaries[t]
        L.append(
            f"| {t} C | {fmt(b['max_load_tj100'], 2)} A | "
            f"{fmt(b['max_load_tj125'], 2)} A | {fmt(b['max_load_tj150'], 2)} A | "
            f"{fmt(b['max_load_rail'], 2)} A | {fmt(b['max_load_d1'], 2)} A | "
            f"{fmt(b['max_load_safe'], 2)} A | {fmt(b['max_load_rated'], 2)} A |")
    L += ["", "`safe` = Tj<=100 C and Vload>=2.7 V and D1 Tj<=150 C; "
          "`rated` uses the 150 C FET limit instead. "
          "Loads above 3.0 A are outside the sweep.", ""]
    L += ["## 3 A ambient crossings", "",
          f"- Tj(max) = 100 C at {fmt_temp(fixed_load['3A_Tj100'])}",
          f"- Tj(max) = 125 C at {fmt_temp(fixed_load['3A_Tj125'])}",
          f"- Tj(max) = 150 C at {fmt_temp(fixed_load['3A_Tj150'])}",
          ""]

    # A compact heat table with symbols: + safe, ~ rated, x fail.
    L += ["## Pass map", "",
          "`+` safe (Tj<=100 C, Vload>=2.7 V, D1<=150 C); "
          "`~` rated only (Tj<=150 C); `x` outside rating or rail collapsed.",
          "",
          "| load | " + " | ".join(f"{t} C" for t in TEMPS) + " |",
          "|---:|" + "---:|" * len(TEMPS)]
    for i in selected:
        cells = []
        for t in TEMPS:
            r = next(x for x in by_t[t] if abs(x["I"] - i) < 1e-9)
            cells.append("+" if r["safe"] else ("~" if r["rated"] else "x"))
        L.append(f"| {i:.1f} A | " + " | ".join(cells) + " |")
    L.append("")

    (RES / "05F_summary.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    summary = {
        "meta": {
            "study": "05F load x temperature",
            "cases": len(rows),
            "loads_A": list(LOADS),
            "temps_C": list(TEMPS),
            "rth_fet_C_per_W": RTH_JA_FET,
            "rth_d1_C_per_W": RTH_JA_SMC,
            "rail_floor_V": VRAIL_MIN,
        },
        "rows": rows,
        "boundaries": boundaries,
        "fixed_load": fixed_load,
    }
    (RES / "05F_summary.json").write_text(
        json.dumps(summary, indent=2, allow_nan=True), encoding="utf-8")
    print("\n".join(L))
    print(f"wrote {RES / '05F_summary.json'}")


if __name__ == "__main__":
    main()
