"""Generate and summarize LTspice .cir study decks for the 15 V switcher."""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCH = os.path.join(ROOT, "schematics", "07_15V_switcher")
SIM = os.path.join(SCH, "sim")
OUT = os.path.join(os.environ["TEMP"], "dsh15v_cir")


def model_text(name):
    lines = []
    for line in open(os.path.join(SCH, "models", name), encoding="utf-8"):
        if line.strip().startswith("*") or not line.strip():
            continue
        lines.append(line.rstrip())
    return "\n".join(lines)


MODELS = (model_text("AO3401A.lib") + "\n" + model_text("SS34.lib") + "\n" +
          ".model SS34_LL D(Is=1u N=1.10 Rs=30m Cjo=250p M=0.5 Vj=0.5\n"
          "+ Isr=0.05m Nr=4 Bv=45 Ibv=1u tt=0 mfg=MDD type=Schottky)")

TEMPLATE = r"""* 15 V switcher study: __NAME__
__MODELS__
.param Vbatt=__VBAT__
.param Iload=__ILOAD__
.param Cport=10n
V1 V_Batt 0 __V1__ Rser=30m
M3 V_Batt VUSB MID MID __MODEL__
M4 Load VUSB MID MID __MODEL__
D9 VUSB Load __D9__
B1 Load 0 I=IloadUV(V(Load))
Cout Load 0 __COUT__
S1 VUSB V2P CTRL 0 SW1
Cport VUSB 0 {Cport}
V2 V2P 0 __V2__ Rser=50m
Vplug CTRL 0 __VPLUG__
R13 VUSB 0 2.2k
Rfb VUSB Load 1k
__EXTRA__
.model SW1 SW(Ron=50m Roff=1G Vt=0.5 Vh=0.1)
.func IloadUV(x) Iload*0.5*(1+tanh((x-2.7)/0.1))
.options plotwinsize=0
.temp __TEMP__
__TRAN__
__MEAS__
.end
"""

SEQ_MEAS = r""".meas tran Ibatt_5 FIND I(V1) AT=5m
.meas tran Vload_5 FIND V(Load) AT=5m
.meas tran Vusb_5 FIND V(VUSB) AT=5m
.meas tran Vmid_5 FIND V(MID) AT=5m
.meas tran Vgs_5 FIND (V(VUSB)-V(MID)) AT=5m
.meas tran Id9_5 FIND I(D9) AT=5m
.meas tran P3_5 FIND (V(V_Batt)-V(MID))*Id(M3) AT=5m
.meas tran P4_5 FIND (V(MID)-V(Load))*(-Id(M4)) AT=5m
.meas tran Ibatt_49 FIND I(V1) AT=49m
.meas tran Ibatt_51 FIND I(V1) AT=51m
.meas tran Ibatt_85 FIND I(V1) AT=85m
.meas tran Vload_85 FIND V(Load) AT=85m
.meas tran Vusb_85 FIND V(VUSB) AT=85m
.meas tran Vmid_85 FIND V(MID) AT=85m
.meas tran Vgs_85 FIND (V(VUSB)-V(MID)) AT=85m
.meas tran Id9_85 FIND I(D9) AT=85m
.meas tran Iusb_85 FIND I(V2) AT=85m
.meas tran P3_85 FIND (V(V_Batt)-V(MID))*Id(M3) AT=85m
.meas tran P4_85 FIND (V(MID)-V(Load))*(-Id(M4)) AT=85m
.meas tran Pd9_85 FIND (V(VUSB)-V(Load))*I(D9) AT=85m
.meas tran Ibatt_99 FIND I(V1) AT=99m
.meas tran Ibatt_101 FIND I(V1) AT=101m
.meas tran Ibatt_110 FIND I(V1) AT=110m
.meas tran Vload_110 FIND V(Load) AT=110m
.meas tran Vgs_110 FIND (V(VUSB)-V(MID)) AT=110m
.meas tran P3_110 FIND (V(V_Batt)-V(MID))*Id(M3) AT=110m
.meas tran P4_110 FIND (V(MID)-V(Load))*(-Id(M4)) AT=110m
.meas tran Vgs_min MIN (V(VUSB)-V(MID)) FROM 0 TO 200m
.meas tran Vgs_max MAX (V(VUSB)-V(MID)) FROM 0 TO 200m
.meas tran Vds3_max MAX (V(V_Batt)-V(MID)) FROM 0 TO 200m
.meas tran Vds4_min MIN (V(MID)-V(Load)) FROM 0 TO 200m
.meas tran P3_max MAX (V(V_Batt)-V(MID))*Id(M3) FROM 0 TO 200m
.meas tran P4_max MAX (V(MID)-V(Load))*(-Id(M4)) FROM 0 TO 200m
.meas tran Vload_min MIN V(Load) FROM 100m TO 110m
.meas tran Ir13_5 FIND I(R13) AT=5m
.meas tran Irfb_5 FIND I(Rfb) AT=5m
"""

