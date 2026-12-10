"""Generate the 05F load x temperature transient matrix.

05F is the single-channel 05D power path:

    battery -> Q1 -> Q3/Q4 (common source) -> Load,   USB -> D1 -> Load

One SS34 (D1), no R13, R1 = 1 k as the only gate bleed.

Each case is the same 100 ms transient as 05D, with:

* ``.temp`` set to the ambient under test;
* ``.param Iload`` set to the load under test;
* the interactive ``IloadUV`` foldback replaced by a **fixed** sink, so a
  rail collapse at high load / high temperature is measured instead of being
  hidden by the 2.7 V foldback;
* battery path sampled at 31 ms (load on 30-70 ms), USB/D1 path at 56 ms
  (USB plugged 50-60 ms).

Matrix: 0.5-3.0 A in 100 mA steps x 25, 40, 50, 75, 85, 95 C = 156 cases.

Usage:
    python tools/gen_05F_cases.py              # write the decks only
    python tools/gen_05F_cases.py --run        # write and run all of them
    python tools/gen_05F_cases.py --one 1000 25 --run   # single smoke test
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCHEM = ROOT / "schematics" / "05F_load_and_temperatures_steps"
NET = SCHEM / "05F_load_and_temperatures_steps.net"
MODELS = SCHEM / "models"
OUT = SCHEM / "cases"
LTSPICE = Path.home() / "AppData/Local/Programs/ADI/LTspice/LTspice.exe"

TEMPS = (25, 40, 50, 75, 85, 95)
LOADS_MA = tuple(range(500, 3001, 100))
R1 = "1k"

# Added to every deck; the netlist already measures the 05D set.
EXTRA_MEAS = (
    ".meas tran Vbatt_31 FIND V(V_Batt) AT=31m",
    ".meas tran Iusb_56 FIND -I(V2) AT=56m",
    ".meas tran Vp001_56 FIND V(P001) AT=56m",
)
SAVE = ("V(load) V(vusb) V(q1s) V(mid1) V(v_batt) V(n002) V(p001) "
        "I(v1) I(v2) I(b1) I(d1) Id(Q1) Id(Q2) Id(Q3) Id(Q4)")

HEADER = """* 05F load x temperature matrix: one channel, one SS34 (D1), no R13.
* R1 = 1 k is the only gate bleed.  Battery path at 31 ms, USB/D1 at 56 ms.
* Load 0.5-3.0 A in 100 mA steps; ambient 25, 40, 50, 75, 85, 95 C.
* Fixed current sink (no 2.7 V foldback): rail collapse is visible, not hidden.
* Steps (ms): 0 standby, 10 button, 20 GPIO latch, 30 load on, 40 release,
* 50 USB plug, 60 USB remove, 70 load off, 75 GPIO low, 100 end.
"""


def case_name(load_ma: int, temp: int) -> str:
    return f"05F_{load_ma:04d}mA_{temp}C"


def deck(load_ma: int, temp: int) -> str:
    txt = NET.read_text(encoding="cp1252")
    for lib in ("AO3401A", "SS34", "BC558", "2N7002"):
        txt = txt.replace(f".lib models\\{lib}.lib",
                          f".lib {MODELS / (lib + '.lib')}")
    txt = txt.replace("220µ", "220u").replace("1µ", "1u")
    txt = txt.replace("I=IloadUV(V(Load))*loaden1(time)",
                      "I=Iload*loaden1(time)")
    txt = txt.replace(".temp 25", f".temp {temp}")
    txt = txt.replace(".param Iload=2", f".param Iload={load_ma / 1000:g}")
    txt = txt.replace(".param R1=1k", f".param R1={R1}")

    # Drop the inherited 05D comment block and write the 05F one.  The
    # netlist devices and .meas lines are all before the first "* Cell:".
    head = txt.split("* Cell:", 1)[0].rstrip()
    body = "\n".join(EXTRA_MEAS)
    return f"{head}\n{HEADER}{body}\n.save {SAVE}\n.backanno\n.end\n"


def run_one(name: str, timeout: int = 240) -> tuple[str, bool, str]:
    cir = OUT / f"{name}.cir"
    log = OUT / f"{name}.log"
    raw = OUT / f"{name}.raw"
    for attempt in range(3):
        try:
            subprocess.run(
                [str(LTSPICE), "-b", cir.name],
                cwd=OUT,
                check=True,
                timeout=timeout,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except subprocess.TimeoutExpired:
            return name, False, "timeout"
        if log.exists():
            text = log.read_text(encoding="utf-8", errors="replace")
            if "pq4_31:" in text and "not found" not in text.lower():
                if raw.exists():
                    raw.unlink(missing_ok=True)
                return name, True, "ok"
        time.sleep(0.6)
    return name, False, "no valid log"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="store_true", help="run LTspice on the decks")
    ap.add_argument("--jobs", type=int, default=min(6, os.cpu_count() or 4))
    ap.add_argument("--one", nargs=2, type=int, metavar=("MA", "TEMP"),
                    help="single point, e.g. --one 1000 25")
    args = ap.parse_args()

    if not NET.exists():
        sys.exit(f"ERROR: {NET} not found; run LTspice -netlist on the .asc first.")
    if not LTSPICE.exists():
        sys.exit(f"ERROR: LTspice not found at {LTSPICE}")

    OUT.mkdir(parents=True, exist_ok=True)
    points = ([(args.one[0], args.one[1])] if args.one
              else [(ma, t) for t in TEMPS for ma in LOADS_MA])

    for ma, t in points:
        (OUT / f"{case_name(ma, t)}.cir").write_text(
            deck(ma, t), encoding="cp1252")
    print(f"wrote {len(points)} decks to {OUT}")

    if not args.run:
        return

    failed: list[tuple[str, str]] = []
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
        futures = {pool.submit(run_one, case_name(ma, t)): (ma, t)
                   for ma, t in points}
        for i, fut in enumerate(as_completed(futures), 1):
            name, ok, why = fut.result()
            if not ok:
                failed.append((name, why))
            print(f"[{i:3d}/{len(points)}] {name} {'ok' if ok else why}",
                  flush=True)
    dt = time.time() - t0
    print(f"done in {dt:.0f} s; {len(points) - len(failed)} ok, "
          f"{len(failed)} failed")
    for name, why in failed:
        print("FAILED", name, why)
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
