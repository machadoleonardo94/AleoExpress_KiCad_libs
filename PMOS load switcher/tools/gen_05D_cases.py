"""Generate the 05D overheating / performance-degradation cases.

05D is the single-channel power path:

    battery -> Q1 -> Q3/Q4 (common source) -> Load,  USB -> D1 -> Load

There is **one** SS34 (D1) and **no R13**.  R1 is the only gate bleed, default
**1 kΩ**, so D1's reverse leakage has a free hand: more temperature -> more
leakage -> higher V(VUSB) -> less |VGS| -> more Q4 loss.

Families:

* ``05D_T*C``       the 05D build, 2 A fixed sink, 0-85 °C.  Battery path at
                   31 ms, USB/D1 path at 56 ms.  Fixed sink so the 85 °C
                   collapse is measured instead of hidden by the interactive
                   .asc's 2.7 V foldback.
* ``05D_stiff_T*C`` battery only, Q3/Q4 gates held at 0 V by an ideal source
                   (VGS = -V(Q1S)).  Diagnostic reference, not a 05D build:
                   it separates temperature-only loss from the leakage bias.
* ``05D_r1_<ohms>_<T>C``  R1 from 470 Ω to 4.7 kΩ at 25-85 °C.  The 1 kΩ point
                   is the default; 2.2 kΩ is the original value for comparison.

Run:  python tools/gen_05D_cases.py
      python tools/gen_05D_cases.py --run     # ... and execute LTspice
"""
from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCHEM = ROOT / "schematics" / "05D_overheating_performance_degradation"
NET = SCHEM / "05D_overheating_performance_degradation.net"
MODELS = SCHEM / "models"
OUT = SCHEM / "sim" / "cases"

TEMPS = (0, 10, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 85)
STIFF_TEMPS = (25, 50, 65, 85)
R1_VALUES = (470, 1000, 1500, 2200, 3300, 4700)
R1_TEMPS = (25, 40, 45, 50, 55, 60, 65, 70, 85)

# Nodes needed for the plots; .meas still sees every device.
SAVE = ("V(load) V(vusb) V(q1s) V(mid1) V(v_batt) V(p001) V(n002) "
        "I(v1) I(v2) I(b1) I(d1) Id(Q1) Id(Q2) Id(Q3) Id(Q4)")


def libs() -> str:
    return "\n".join(
        f".lib {MODELS / (n + '.lib')}" for n in ("AO3401A", "SS34", "BC558", "2N7002")
    )


def seq_case(temp: int, r1: str = "1k") -> str:
    txt = NET.read_text(encoding="cp1252")
    for lib in ("AO3401A", "SS34", "BC558", "2N7002"):
        txt = txt.replace(f".lib models\\{lib}.lib", f".lib {MODELS / (lib + '.lib')}")
    txt = txt.replace("220µ", "220u").replace("1µ", "1u")
    txt = txt.replace(".temp 25", f".temp {temp}")
    txt = txt.replace(".param R1=1k", f".param R1={r1}")
    txt = txt.replace("I=IloadUV(V(Load))*loaden1(time)", "I=Iload*loaden1(time)")
    txt = txt.replace(
        "* 05D overheating study: one channel, one SS34 (D1), no R13. 0-85 C sweep.",
        f"* 05D thermal case: 2 A, T = {temp} C, R1 = {r1}, fixed sink.",
    )
    txt = txt.replace(".backanno", f".save {SAVE}\n.backanno")
    return txt


