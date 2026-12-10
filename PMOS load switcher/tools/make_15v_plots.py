"""Build the 15 V switcher study plots from the LTspice raw files/logs."""
import os
import re
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "schematics", "07_15V_switcher", "results")
RAW = os.path.join(os.environ["TEMP"], "dsh15v_cir")
sys.path.insert(0, os.path.join(ROOT, "tools"))
from read_ltraw import read_raw  # noqa: E402

plt.rcParams.update({
    "figure.dpi": 130,
    "font.size": 9,
    "axes.grid": True,
    "grid.alpha": 0.3,
    "axes.spines.top": False,
    "axes.spines.right": False,
})


def log(name):
    d = {}
    p = os.path.join(RES, name + "_cir.log")
    for line in open(p, encoding="utf-8", errors="replace"):
        m = re.match(r"^([a-z0-9_]+):\s*(.*?)\s*=\s*([-+0-9.eE]+)", line)
        if m:
            d[m.group(1)] = float(m.group(3))
    return d


def raw(name):
    return read_raw(os.path.join(RAW, name, "case.raw"))[1]


def events(ax):
    for t in (50, 100):
        ax.axvline(t, color="0.6", lw=0.8, ls="--")


# ---------------------------------------------------------------- sequence
d = raw("seq_1A_25C")
t = d["time"] * 1e3
step = max(1, len(t) // 4000)
s = slice(None, None, step)

fig, ax = plt.subplots(2, 2, figsize=(11, 6.2))
a = ax[0, 0]
a.plot(t[s], d["V(load)"][s], label="V(Load)")
a.plot(t[s], d["V(vusb)"][s], label="V(VUSB)")
a.plot(t[s], d["V(mid)"][s], label="V(MID)")
a.plot(t[s], d["V(v_batt)"][s], label="V(Batt)", ls=":")
a.set_ylabel("V")
a.set_title("(a) node voltages")
a.legend(loc="lower right", fontsize=7, ncol=2)
events(a)

a = ax[0, 1]
a.plot(t[s], -d["I(V1)"][s], label="-I(V1) battery")
a.plot(t[s], -d["I(V2)"][s], label="-I(V2) PSU")
a.plot(t[s], d["I(D9)"][s], label="I(D9)", ls="--")
a.set_ylabel("A")
a.set_title("(b) source currents")
a.set_ylim(-0.05, 1.45)
a.text(53, 1.28, "plug-in spike ≈2.6 A\n(Cport/Cout), <0.1 ms", fontsize=7)
a.legend(loc="center right", fontsize=7)
events(a)

a = ax[1, 0]
a.plot(t[s], (d["V(vusb)"] - d["V(mid)"])[s], label="Vgs(Q3,Q4)")
a.plot(t[s], (d["V(v_batt)"] - d["V(mid)"])[s], label="Vds(Q3)")
a.plot(t[s], (d["V(mid)"] - d["V(load)"])[s], label="Vds(Q4)")
a.set_ylabel("V")
a.set_xlabel("time (ms)")
a.set_title("(c) gate / drain-source voltages")
a.legend(loc="center right", fontsize=7)
events(a)

a = ax[1, 1]
a.plot(t[s], (1e3 * (d["V(v_batt)"] - d["V(mid)"]) * d["Id(M3)"])[s],
       label="P(Q3)")
a.plot(t[s], (1e3 * (d["V(mid)"] - d["V(load)"]) * (-d["Id(M4)"]))[s],
       label="P(Q4)")
a.set_ylabel("mW")
a.set_xlabel("time (ms)")
a.set_title("(d) PMOS loss")
a.legend(loc="center right", fontsize=7)
events(a)
fig.suptitle("15 V switcher, 1 A, 25 °C: battery 0–50 ms, PSU 50–100 ms, battery after 100 ms")
fig.tight_layout()
fig.savefig(os.path.join(RES, "15v_sequence.png"))
plt.close(fig)

# ---------------------------------------------------------------- handover
d = raw("handover_zoom")
t = d["time"] * 1e3
m = (t >= 0.9) & (t <= 2.1)
s = slice(None, None, max(1, m.sum() // 3000))

fig, ax = plt.subplots(1, 2, figsize=(11, 3.8))
a = ax[0]
a.plot(t[m][s], -d["I(V1)"][m][s], label="battery")
a.plot(t[m][s], -d["I(V2)"][m][s], label="PSU")
a.axvline(1.0, color="0.5", lw=0.8, ls="--")
a.axvline(2.0, color="0.5", lw=0.8, ls="--")
a.set_xlabel("time (ms)")
a.set_ylabel("A")
a.set_title("(a) source currents at plug-in / unplug")
a.set_ylim(-1.2, 1.55)
a.text(1.25, 1.35, "4 A charge spike", fontsize=7)
a.legend(fontsize=8)

a = ax[1]
a.plot(t[m][s], d["V(load)"][m][s], label="V(Load)")
a.set_ylim(13.95, 14.5)
a.set_ylabel("V", color="C0")
a2 = a.twinx()
a2.plot(t[m][s], (d["V(vusb)"] - d["V(mid)"])[m][s], color="C1",
        label="Vgs")
a2.set_ylabel("Vgs (V)", color="C1")
a.axvline(1.0, color="0.5", lw=0.8, ls="--")
a.axvline(2.0, color="0.5", lw=0.8, ls="--")
a.set_xlabel("time (ms)")
a.set_title("(b) load voltage and gate drive")
fig.tight_layout()
fig.savefig(os.path.join(RES, "15v_handover.png"))
plt.close(fig)

# ---------------------------------------------------------------- cold start
d = raw("cold_ramp")
t = d["time"] * 1e3
m = t <= 1.0
s = slice(None, None, max(1, m.sum() // 3000))

fig, ax = plt.subplots(3, 1, figsize=(8.5, 6.4), sharex=True)
ax[0].plot(t[m][s], d["I(V1)"][m][s], color="C3")
ax[0].set_ylabel("battery current (A)")
ax[0].set_title("Cold start, 14.2 V battery through a 100 µs ramp, 1 A load")
ax[0].annotate("peak −34.3 A", xy=(0.085, -34.3), xytext=(0.30, -28),
               arrowprops=dict(arrowstyle="->", lw=0.8), fontsize=8)
ax[1].plot(t[m][s], d["V(load)"][m][s], label="V(Load)")
ax[1].set_ylabel("V")
ax[1].legend(loc="lower right", fontsize=8)
ax[2].plot(t[m][s], (d["V(vusb)"] - d["V(mid)"])[m][s], color="C1",
           label="Vgs")
ax2 = ax[2].twinx()
ax2.plot(t[m][s], (d["V(mid)"] - d["V(load)"])[m][s] * (-d["Id(M4)"][m][s]),
         color="C4", lw=0.8)
ax2.set_ylabel("P(Q4) (W)")
ax2.annotate("P(Q4) peak 78 W", xy=(0.064, 78), xytext=(0.22, 62),
             arrowprops=dict(arrowstyle="->", lw=0.8), fontsize=7)
ax[2].set_ylabel("Vgs (V)")
ax[2].set_xlabel("time (ms)")
ax[2].legend(loc="lower right", fontsize=8)
fig.tight_layout()
fig.savefig(os.path.join(RES, "15v_cold_start.png"))
plt.close(fig)

# ---------------------------------------------------------------- loss vs T
temps = [25, 40, 55, 70, 85]
p1 = [log("seq_1A_%dC" % T)["p3_5"] + log("seq_1A_%dC" % T)["p4_5"]
      for T in temps]
p2 = [log("seq_2A_%dC" % T)["p3_5"] + log("seq_2A_%dC" % T)["p4_5"]
      for T in temps]
vgs1 = [log("seq_1A_%dC" % T)["vgs_5"] for T in temps]
vgs2 = [log("seq_2A_%dC" % T)["vgs_5"] for T in temps]
leak1 = [-log("seq_1A_%dC" % T)["id9_5"] * 1e3 for T in temps]
ll = log("seq_2A_85C_ll")

fig, ax = plt.subplots(1, 2, figsize=(11, 3.9))
a = ax[0]
a.plot(temps, np.array(p1) * 1e3, "o-", label="1 A")
a.plot(temps, np.array(p2) * 1e3, "s-", label="2 A")
a.plot([85], [ll["p3_5"] * 1e3 + ll["p4_5"] * 1e3], "s", mfc="none",
       ms=9, color="C1", label="2 A, low-leak diode")
a.set_xlabel("ambient temperature (°C)")
a.set_ylabel("Q3 + Q4 loss (mW)")
a.set_title("(a) battery-path PMOS loss")
a.legend(fontsize=8)

a = ax[1]
a.plot(temps, vgs1, "o-", color="C2", label="Vgs @ 1 A")
a.plot(temps, vgs2, "s-", color="C2", label="Vgs @ 2 A")
a.set_ylabel("Vgs (V)", color="C2")
a.set_xlabel("ambient temperature (°C)")
a.set_title("(b) gate drive is corrupted by D9 reverse leakage")
a.set_ylim(-5, 0.5)
a2 = a.twinx()
a2.plot(temps, leak1, "^--", color="C5", label="|I(D9)| @ 1 A")
a2.set_ylabel("D9 reverse leakage (mA)", color="C5")
h1, l1 = a.get_legend_handles_labels()
h2, l2 = a2.get_legend_handles_labels()
a.legend(h1 + h2, l1 + l2, fontsize=7, loc="upper left")
fig.tight_layout()
fig.savefig(os.path.join(RES, "15v_bias_vs_temp.png"))
plt.close(fig)

# ---------------------------------------------------------------- PSU margin
dc = raw("dc_sweep")
dc2 = raw("dc_sweep_16p8")
fig, ax = plt.subplots(1, 2, figsize=(11, 3.9))
a = ax[0]
a.plot(dc["time"], -dc["I(V1)"], label="battery 14.2 V")
a.plot(dc2["time"], -dc2["I(V1)"], label="battery 16.8 V")
a.axvline(14.25, color="0.5", lw=0.8, ls="--")
a.axvline(15.0, color="0.5", lw=0.8, ls=":")
a.set_xlabel("PSU voltage (V)")
a.set_ylabel("battery discharge current (A)")
a.set_title("(a) battery current vs PSU voltage")
a.legend(fontsize=8)

a = ax[1]
a.plot(dc["time"], dc["V(vusb)"] - dc["V(mid)"], label="battery 14.2 V")
a.plot(dc2["time"], dc2["V(vusb)"] - dc2["V(mid)"], label="battery 16.8 V")
a.axhline(-0.9, color="C3", lw=0.8, ls="--")
a.text(11.1, -1.05, "Vth ≈ −0.9 V", color="C3", fontsize=7)
a.axvline(14.25, color="0.5", lw=0.8, ls="--")
a.axvline(15.0, color="0.5", lw=0.8, ls=":")
a.set_xlabel("PSU voltage (V)")
a.set_ylabel("Vgs (V)")
a.set_title("(b) gate drive with PSU connected")
a.legend(fontsize=8)
fig.tight_layout()
fig.savefig(os.path.join(RES, "15v_psu_margin.png"))
plt.close(fig)

print("wrote plots to", RES)
