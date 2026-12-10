"""Regenerate, on the 05D deck, the figures the report used to take from 05C.

05D is posterior to 05C and is the single-channel, single-diode, as-built
configuration.  Everything the combined report states should trace to it (or to
this script), so this produces:

  usb      the D9 path at 56 ms for the shipped 470 R bleed, 14 temperatures
  events   button surge, USB inrush, handover peak/back-charge and the rail
           minimum, taken from the .meas lines already in the 05D netlist
  order    common source vs common drain, same deck, same gate node, 1 A and 2 A

Output: report/data/05_combined_usb_order.json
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
RES = WORK / "data" / "05_combined_usb_order.json"
LT = Path.home() / "AppData/Local/Programs/ADI/LTspice/LTspice.exe"

R = 470
TEMPS = (0, 10, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 85)
ORDER_CASES = ((1.0, 25), (1.0, 50), (2.0, 25), (2.0, 50), (2.0, 70))

SAVE = ("V(load) V(vusb) V(q1s) V(mid1) V(v_batt) V(p001) V(n002) "
        "I(v1) I(v2) I(b1) I(d1) Id(Q1) Id(Q2) Id(Q3) Id(Q4)")
SAVE_REVERSED = SAVE.replace("V(mid1)", "V(mid2)")

EXTRA = [
    ".meas tran Iv2_56 FIND -I(V2) AT=56m",
    ".meas tran Pbatt31 FIND V(V_Batt)*(-I(V1)) AT=31m",
    ".meas tran Vbatt31 FIND V(V_Batt) AT=31m",
]

# MID2 only exists once the pair is rewired common drain.
EXTRA_REVERSED = [
    ".meas tran Pq3o FIND (V(Q1S)-V(MID2))*Id(Q3) AT=31m",
    ".meas tran Pq4o FIND (V(LOAD)-V(MID2))*Id(Q4) AT=31m",
]


def base_case(temp: int, iload: float = 2.0, r1: int = R, reversed_pair: bool = False) -> str:
    txt = NET.read_text(encoding="cp1252")
    for lib in ("AO3401A", "SS34", "BC558", "2N7002"):
        txt = txt.replace(f".lib models\\{lib}.lib", f".lib {MODELS / (lib + '.lib')}")
    txt = txt.replace("220µ", "220u").replace("1µ", "1u")
    txt = txt.replace(".temp 25", f".temp {temp}")
    txt = txt.replace(".param R1=1k", f".param R1={r1}")
    txt = txt.replace(".param Iload=2", f".param Iload={iload:g}")
    txt = txt.replace("I=IloadUV(V(Load))*loaden1(time)", "I=Iload*loaden1(time)")
    meas = EXTRA + (EXTRA_REVERSED if reversed_pair else [])
    save = SAVE_REVERSED if reversed_pair else SAVE
    txt = txt.replace(".backanno", "\n".join(meas) + f"\n.save {save}\n.backanno")
    if reversed_pair:
        # MID1 does not exist in the common-drain build; drop the inherited measures
        # that reference it (their common-drain equivalents are Pq3o / Pq4o).
        txt = "\n".join(ln for ln in txt.splitlines()
                        if not (ln.startswith(".meas") and "MID1" in ln))
    return txt


def reverse_pair(txt: str) -> str:
    """Same deck, same gate node, pair wired common drain (Q3/Q4 swapped to Q5/Q6).

    Device lines are named ``M§Q3``/``M§Q4`` in the netlist, so the match is on the
    node list rather than the full line.
    """
    txt = txt.replace("Q3 Q1S VUSB MID1 MID1 AO3401A", "Q3 MID2 VUSB Q1S Q1S AO3401A")
    txt = txt.replace("Q4 Load VUSB MID1 MID1 AO3401A", "Q4 MID2 VUSB Load Load AO3401A")
    return txt


def run(name: str, text: str, must: str = "pq4_31") -> dict[str, float]:
    cir = OUT / f"{name}.cir"
    cir.write_text(text, encoding="cp1252")
    log = OUT / f"{name}.log"
    if log.exists():
        log.unlink()
    for _ in range(4):
        subprocess.run([str(LT), "-b", cir.name], cwd=OUT, check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if log.exists() and must in log.read_text(encoding="utf-8", errors="replace"):
            break
        time.sleep(1.0)
    else:
        raise RuntimeError(f"{name}: no valid log")
    body = log.read_text(encoding="utf-8", errors="replace")
    out: dict[str, float] = {}
    for line in body.splitlines():
        # AT= lines print "... =<value> at <t>"; MAX/MIN lines print "... =<value> FROM <a> TO <b>"
        m = re.match(r"^(\w+):.*?=\s*(-?[\d.]+(?:[eE][-+]?\d+)?)\s*(?:at\b|from\b|$)",
                     line, re.IGNORECASE)
        if m:
            out[m.group(1)] = float(m.group(2))
    return out


def main() -> int:
    if not NET.exists():
        raise RuntimeError(f"{NET} missing — stage report/sim first.")
    OUT.mkdir(parents=True, exist_ok=True)

    usb, events = [], []
    usb_plan = [(t, 2.0) for t in TEMPS] + [(25, 1.0), (50, 1.0)]
    for t, iload in usb_plan:
        m = run(f"usb_{iload:g}A_{t}C", base_case(t, iload))
        pout = m["vload_56"] * m["iload_56"]
        p5 = 5.0 * m["iv2_56"]
        usb.append({
            "T": t, "Iload": iload, "Vload": m["vload_56"], "Vusb": m["vusb_56"],
            "Idiode": m["iload_56"], "Pd1": m["pd1_56"], "Iv2": m["iv2_56"],
            "Pusb5": p5, "Pout": pout, "eff_usb": pout / p5,
            "TjD1": t + 45.0 * m["pd1_56"],
        })
        if iload == 2.0:
            events.append({
                "T": t,
                "surge10": m["ibatt_pk_10"], "inrush50": m["iusb_pk_in"],
                "pk60": m["ibatt_pk_60"], "min60": m["ibatt_min_60"],
                "vload_min60": m["vload_min60"],
            })
        print(f"ran usb {iload:g}A {t}C")

    order_rows = []
    for iload, t in ORDER_CASES:
        for kind in ("ref", "alt"):
            txt = base_case(t, iload, reversed_pair=(kind == "alt"))
            if kind == "alt":
                txt = reverse_pair(txt)
            m = run(f"order_{kind}_{iload:g}A_{t}C", txt,
                    must=("pq4_31" if kind == "ref" else "pq3o"))
            # Total pair loss = drop across the pair x load current. This is
            # independent of where the mid node sits, so it is valid for both
            # wirings and needs no per-device sign convention.
            pair = (m["vq1s_31"] - m["vload_31"]) * m["iload_31"]
            # vgs_31 is a MID1-based measure, so it is absent from the reversed deck;
            # there Q3's source is Q1S, so recover VGS from the node voltages.
            vgs = m.get("vgs_31", m["vusb_31"] - m["vq1s_31"])
            order_rows.append({"order": kind, "Iload": iload, "T": t,
                               "Vload": m["vload_31"], "Vusb": m["vusb_31"],
                               "Vgs": vgs, "pair": pair, "Q1": m["pq1_31"]})
            print(f"ran order {kind} {iload:g}A {t}C  pair={pair*1e3:.1f} mW")

    data = {"bleed": R, "usb": usb, "events": events, "order": order_rows}
    RES.write_text(json.dumps(data, indent=2), encoding="utf-8")

    print("\nUSB path at 56 ms (shipped 470 R)")
    print(f"{'T':>4} {'Vload':>8} {'D9':>8} {'I(V2)':>7} {'P 5V':>8} {'eff':>7} {'Tj(D1)':>7}")
    for u in usb:
        print(f"{u['T']:>4} {u['Vload']:>8.4f} {u['Pd1']*1e3:>7.0f}m {u['Iv2']:>7.4f} "
              f"{u['Pusb5']:>7.3f}W {u['eff_usb']*100:>6.2f}% {u['TjD1']:>6.1f}C")

    print("\nOrder comparison (same deck, same gate node)")
    for o in order_rows:
        print(f"  {o['Iload']:g}A/{o['T']}C  {o['order']:>3}  pair {o['pair']*1e3:>7.1f} mW  "
              f"VGS {o['Vgs']:>6.2f} V  Vload {o['Vload']:.4f} V")

    print("\nEvents at 25 and 50 C")
    for e in events:
        if e["T"] in (25, 50):
            print(f"  {e['T']}C  surge {e['surge10']:.2f} A  inrush {e['inrush50']:.2f} A  "
                  f"60ms pk {e['pk60']:.3f} A / min {e['min60']:+.3f} A  "
                  f"Vload_min {e['vload_min60']:.4f} V")
    print(f"\nwrote {RES}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