COLD_MEAS = r""".meas tran Ipk MIN I(V1) FROM 0 TO 500u
.meas tran Ipk1m MIN I(V1) FROM 0 TO 1m
.meas tran Vgsmin MIN (V(VUSB)-V(MID)) FROM 0 TO 500u
.meas tran Vgsmax MAX (V(VUSB)-V(MID)) FROM 0 TO 500u
.meas tran P3pk MAX (V(V_Batt)-V(MID))*Id(M3) FROM 0 TO 500u
.meas tran P4pk MAX (V(MID)-V(Load))*(-Id(M4)) FROM 0 TO 500u
.meas tran Vgs_10u FIND (V(VUSB)-V(MID)) AT=10u
.meas tran Vgs_30u FIND (V(VUSB)-V(MID)) AT=30u
.meas tran Vgs_50u FIND (V(VUSB)-V(MID)) AT=50u
.meas tran Vgs_100u FIND (V(VUSB)-V(MID)) AT=100u
.meas tran Vgs_200u FIND (V(VUSB)-V(MID)) AT=200u
.meas tran Vgs_500u FIND (V(VUSB)-V(MID)) AT=500u
.meas tran Vload_100u FIND V(Load) AT=100u
.meas tran Vload_500u FIND V(Load) AT=500u
.meas tran Vload_1m FIND V(Load) AT=1m
.meas tran Vload_5m FIND V(Load) AT=5m
"""

ZOOM_MEAS = r""".meas tran Ibatt_pre FIND I(V1) AT=0.9m
.meas tran Ibatt_poston FIND I(V1) AT=1.1m
.meas tran Iusb_poston FIND I(V2) AT=1.1m
.meas tran Ibatt_preoff FIND I(V1) AT=1.9m
.meas tran Ibatt_postoff FIND I(V1) AT=2.1m
.meas tran Vgs_off FIND (V(VUSB)-V(MID)) AT=1.5m
.meas tran Vgs_on FIND (V(VUSB)-V(MID)) AT=2.5m
.meas tran P3pkon MAX (V(V_Batt)-V(MID))*Id(M3) FROM 0.9m TO 1.1m
.meas tran P4pkon MAX (V(MID)-V(Load))*(-Id(M4)) FROM 0.9m TO 1.1m
.meas tran P3pkoff MAX (V(V_Batt)-V(MID))*Id(M3) FROM 1.9m TO 2.1m
.meas tran P4pkoff MAX (V(MID)-V(Load))*(-Id(M4)) FROM 1.9m TO 2.1m
.meas tran Vload_minoff MIN V(Load) FROM 1.9m TO 2.1m
.meas tran Vload_minon MIN V(Load) FROM 0.9m TO 1.1m
.meas tran Vgs_min MIN (V(VUSB)-V(MID)) FROM 0 TO 3m
.meas tran Vgs_max MAX (V(VUSB)-V(MID)) FROM 0 TO 3m
"""

DC_MEAS = r""".meas dc Ibat_11 FIND I(V1) AT=11
.meas dc Ibat_13 FIND I(V1) AT=13
.meas dc Ibat_13p5 FIND I(V1) AT=13.5
.meas dc Ibat_14 FIND I(V1) AT=14
.meas dc Ibat_14p5 FIND I(V1) AT=14.5
.meas dc Ibat_15 FIND I(V1) AT=15
.meas dc Ibat_16 FIND I(V1) AT=16
.meas dc Vgs_13 FIND (V(VUSB)-V(MID)) AT=13
.meas dc Vgs_14 FIND (V(VUSB)-V(MID)) AT=14
.meas dc Vgs_15 FIND (V(VUSB)-V(MID)) AT=15
.meas dc Vload_13 FIND V(Load) AT=13
.meas dc Vload_14 FIND V(Load) AT=14
.meas dc Vload_15 FIND V(Load) AT=15
"""

PSU_MEAS = r""".meas tran Iusb_pk MIN I(V2) FROM 0 TO 300u
.meas tran Id9_pk MAX I(D9) FROM 0 TO 300u
.meas tran Pd9_pk MAX (V(VUSB)-V(Load))*I(D9) FROM 0 TO 300u
.meas tran Vload_100u FIND V(Load) AT=100u
.meas tran Vload_1m FIND V(Load) AT=1m
.meas tran Vusb_1m FIND V(VUSB) AT=1m
"""

