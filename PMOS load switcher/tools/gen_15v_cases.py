"""Generate LTspice 15 V switcher study cases from the main schematic.

Each case is written to %TEMP%\\dsh15v\\<case>\\case.asc together with a local
models folder, so the .lib models\\... directives resolve.  Run the cases with
tools/run_15v_cases.ps1, then parse with tools/parse_15v_cases.py.
"""
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCH = os.path.join(ROOT, "schematics", "07_15V_switcher")
MAIN = os.path.join(SCH, "15V_switcher.asc")
BLOCK = os.path.join(SCH, "sim", "directives_main.txt")
OUT = os.path.join(os.environ["TEMP"], "dsh15v")

with open(MAIN, encoding="utf-8") as f:
    text = f.read()
draw = text.split("TEXT -1216", 1)[0]
with open(BLOCK, encoding="utf-8") as f:
    seq_block = f.read().rstrip("\n")

LIB = r"!.lib models\\AO3401A.lib" + "\n" + r"!.lib models\\SS34.lib"
BASE = LIB + "\n" + """!.param Vbatt=14.2
!.param Iload=1
!.param Cport=10n
!.temp 25
"""


def text_block(lines):
    out = []
    y = -160
    for line in lines.splitlines():
        if not line.strip():
            continue
        out.append(f"TEXT -1216 {y} Left 2 {line}")
        y += 16
    return "\n".join(out)


def seq_meas():
    # keep only the measurement directives from the main block, bare
    out = []
    for l in seq_block.splitlines():
        if "!.meas" in l:
            out.append(l.split("Left 2 ", 1)[1])
    return "\n".join(out)


def make(name, directives, vplug=None, v2=None, vbat=None, iload=None,
         temp=None, model=None, tran=None, draw_override=None):
    d = draw_override if draw_override is not None else draw
    if v2 is not None:
        d = d.replace("SYMATTR Value 15", f"SYMATTR Value {v2}")
    if vplug is not None:
        import re
        d = re.sub(r"SYMATTR Value PWL\([^)]*\)",
                   f"SYMATTR Value {vplug}", d)
    if model is not None:
        d = d.replace("SYMATTR Value AO3401A", f"SYMATTR Value {model}")
    block = directives
    if vbat is not None:
        block = block.replace("!.param Vbatt=14.2", f"!.param Vbatt={vbat}")
    if iload is not None:
        block = block.replace("!.param Iload=1", f"!.param Iload={iload}")
    if temp is not None:
        block = block.replace("!.temp 25", f"!.temp {temp}")
    if tran is not None:
        block = block.replace("!.tran 0 200m 0 0.5u", f"!.tran {tran}")
    path = os.path.join(OUT, name)
    os.makedirs(os.path.join(path, "models"), exist_ok=True)
    for lib in ("AO3401A.lib", "SS34.lib"):
        shutil.copyfile(os.path.join(SCH, "models", lib),
                        os.path.join(path, "models", lib))
    with open(os.path.join(path, "case.asc"), "w", encoding="utf-8",
              newline="\n") as f:
        f.write(d + text_block(block) + "\n")


# ---- sequence cases -------------------------------------------------------
seq_header = BASE + r"""!.tran 0 200m 0 0.5u
!.options plotwinsize=0
!.model SW1 SW(Ron=50m Roff=1G Vt=0.5 Vh=0.1)
!.func IloadUV(x) Iload*0.5*(1+tanh((x-2.7)/0.1))
"""
seq = seq_header + seq_meas()
make("seq_1A_25C", seq)
make("seq_2A_25C", seq, iload=2)
make("seq_1A_85C", seq, temp=85)
make("seq_2A_85C", seq, iload=2, temp=85)
make("seq_1A_25C_wc", seq, model="AO3401A_WC")
make("vbat_14p6", seq, vbat=14.6)
make("vbat_15p0", seq, vbat=15.0)
make("vbat_16p8", seq, vbat=16.8)
make("psu_14p25", seq, v2=14.25)
make("psu_13p50", seq, v2=13.50)
make("psu_15p75", seq, v2=15.75)

