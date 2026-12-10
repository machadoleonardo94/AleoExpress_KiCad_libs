"""Generate the shipped gate-bleed family for the combined report.

The hardware decision is **R13 = 470 R** — a one-cent part that keeps the leakage-
versus-bias fight in the circuit's favour. Two cheaper-per-part options were
measured and rejected (see tools/gen_05_bleed_matrix.py):

    bleed   nominal Tj@50C   at 5x leakage Tj@50C
     470 R      87.3 C           138.9 C  (hot, still conducting)
     733 R      89.9 C           318.2 C  (collapses)
    1100 R      94.7 C           370.3 C  (collapses)

Output:
    report/data/05_combined_shipped.json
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
RES = WORK / "data" / "05_combined_shipped.json"
LT = Path.home() / "AppData/Local/Programs/ADI/LTspice/LTspice.exe"

TEMPS = (0, 10, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 85)
R_SHIPPED = 470
CORNERS_1A = (25, 50)          # for the four-corner efficiency matrix
CONTROL = (50, 1100)           # 1.1 kR control, validates against 05D artefacts

SAVE = ("V(load) V(vusb) V(q1s) V(mid1) V(v_batt) V(p001) V(n002) "
        "I(v1) I(v2) I(b1) I(d1) Id(Q1) Id(Q2) Id(Q3) Id(Q4)")


def case(temp: int, r1: int, iload: float = 2.0) -> str:
    txt = NET.read_text(encoding="cp1252")
    for lib in ("AO3401A", "SS34", "BC558", "2N7002"):
        txt = txt.replace(f".lib models\\{lib}.lib", f".lib {MODELS / (lib + '.lib')}")
    txt = txt.replace("220µ", "220u").replace("1µ", "1u")
    txt = txt.replace(".temp 25", f".temp {temp}")
    txt = txt.replace(".param R1=1k", f".param R1={r1}")
    txt = txt.replace(".param Iload=2", f".param Iload={iload:g}")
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


def row(temp: int, r1: int, m: dict[str, float], iload: float) -> dict:
    p_q4, p_q3, p_q1 = m["pq4_31"], m["pq3_31"], m["pq1_31"]
    pout = m["vload_31"] * m["iload_31"]
    pcell = 4.2 * m["ibatt_31"]
    return {
        "T": temp, "R1": r1, "Iload": iload,
        "Vload": m["vload_31"], "Vusb": m["vusb_31"], "Vgs": m["vgs_31"],
        "Vq1s": m["vq1s_31"], "Vmid": m["vmid_31"], "Ibatt": m["ibatt_31"],
        "Q1": p_q1, "Q3": p_q3, "Q4": p_q4, "pair": p_q3 + p_q4,
        "Ptot": p_q1 + p_q3 + p_q4,
        "Pout": pout, "Pcell": pcell, "eff": pout / pcell,
        "TjQ4": temp + 125.0 * p_q4, "TjQ1": temp + 125.0 * p_q1,
        "Pr1_usb": 4.295 ** 2 / r1,
    }


def crossing(rows: list[dict], limit: float) -> float | None:
    pts = sorted((r["TjQ4"], r["T"]) for r in rows)
    for (y0, t0), (y1, t1) in zip(pts, pts[1:]):
        if (y0 - limit) * (y1 - limit) <= 0 and y1 != y0:
            return t0 + (limit - y0) * (t1 - t0) / (y1 - y0)
    return None


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    if not NET.exists():
        raise RuntimeError(f"{NET} missing — stage report/sim first.")

    fam: list[dict] = []
    for t in TEMPS:
        fam.append(row(t, R_SHIPPED, run(f"shipped_{t}C", case(t, R_SHIPPED)), 2.0))
        print(f"ran shipped_{t}C")

    corners = [row(t, R_SHIPPED, run(f"shipped_1A_{t}C", case(t, R_SHIPPED, 1.0)), 1.0)
               for t in CORNERS_1A]
    for c in corners:
        print(f"ran 1 A / {c['T']} °C")

    ctl = row(*CONTROL, run("ctl_1100_50C", case(*CONTROL)), 2.0)
    print("ran control")

    data = {
        "note": "Shipped gate bleed R13 = 470 R (one-cent part).",
        "R1": R_SHIPPED, "family": "shipped", "rows": fam,
        "corners_1A": corners, "control": ctl,
        "crossings": {str(k): crossing(fam, k) for k in (150.0, 125.0, 100.0)},
    }
    RES.write_text(json.dumps(data, indent=2), encoding="utf-8")

    print(f"\n{'T':>4} {'Vload':>8} {'Vusb':>7} {'Vgs':>8} {'Q1':>7} {'pair':>7} "
          f"{'Q4':>7} {'Tj4':>7} {'eff%':>6}")
    for r in fam:
        print(f"{r['T']:>4} {r['Vload']:>8.4f} {r['Vusb']:>7.4f} {r['Vgs']:>8.3f} "
              f"{r['Q1']*1e3:>7.1f} {r['pair']*1e3:>7.1f} {r['Q4']*1e3:>7.1f} "
              f"{r['TjQ4']:>7.1f} {r['eff']*100:>6.2f}")
    print(f"\ncontrol 1.1 kR @ 50 C: Q4 {ctl['Q4']*1e3:.2f} mW  Tj {ctl['TjQ4']:.2f} C")
    print("crossings (470 R):", {k: round(v, 2) for k, v in data["crossings"].items() if v})
    print(f"wrote {RES}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
