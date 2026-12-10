"""Is the assembled board (XR5P04) safe? Every earlier number used the AO3401A model.

The BOM part for Q1/Q3/Q4 is LCSC C42456992 = XNRUSEMI XR5P04. AO3401A is the
*future* part. The two differ mainly in threshold:

    AO3401A   Vto = -0.9 V   Kp = 16.8   Rd+Rs = 43.5 mOhm
    XR5P04    Vto = -1.6 V   Kp = 15.0   Rd+Rs = 39.0 mOhm     (typ)
    XR5P04_WC Vto = -2.5 V   Kp = 13.0   Rd+Rs = 58.0 mOhm     (datasheet max)

That matters here more than elsewhere, because the pair's drive collapses with
temperature: at 2 A / 50 °C the gate node sits at 0.62 V against a 3.73 V source,
so |VGS| is only 3.11 V. Subtract a 1.6 V threshold and the overdrive is 1.5 V;
subtract 2.5 V and it is 0.6 V.

Runs the 05D deck at the shipped 470 R bleed with each model in turn.

Output: report/data/05_combined_partswap.json
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / "report"
SIM = WORK / "sim"
MODELS = SIM / "models"
NET = SIM / "05D_overheating_performance_degradation.net"
OUT = WORK / "cases"
RES = WORK / "data" / "05_combined_partswap.json"
LT = Path.home() / "AppData/Local/Programs/ADI/LTspice/LTspice.exe"

TEMPS = (0, 25, 40, 50, 55, 60, 65, 70, 85)
CURRENTS = (2.0, 1.0)

# (label, lib file, model name)
PARTS = (
    ("AO3401A",   "AO3401A.lib",    "AO3401A"),
    ("XR5P04",    "XR5P04.lib",     "XR5P04"),
    ("XR5P04_WC", "XR5P04.lib",     "XR5P04_WC"),
)

SAVE = ("V(load) V(vusb) V(q1s) V(mid1) V(v_batt) V(p001) V(n002) "
        "I(v1) I(v2) I(b1) I(d1) Id(Q1) Id(Q2) Id(Q3) Id(Q4)")


def case(temp: int, iload: float, lib: str, model: str) -> str:
    txt = NET.read_text(encoding="cp1252")
    for l in ("AO3401A", "SS34", "BC558", "2N7002"):
        txt = txt.replace(f".lib models\\{l}.lib", f".lib {MODELS / (l + '.lib')}")
    if lib != "AO3401A.lib":
        # swap the transistor library and the model name on every M line
        txt = txt.replace(f".lib {MODELS / 'AO3401A.lib'}", f".lib {MODELS / lib}")
        txt = re.sub(r"^(\s*M[^\n]*?)\s+AO3401A\b", rf"\1 {model}", txt, flags=re.MULTILINE)
    txt = txt.replace("220µ", "220u").replace("1µ", "1u")
    txt = txt.replace(".temp 25", f".temp {temp}")
    txt = txt.replace(".param R1=1k", ".param R1=470")
    txt = txt.replace(".param Iload=2", f".param Iload={iload:g}")
    txt = txt.replace("I=IloadUV(V(Load))*loaden1(time)", "I=Iload*loaden1(time)")
    txt = txt.replace(".backanno", f".save {SAVE}\n.backanno")
    return txt


def run(name: str, text: str) -> dict[str, float]:
    cir = OUT / f"{name}.cir"
    cir.write_text(text, encoding="cp1252")
    log = OUT / f"{name}.log"
    if log.exists():
        log.unlink()
    for _ in range(4):
        subprocess.run([str(LT), "-b", cir.name], cwd=OUT, check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if log.exists() and "pq4_31" in log.read_text(encoding="utf-8", errors="replace"):
            break
        time.sleep(1.0)
    else:
        raise RuntimeError(f"{name}: no valid log")
    body = log.read_text(encoding="utf-8", errors="replace")
    out: dict[str, float] = {}
    for line in body.splitlines():
        m = re.match(r"^(\w+):.*?=\s*(-?[\d.]+(?:[eE][-+]?\d+)?)\s*(?:at\b|from\b|$)",
                     line, re.IGNORECASE)
        if m:
            out[m.group(1)] = float(m.group(2))
    return out


def main() -> int:
    if not NET.exists():
        raise RuntimeError(f"{NET} missing — stage report/sim first.")
    OUT.mkdir(parents=True, exist_ok=True)

    data = {}
    for label, lib, model in PARTS:
        rows = []
        for il in CURRENTS:
            for t in TEMPS:
                m = run(f"swap_{label}_{il:g}A_{t}C", case(t, il, lib, model))
                pair = (m["vq1s_31"] - m["vload_31"]) * m["iload_31"]
                rows.append({
                    "T": t, "Iload": il, "Vload": m["vload_31"], "Vusb": m["vusb_31"],
                    "Vgs": m["vgs_31"], "Q1": m["pq1_31"], "Q4": m["pq4_31"],
                    "pair": pair, "Ptot": m["pq1_31"] + pair,
                    "Pout": m["vload_31"] * m["iload_31"],
                    "Pcell": 4.2 * m["ibatt_31"],
                    "TjQ4": t + 125.0 * m["pq4_31"],
                })
        data[label] = {"rows": rows}
        print(f"ran {label}")

    RES.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def cross(rows, lim):
        pts = sorted((r["TjQ4"], r["T"]) for r in rows)
        for (y0, t0), (y1, t1) in zip(pts, pts[1:]):
            if (y0 - lim) * (y1 - lim) <= 0 and y1 != y0:
                return t0 + (lim - y0) * (t1 - t0) / (y1 - y0)
        return None

    for il in CURRENTS:
        print(f"\n{il:g} A, 470 R bleed — Q4 junction")
        print(f"{'T':>4} | " + " ".join(f"{l.split('_')[0]:>10}" for l, _, _ in PARTS))
        for t in TEMPS:
            vals = [next(r for r in data[l]["rows"] if r["T"] == t and r["Iload"] == il)["TjQ4"]
                    for l, _, _ in PARTS]
            print(f"{t:>4} | " + " ".join(f"{v:>9.1f}C" for v in vals))
        print("     crossings: " + "  ".join(
            f"{l.split('_')[0]} 100C/125C/150C = "
            + "/".join(f"{cross([r for r in data[l]['rows'] if r['Iload'] == il], f) or float('nan'):.1f}"
                       for f in (100.0, 125.0, 150.0))
            for l, _, _ in PARTS))
    print(f"\nwrote {RES}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