FIX = r"""Cgs VUSB MID {Cgs}
Dz VUSB MID DZ12
.model DZ12 D(Bv=12 Ibv=5m Rs=5 Cjo=100p)
"""


def make(name, vbat=14.2, iload=1, temp=25, v1="{Vbatt}", v2="15",
         vplug="PWL(0 0 50m 0 50.1m 1 100m 1 100.1m 0)",
         tran=".tran 0 200m 0 0.5u", meas=SEQ_MEAS, model="AO3401A",
         extra="", cout="220u", d9="SS34"):
    s = TEMPLATE
    repl = {
        "__NAME__": name, "__VBAT__": str(vbat), "__ILOAD__": str(iload),
        "__V1__": v1, "__MODEL__": model, "__COUT__": cout, "__V2__": v2,
        "__VPLUG__": vplug, "__EXTRA__": extra, "__TEMP__": str(temp),
        "__TRAN__": tran, "__MEAS__": meas, "__MODELS__": MODELS, "__D9__": d9,
    }
    for k, v in repl.items():
        s = s.replace(k, v)
    d = os.path.join(OUT, name)
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "case.cir"), "w", encoding="ascii",
              newline="\n") as f:
        f.write(s)


def main():
    os.makedirs(OUT, exist_ok=True)
    seq = dict(tran=".tran 0 200m 0 0.5u", meas=SEQ_MEAS)
    make("seq_1A_25C", **seq)
    make("seq_2A_25C", iload=2, **seq)
    make("seq_1A_85C", temp=85, **seq)
    make("seq_2A_85C", iload=2, temp=85, **seq)
    make("seq_1A_25C_wc", model="AO3401A_WC", **seq)
    make("vbat_14p6", vbat=14.6, **seq)
    make("vbat_15p0", vbat=15.0, **seq)
    make("vbat_16p8", vbat=16.8, **seq)
    make("seq_1A_40C", temp=40, **seq)
    make("seq_1A_55C", temp=55, **seq)
    make("seq_1A_70C", temp=70, **seq)
    make("seq_2A_40C", iload=2, temp=40, **seq)
    make("seq_2A_55C", iload=2, temp=55, **seq)
    make("seq_2A_70C", iload=2, temp=70, **seq)
    make("seq_2A_85C_ll", iload=2, temp=85, d9="SS34_LL", **seq)
    make("psu_14p25", v2="14.25", **seq)
    make("psu_13p50", v2="13.50", **seq)
    make("psu_15p75", v2="15.75", **seq)

    cold = dict(v1="PWL(0 0 100u {Vbatt})", vplug="0",
                tran=".tran 0 5m 0 0.02u uic", meas=COLD_MEAS)
    make("cold_ramp", **cold)
    make("cold_rgs10k", extra="Rgs VUSB MID 10k\n", **cold)
    make("fix_cgs10", extra=FIX.replace("{Cgs}", "10n"), **cold)
    make("fix_cgs100", extra=FIX.replace("{Cgs}", "100n"), **cold)
    make("fix_cgs10_z", extra=FIX.replace("{Cgs}", "10n"), **cold)
    make("fix_cgs10_z_nodiode", extra="Cgs VUSB MID 10n\n", **cold)

    make("seq_rgs10k", extra="Rgs VUSB MID 10k\n", **seq)
    make("seq_2A_85C_rgs10k", iload=2, temp=85, extra="Rgs VUSB MID 10k\n", **seq)
    make("handover_zoom", vplug="PWL(0 0 1m 0 1.001m 1 2m 1 2.001m 0)",
         tran=".tran 0 3m 0 5n", meas=ZOOM_MEAS)
    make("handover_rgs10k", vplug="PWL(0 0 1m 0 1.001m 1 2m 1 2.001m 0)",
         tran=".tran 0 3m 0 5n", meas=ZOOM_MEAS, extra="Rgs VUSB MID 10k\n")
    make("handover_fix", vplug="PWL(0 0 1m 0 1.001m 1 2m 1 2.001m 0)",
         tran=".tran 0 3m 0 5n", meas=ZOOM_MEAS,
         extra=FIX.replace("{Cgs}", "10n"))

    make("dc_sweep", vplug="1", tran="", meas=DC_MEAS,
         extra=".dc V2 11 16 0.05\n")
    make("dc_sweep_16p8", vbat=16.8, vplug="1", tran="", meas=DC_MEAS,
         extra=".dc V2 11 16 0.05\n")

    make("psu_ramp", vbat=0, v1="0", v2="PWL(0 0 100u 15)", vplug="1",
         tran=".tran 0 5m 0 0.02u uic", meas=PSU_MEAS)
    print("generated", OUT)
    for n in sorted(os.listdir(OUT)):
        print(" ", n)


if __name__ == "__main__":
    main()
