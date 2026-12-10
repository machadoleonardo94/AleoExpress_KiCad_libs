"""Measure circuit 05B from its own schematic: Q3/Q4 swapped to common drain.

05B's .asc is a clone of 05D with the pair re-wired so that the mid node carries the
two drains instead of the two sources:

    05D  Q3  D=Q1S  G=VUSB  S=MID1      common source  (the PCB arrangement)
    05B  Q3  D=MID1 G=VUSB  S=Load
          Q4  D=MID1 G=VUSB  S=Q1S      common drain   (reversed)

Everything else — Q1/Q2, R13, D1, C11, the 100 mΩ cell, the 300 mΩ cable, the
50–60 ms USB window — is identical, so the two runs are directly comparable.

The battery-path loss is measured at 31 ms (USB absent). The reverse-blocking test
is the 56 ms point: with USB plugged the pair must be off, so the battery current
should be ~0. A body diode that conducts battery -> load would show there.

Output: report/data/05_combined_05b.json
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
NET = SIM / "05B.net"
OUT = WORK / "cases"
RES = WORK / "data" / "05_combined_05b.json"
LT = Path.home() / "AppData/Local/Programs/ADI/LTspice/LTspice.exe"

R = 470
TEMPS = (0, 10, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 85)
CORNERS_1A = (25, 50)

SAVE = ("V(load) V(vusb) V(q1s) V(mid1) V(v_batt) V(p001) V(n002) "
        "I(v1) I(v2) I(b1) I(d1) Id(Q1) Id(Q2) Id(Q3) Id(Q4)")

EXTRA = [".meas tran Iv2_56 FIND -I(V2) AT=56m"]


def case(temp: int, iload: float = 2.0) -> str:
    txt = NET.read_text(encoding="cp1252")
    for lib in ("AO3401A", "SS34", "BC558", "2N7002"):
        txt = txt.replace(f".lib models\\{lib}.lib", f".lib {MODELS / (lib + '.lib')}")
    txt = txt.replace("220µ", "220u").replace("1µ", "1u")
    txt = txt.replace(".temp 25", f".temp {temp}")
    txt = txt.replace(".param R1=1k", f".param R1={R}")
    txt = txt.replace(".param Iload=2", f".param Iload={iload:g}")
    txt = txt.replace("I=IloadUV(V(Load))*loaden1(time)", "I=Iload*loaden1(time)")
    txt = txt.replace(".backanno", "\n".join(EXTRA) + f"\n.save {SAVE}\n.backanno")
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
        raise RuntimeError(f"{NET} missing — netlist 05B.asc into report/sim first.")
    OUT.mkdir(parents=True, exist_ok=True)

    rows = []
    for t in TEMPS + tuple((),):
        m = run(f"05B_{t}C", case(t))
        # total pair loss = drop across the pair x load current (wiring-agnostic)
        pair = (m["vq1s_31"] - m["vload_31"]) * m["iload_31"]
        rows.append({
            "T": t, "Iload": 2.0,
            "Vload": m["vload_31"], "Vusb": m["vusb_31"], "Vgs": m["vgs_31"],
            "Vmid": m["vmid_31"], "Ibatt": m["ibatt_31"],
            "Q1": m["pq1_31"], "pair": pair,
            "TjQ4": t + 125.0 * m["pq4_31"],
            # 56 ms: USB present, the pair must be off
            "Ibatt_56": m["ibatt_56"], "Vload_56": m["vload_56"],
            "Pd1_56": m["pd1_56"],
        })
        print(f"ran 05B {t}C  pair={pair*1e3:.1f} mW  Ibatt@56ms={m['ibatt_56']*1e3:+.3f} mA")

    corners = []
    for t in CORNERS_1A:
        m = run(f"05B_1A_{t}C", case(t, 1.0))
        corners.append({
            "T": t, "Iload": 1.0,
            "pair": (m["vq1s_31"] - m["vload_31"]) * m["iload_31"],
            "Vload": m["vload_31"], "Ibatt_56": m["ibatt_56"],
        })
        print(f"ran 05B 1 A {t}C")

    RES.write_text(json.dumps({"bleed": R, "rows": rows, "corners_1A": corners},
                              indent=2), encoding="utf-8")
    print(f"\nwrote {RES}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