# ---- handover zoom (PSU on at 1 ms, off at 2 ms, 5 ns steps) --------------
zoom_block = BASE + r"""!.tran 0 3m 0 5n
!.options plotwinsize=0
!.model SW1 SW(Ron=50m Roff=1G Vt=0.5 Vh=0.1)
!.func IloadUV(x) Iload*0.5*(1+tanh((x-2.7)/0.1))
!.meas tran Ibatt_pre FIND I(V1) AT=0.9m
!.meas tran Ibatt_poston FIND I(V1) AT=1.1m
!.meas tran Iusb_poston FIND I(V2) AT=1.1m
!.meas tran Ibatt_preoff FIND I(V1) AT=1.9m
!.meas tran Ibatt_postoff FIND I(V1) AT=2.1m
!.meas tran Vgs_off FIND (V(VUSB)-V(MID)) AT=1.5m
!.meas tran Vgs_on FIND (V(VUSB)-V(MID)) AT=2.5m
!.meas tran P3pkon MAX (V(V_Batt)-V(MID))*Id(Q3) FROM 0.9m TO 1.1m
!.meas tran P4pkon MAX (V(MID)-V(Load))*(-Id(Q4)) FROM 0.9m TO 1.1m
!.meas tran P3pkoff MAX (V(V_Batt)-V(MID))*Id(Q3) FROM 1.9m TO 2.1m
!.meas tran P4pkoff MAX (V(MID)-V(Load))*(-Id(Q4)) FROM 1.9m TO 2.1m
!.meas tran Vload_minoff MIN V(Load) FROM 1.9m TO 2.1m
!.meas tran Vload_minon MIN V(Load) FROM 0.9m TO 1.1m
!.meas tran Vgs_min MIN (V(VUSB)-V(MID)) FROM 0 TO 3m
!.meas tran Vgs_max MAX (V(VUSB)-V(MID)) FROM 0 TO 3m
"""
make("handover_zoom", zoom_block,
     vplug="PWL(0 0 1m 0 1.001m 1 2m 1 2.001m 0)")

# ---- cold start, battery only, UIC ---------------------------------------
cold_block = BASE + r"""!.tran 0 5m 0 0.02u uic
!.options plotwinsize=0
!.model SW1 SW(Ron=50m Roff=1G Vt=0.5 Vh=0.1)
!.func IloadUV(x) Iload*0.5*(1+tanh((x-2.7)/0.1))
!.meas tran Ipk MIN I(V1) FROM 0 TO 500u
!.meas tran Ipk_1m MIN I(V1) FROM 0 TO 1m
!.meas tran Vgsmin MIN (V(VUSB)-V(MID)) FROM 0 TO 500u
!.meas tran Vgsmax MAX (V(VUSB)-V(MID)) FROM 0 TO 500u
!.meas tran P3pk MAX (V(V_Batt)-V(MID))*Id(Q3) FROM 0 TO 500u
!.meas tran P4pk MAX (V(MID)-V(Load))*(-Id(Q4)) FROM 0 TO 500u
!.meas tran Vgs_1u FIND (V(VUSB)-V(MID)) AT=1u
!.meas tran Vgs_10u FIND (V(VUSB)-V(MID)) AT=10u
!.meas tran Vgs_30u FIND (V(VUSB)-V(MID)) AT=30u
!.meas tran Vgs_100u FIND (V(VUSB)-V(MID)) AT=100u
!.meas tran Vgs_300u FIND (V(VUSB)-V(MID)) AT=300u
!.meas tran Vgs_1m FIND (V(VUSB)-V(MID)) AT=1m
!.meas tran Vload_10u FIND V(Load) AT=10u
!.meas tran Vload_100u FIND V(Load) AT=100u
!.meas tran Vload_1m FIND V(Load) AT=1m
!.meas tran Vload_5m FIND V(Load) AT=5m
!.meas tran Ibatt_1m FIND I(V1) AT=1m
"""
make("cold_1A", cold_block)

# ---- PSU-only cold start (battery absent) --------------------------------
psu_cold = cold_block
make("psu_cold", psu_cold, vbat=0, vplug="1", v2=15)

# ---- DC sweep of PSU voltage, PSU connected ------------------------------
dc_block = BASE + r"""!.options plotwinsize=0
!.model SW1 SW(Ron=50m Roff=1G Vt=0.5 Vh=0.1)
!.func IloadUV(x) Iload*0.5*(1+tanh((x-2.7)/0.1))
!.dc V2 11 16 0.05
!.meas dc Ibat_11 FIND I(V1) AT=11
!.meas dc Ibat_13 FIND I(V1) AT=13
!.meas dc Ibat_13p5 FIND I(V1) AT=13.5
!.meas dc Ibat_14 FIND I(V1) AT=14
!.meas dc Ibat_14p5 FIND I(V1) AT=14.5
!.meas dc Ibat_15 FIND I(V1) AT=15
!.meas dc Ibat_16 FIND I(V1) AT=16
!.meas dc Vgs_13 FIND (V(VUSB)-V(MID)) AT=13
!.meas dc Vgs_14 FIND (V(VUSB)-V(MID)) AT=14
!.meas dc Vgs_15 FIND (V(VUSB)-V(MID)) AT=15
!.meas dc Vload_13 FIND V(Load) AT=13
!.meas dc Vload_14 FIND V(Load) AT=14
!.meas dc Vload_15 FIND V(Load) AT=15
"""
make("dc_sweep", dc_block, vplug="1", tran=None)
# remove the .tran line from the dc case (no transient)
p = os.path.join(OUT, "dc_sweep", "case.asc")
s = open(p, encoding="utf-8").read().replace("!.tran 0 200m 0 0.5u\n", "")
open(p, "w", encoding="utf-8", newline="\n").write(s)

print("generated under", OUT)
for n in sorted(os.listdir(OUT)):
    print(" ", n)