def stiff_case(temp: int, iload: float = 2.0) -> str:
    meas = [
        ".meas tran Ibatt FIND -I(V1) AT=60m",
        ".meas tran Vbatt FIND V(V_Batt) AT=60m",
        ".meas tran Vload FIND V(LOAD) AT=60m",
        ".meas tran Vq1s FIND V(Q1S) AT=60m",
        ".meas tran Vmid FIND V(MID1) AT=60m",
        ".meas tran Vgate FIND V(VUSB) AT=60m",
        ".meas tran Vgs FIND V(VUSB)-V(MID1) AT=60m",
        ".meas tran Pq1 FIND (V(Q1S)-V(V_Batt))*Id(MQ1) AT=60m",
        ".meas tran Pq3 FIND (V(Q1S)-V(MID1))*Id(MQ3) AT=60m",
        ".meas tran Pq4 FIND (V(LOAD)-V(MID1))*Id(MQ4) AT=60m",
        ".meas tran Pload FIND V(LOAD)*I(B1) AT=60m",
        ".meas tran Pbatt FIND V(V_Batt)*(-I(V1)) AT=60m",
        ".meas tran Pd1 FIND (V(LOAD)-0)*I(D1) AT=60m",
    ]
    return f"""* 05D stiff-gate diagnostic: battery only, 2 A, T = {temp} C
* Q3/Q4 gates at 0 V (VGS = -V(Q1S)): no D1-leakage bias, temperature only.
* This is a reference, not a 05D build option.
.param Vbatt=4.2
.param Iload={iload:g}
.param Rbatt=100m
.param Lbatt=100n
.temp {temp}
.tran 0 90m 0 0.5u
.options plotwinsize=0
V1 N001 0 {{Vbatt}} Rser={{Rbatt}}
L1 N001 V_Batt {{Lbatt}} Rser=1m
MQ1 Q1S Q1G V_Batt V_Batt AO3401A
MQ2 Q1G N002 0 0 2N7002
R17 N002 0 10k
R4 Q1G V_Batt 100k
Vgpio N002 0 PWL(0 0 1m 0 1.1m 3.3 90m 3.3)
MQ3 Q1S VUSB MID1 MID1 AO3401A
MQ4 LOAD VUSB MID1 MID1 AO3401A
Vgate VUSB 0 0
D1 VUSB LOAD SS34
Cout1 LOAD 0 220u Rser=160m
R2 LOAD 0 1k
B1 LOAD 0 I=Iload*loaden(time)
R1 VUSB 0 1k
Rfb VUSB LOAD 100k
{libs()}
.func loaden(x) 0.5*(1+tanh((x-10m)/2u))*0.5*(1+tanh((80m-x)/2u))
{chr(10).join(meas)}
.save V(load) V(vusb) V(q1s) V(mid1) V(v_batt) I(v1) I(b1) I(d1) Id(MQ1) Id(MQ2) Id(MQ3) Id(MQ4)
.backanno
.end
"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="store_true", help="run LTspice on every case")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)

    cases: list[tuple[str, str]] = []
    for t in TEMPS:
        cases.append((f"05D_{t}C", seq_case(t)))
    for t in STIFF_TEMPS:
        cases.append((f"05D_stiff_{t}C", stiff_case(t)))
    for r1 in R1_VALUES:
        for t in R1_TEMPS:
            cases.append((f"05D_r1_{r1}_{t}C", seq_case(t, r1=str(r1))))

    for name, txt in cases:
        p = OUT / f"{name}.cir"
        p.write_text(txt, encoding="cp1252")
        print(p.relative_to(ROOT))

    if args.run:
        import time

        lt = Path.home() / "AppData/Local/Programs/ADI/LTspice/LTspice.exe"
        for name, _ in cases:
            log = OUT / f"{name}.log"
            ok = False
            for _attempt in range(3):
                subprocess.run([str(lt), "-b", f"{name}.cir"], cwd=OUT, check=True)
                # LTspice can return 0 without running if OneDrive holds the
                # freshly written deck; a valid log always has the .meas text.
                if log.exists() and "pq4" in log.read_text(encoding="utf-8", errors="replace"):
                    ok = True
                    break
                time.sleep(0.8)
            if not ok:
                raise RuntimeError(f"{name}: LTspice did not produce a valid log")
            print("ran", name)


if __name__ == "__main__":
    main()
