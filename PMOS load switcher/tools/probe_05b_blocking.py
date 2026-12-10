"""Does 05B still block the battery when USB is present?

05D  Q3 D=Q1S  S=MID1   body diode  MID1 -> Q1S   (blocks battery -> load)
     Q4 D=Load S=MID1   body diode  MID1 -> Load

05B  Q3 D=MID1 S=Q1S    body diode  Q1S -> MID1   (conducts battery -> load)
     Q4 D=Load S=MID1   body diode  MID1 -> Load

So in 05B both body diodes point the same way along the series path. The pair can
only block while the battery-to-load differential is smaller than two diode drops.
At the normal 2 A / 50 °C operating point that differential is 0.27 V, so nothing
shows. Raise the load until the USB rail sags below the cell and the diodes should
take over in 05B but not in 05D.

This runs both decks at increasing load with USB present and reports the battery
current while the pair is off.
"""
from __future__ import annotations

import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / "report"
SIM = WORK / "sim"
MODELS = SIM / "models"
OUT = WORK / "cases"
LT = Path.home() / "AppData/Local/Programs/ADI/LTspice/LTspice.exe"

NETS = {"05D": SIM / "05D_overheating_performance_degradation.net", "05B": SIM / "05B.net"}
LOADS = (2.0, 3.0, 4.0, 5.0, 6.0)
TEMP = 50

SAVE = ("V(load) V(vusb) V(q1s) V(mid1) V(v_batt) V(p001) V(n002) "
        "I(v1) I(v2) I(b1) I(d1) Id(Q1) Id(Q2) Id(Q3) Id(Q4)")
EXTRA = [".meas tran Iv2_56 FIND -I(V2) AT=56m"]


def case(net: Path, iload: float) -> str:
    txt = net.read_text(encoding="cp1252")
    for lib in ("AO3401A", "SS34", "BC558", "2N7002"):
        txt = txt.replace(f".lib models\\{lib}.lib", f".lib {MODELS / (lib + '.lib')}")
    txt = txt.replace("220µ", "220u").replace("1µ", "1u")
    txt = txt.replace(".temp 25", f".temp {TEMP}")
    txt = txt.replace(".param R1=1k", ".param R1=470")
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
        if log.exists() and "vload_56" in log.read_text(encoding="utf-8", errors="replace"):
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
    print(f"USB present, pair off, {TEMP} °C — battery current at 56 ms\n")
    print(f"{'load':>6} | {'05D Ibatt':>10} {'05D Vload':>10} {'05D Vq1s':>9} | "
          f"{'05B Ibatt':>10} {'05B Vload':>10} {'05B Vq1s':>9}")
    for il in LOADS:
        d = run(f"block_05D_{il:g}A", case(NETS["05D"], il))
        b = run(f"block_05B_{il:g}A", case(NETS["05B"], il))
        print(f"{il:>5.0f}A | {d['ibatt_56']*1e3:>9.3f}m {d['vload_56']:>10.4f} "
              f"{d['vq1s_31']:>9.4f} | {b['ibatt_56']*1e3:>9.3f}m {b['vload_56']:>10.4f} "
              f"{b['vq1s_31']:>9.4f}")
    print("\n(a positive 05B current that grows with load = body diodes conducting "
          "battery -> load)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
