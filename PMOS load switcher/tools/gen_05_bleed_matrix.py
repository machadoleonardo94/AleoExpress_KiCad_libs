"""Gate-bleed robustness matrix for the combined report.

The bleed resistor is the only knob that sets the leakage-versus-bias balance, and
the SS34 reverse leakage it fights is the least certain parameter in the study.
This sweeps three candidate bleeds against both the nominal SS34 model and the
5x-leakage variant, so the choice is made on robustness rather than on nominal
junction temperature.

Candidates:
    470  R   a new 1-cent part
    733  R   three 2.2 kR in parallel (2200/3)
    1100 R   two 2.2 kR in parallel (the current BOM-minimal choice)

Output: report/data/05_combined_bleed.json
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
RES = WORK / "data" / "05_combined_bleed.json"
LT = Path.home() / "AppData/Local/Programs/ADI/LTspice/LTspice.exe"

BLEEDS = (470, 733, 1100)
TEMPS = (25, 40, 50, 55, 60, 65, 70, 85)

SAVE = ("V(load) V(vusb) V(q1s) V(mid1) V(v_batt) V(p001) V(n002) "
        "I(v1) I(v2) I(b1) I(d1) Id(Q1) Id(Q2) Id(Q3) Id(Q4)")


def case(temp: int, r1: int, leak: bool) -> str:
    txt = NET.read_text(encoding="cp1252")
    for lib in ("AO3401A", "SS34", "BC558", "2N7002"):
        txt = txt.replace(f".lib models\\{lib}.lib", f".lib {MODELS / (lib + '.lib')}")
    if leak:
        txt = txt.replace(f".lib {MODELS / 'SS34.lib'}", f".lib {MODELS / 'SS34_leak5.lib'}")
    txt = txt.replace("220µ", "220u").replace("1µ", "1u")
    txt = txt.replace(".temp 25", f".temp {temp}")
    txt = txt.replace(".param R1=1k", f".param R1={r1}")
    txt = txt.replace("I=IloadUV(V(Load))*loaden1(time)", "I=Iload*loaden1(time)")
    txt = txt.replace(".backanno",
                      ".meas tran Vbatt31 FIND V(V_Batt) AT=31m\n"
                      f".save {SAVE}\n.backanno")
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
        m = re.match(r"^(\w+):.*?=\s*(-?[\d.]+(?:[eE][-+]?\d+)?)\s*(?:at\b|$)", line)
        if m:
            out[m.group(1)] = float(m.group(2))
    return out


def main() -> int:
    rows = []
    for leak in (False, True):
        tag = "leak5" if leak else "nom"
        for r1 in BLEEDS:
            for t in TEMPS:
                m = run(f"bleed_{tag}_{r1}_{t}C", case(t, r1, leak))
                p_q4 = m["pq4_31"]
                rows.append({
                    "R1": r1, "model": tag, "T": t,
                    "Vusb": m["vusb_31"], "Vgs": m["vgs_31"], "Vload": m["vload_31"],
                    "Q4": p_q4, "pair": m["pq3_31"] + p_q4, "Q1": m["pq1_31"],
                    "TjQ4": t + 125.0 * p_q4,
                    "Ibatt": m["ibatt_31"],
                    "Pout": m["vload_31"] * m["iload_31"],
                    "Pcell": 4.2 * m["ibatt_31"],
                    "eff": (m["vload_31"] * m["iload_31"]) / (4.2 * m["ibatt_31"]),
                    "Pr1_usb": (4.295 ** 2) / r1,
                })
            print(f"done {tag} {r1} R")

    def at(r1, tag, t, key):
        for r in rows:
            if r["R1"] == r1 and r["model"] == tag and r["T"] == t:
                return r[key]
        raise KeyError((r1, tag, t))

    def cross(r1, tag, limit=150.0):
        pts = sorted((r["TjQ4"], r["T"]) for r in rows
                     if r["R1"] == r1 and r["model"] == tag)
        for (y0, t0), (y1, t1) in zip(pts, pts[1:]):
            if (y0 - limit) * (y1 - limit) <= 0 and y1 != y0:
                return t0 + (limit - y0) * (t1 - t0) / (y1 - y0)
        return None

    print(f"\n{'bleed':>7} {'model':>6} {'Q4@50':>8} {'Tj@50':>7} {'Vusb@50':>8} "
          f"{'Q4@70':>8} {'Tj@70':>7} {'150C at':>8} {'R loss':>7}")
    for tag in ("nom", "leak5"):
        for r1 in BLEEDS:
            c = cross(r1, tag)
            print(f"{r1:>7} {tag:>6} {at(r1,tag,50,'Q4')*1e3:>7.0f}m "
                  f"{at(r1,tag,50,'TjQ4'):>6.1f}C {at(r1,tag,50,'Vusb'):>7.3f}V "
                  f"{at(r1,tag,70,'Q4')*1e3:>7.0f}m {at(r1,tag,70,'TjQ4'):>6.1f}C "
                  f"{(f'{c:.1f}' if c else '>85'):>7}C {at(r1,tag,50,'Pr1_usb')*1e3:>6.1f}m")

    RES.write_text(json.dumps({"rows": rows, "bleeds": BLEEDS}, indent=2), encoding="utf-8")
    print(f"\nwrote {RES}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
