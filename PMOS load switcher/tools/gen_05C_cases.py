"""Generate the 05C update simulation cases.

Two families:

* ``seq_*``   - the full 05C split-load sequence, with fixed current sinks
               (the original ``IloadUV`` foldback would hide a 2 A / 85 C
               brown-out).
* ``order_*`` - one channel only, one load, fixed current, so the two PMOS
               orders can be compared at exactly the same current and
               temperature.  ``stiff`` drives the pair gates from an ideal
               0 V source; ``real`` keeps the as-built VUSB gate node.

The generated ``.cir`` files are self-contained except for absolute model
paths, so they can be run from any working directory.
"""
from pathlib import Path
import argparse

ROOT = Path(__file__).resolve().parent.parent
SCHEM = ROOT / "schematics" / "05C_load_switcher_drain_source_compare"
BASE_NET = SCHEM / "05C_drain_source_benchmark.net"
MODELS = SCHEM / "models"
OUT = SCHEM / "sim" / "cases"


def libs() -> str:
    names = ("AO3401A", "SS34", "BC558", "2N7002")
    return "\n".join(f".lib {MODELS / (n + '.lib')}" for n in names)


def seq_case(name: str, iload: float, temp: int) -> str:
    txt = BASE_NET.read_text(encoding="utf-8")
    for lib in ("AO3401A", "SS34", "BC558", "2N7002"):
        txt = txt.replace(f".lib models\\{lib}.lib", f".lib {MODELS / (lib + '.lib')}")
    txt = txt.replace("220µ", "220u")
    txt = txt.replace("1µ", "1u")
    txt = txt.replace(".param Iload=1", f".param Iload={iload:g}")
    txt = txt.replace(".temp 25", f".temp {temp}")
    # Fixed sinks: measure the 2 A stress even if the rail collapses.
    txt = txt.replace("I=IloadUV(V(Load))*loaden1(time)", "I=Iload*loaden1(time)")
    txt = txt.replace("I=IloadUV(V(Load2))*loaden2(time)", "I=Iload*loaden2(time)")
    txt = txt.replace("05C split-load compare", f"05C seq {name}: split-load compare, fixed sinks")
    return txt


def bnd_case(name: str, iload: float, temp: int, rbatt: str, lbatt: str,
             rcable: str, lcable: str) -> str:
    txt = seq_case(f"bnd {name}", iload, temp)
    txt = txt.replace("V1 N001 0 {Vbatt} Rser=100m", "V1 N001 0 {Vbatt} Rser={Rbatt}")
    txt = txt.replace("L1 N001 V_Batt 100n Rser=1m", "L1 N001 V_Batt {Lbatt} Rser=1m")
    txt = txt.replace("V2 P001 0 5 Rser=300m", "V2 P001 0 5 Rser={Rcable}")
    txt = txt.replace("L2 P001 V2P 1u Rser=1m", "L2 P001 V2P {Lcable} Rser=1m")
    txt = txt.replace(".param Rfb=100k",
                      f".param Rfb=100k\n.param Rbatt={rbatt}\n.param Lbatt={lbatt}\n"
                      f".param Rcable={rcable}\n.param Lcable={lcable}")
    return txt


def order_case(name: str, order: str, iload: float, temp: int, gate: str) -> str:
    if gate == "stiff":
        gate_node = "GATE"
        gate_src = "Vgate GATE 0 0"
        vgate = "V(GATE)"
    elif gate == "real":
        gate_node = "VUSB"
        gate_src = "* pair gates tied to the as-built VUSB node"
        vgate = "V(VUSB)"
    else:
        raise ValueError(gate)

    if order == "ref":
        pair = (f"MQ3 Q1S {gate_node} MID1 MID1 AO3401A\n"
                f"MQ4 LOAD {gate_node} MID1 MID1 AO3401A")
        mid = "MID1"
        devices = [("Pq3", "(V(Q1S)-V(MID1))*Id(MQ3)"),
                   ("Pq4", "(V(LOAD)-V(MID1))*Id(MQ4)"),
                   ("Vgs3", f"{vgate}-V(MID1)"), ("Vgs4", f"{vgate}-V(MID1)")]
    elif order == "alt":
        pair = (f"MQ5 MID2 {gate_node} Q1S Q1S AO3401A\n"
                f"MQ6 MID2 {gate_node} LOAD LOAD AO3401A")
        mid = "MID2"
        devices = [("Pq5", "(V(MID2)-V(Q1S))*Id(MQ5)"),
                   ("Pq6", "(V(MID2)-V(LOAD))*Id(MQ6)"),
                   ("Vgs5", f"{vgate}-V(Q1S)"), ("Vgs6", f"{vgate}-V(LOAD)")]
    else:
        raise ValueError(order)

    meas = [
        ".meas tran Ibatt FIND -I(V1) AT=60m",
        ".meas tran Vbatt FIND V(V_Batt) AT=60m",
        ".meas tran Vload FIND V(LOAD) AT=60m",
        ".meas tran Vq1s FIND V(Q1S) AT=60m",
        ".meas tran Vusb FIND V(VUSB) AT=60m",
        f".meas tran Vgate FIND {vgate} AT=60m",
        f".meas tran Vmid FIND V({mid}) AT=60m",
        ".meas tran Pq1 FIND (V(Q1S)-V(V_Batt))*Id(MQ1) AT=60m",
        ".meas tran Pload FIND V(LOAD)*I(B1) AT=60m",
        ".meas tran Pbatt FIND V(V_Batt)*(-I(V1)) AT=60m",
        ".meas tran Pdiode FIND (V(VUSB)-V(LOAD))*I(D1) AT=60m",
    ]
    for key, expr in devices:
        meas.append(f".meas tran {key} FIND {expr} AT=60m")

    return f"""* 05C order benchmark: {name}
* order={order} ({'common source, PCB' if order == 'ref' else 'common drain, reversed'})
* gate={gate}, {iload:g} A, {temp} C
.param Vbatt=4.2
.param Iload={iload:g}
.param Rbatt=100m
.param Lbatt=100n
.param Cport=10n
.param Rfb=100k
.temp {temp}
.tran 0 100m 0 0.5u
.options plotwinsize=0
V1 N001 0 {{Vbatt}} Rser={{Rbatt}}
L1 N001 V_Batt {{Lbatt}} Rser=1m
MQ1 Q1S Q1G V_Batt V_Batt AO3401A
MQ2 Q1G N002 0 0 2N7002
R17 N002 0 10k
R4 Q1G V_Batt 100k
Vgpio N002 0 PWL(0 0 1m 0 1.1m 3.3 100m 3.3)
{pair}
D1 VUSB LOAD SS34
Cout1 LOAD 0 220u Rser=160m
R2 LOAD 0 1k
B1 LOAD 0 I=Iload*loaden(time)
R1 VUSB 0 2.2k
R13 VUSB 0 2.2k
Rfb VUSB LOAD {{Rfb}}
{gate_src}
{libs()}
.func loaden(x) 0.5*(1+tanh((x-10m)/2u))*0.5*(1+tanh((90m-x)/2u))
{chr(10).join(meas)}
.backanno
.end
"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="store_true", help="print the LTspice command list")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)

    cases = []
    for iload, temp, tag in [(1, 25, "1A_25C"), (2, 25, "2A_25C"),
                             (1, 85, "1A_85C"), (2, 85, "2A_85C")]:
        cases.append((f"seq_{tag}", seq_case(f"seq_{tag}", iload, temp)))

    for iload, temp, tag in [(1, 25, "1A_25C"), (2, 25, "2A_25C"),
                             (1, 85, "1A_85C"), (2, 85, "2A_85C")]:
        for order in ("ref", "alt"):
            for gate in ("stiff", "real"):
                cases.append((f"order_{order}_{tag}_{gate}",
                              order_case(f"order_{order}_{tag}_{gate}", order, iload, temp, gate)))

    for iload, temp, tag in [(1, 25, "1A_25C"), (2, 85, "2A_85C")]:
        for side, r, l in [("low", "50m", "100n"), ("high", "150m", "300n")]:
            cases.append((f"bnd_batt_{side}_{tag}",
                          bnd_case(f"bnd_batt_{side}_{tag}", iload, temp, r, l, "300m", "1u")))
        for side, r, l in [("low", "150m", "0.5u"), ("high", "450m", "1.5u")]:
            cases.append((f"bnd_cable_{side}_{tag}",
                          bnd_case(f"bnd_cable_{side}_{tag}", iload, temp, "100m", "100n", r, l)))

    for name, txt in cases:
        p = OUT / f"{name}.cir"
        p.write_text(txt, encoding="utf-8")
        print(p.name)

    if args.run:
        for name, _ in cases:
            print(f"& $lt -b '{name}.cir'")


if __name__ == "__main__":
    main()
