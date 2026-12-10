"""Analyse the 05C split-load benchmark.

Reference channel = Load  : Q3+Q4 + D1  (common source, the PCB arrangement)
Alternative      = Load2 : Q5+Q6 + D9  (common drain, reversed)

Steps: 0 standby | 10 button | 20 GPIO | 30 Load on | 35 Load2 on | 40 release
       50 USB in | 55 Load2 off | 60 USB out | 70 Load off | 75 GPIO low | 100 end

Usage:  python tools/analyze_05C.py
"""
import os
import sys
import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from read_ltraw import read_raw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCHEM = os.path.join(ROOT, "schematics", "05C_load_switcher_drain_source_compare")
RESULTS = os.path.join(SCHEM, "results")
_RAW = [
    os.path.join(ROOT, "waveforms", "05C_drain_source_benchmark.raw"),
    os.path.join(SCHEM, "05C_drain_source_benchmark.raw"),
]
RAW = next((p for p in _RAW if os.path.exists(p)), _RAW[0])

CAP_ESR = 0.16          # KNSCHA 189RV0019, 220 uF, LCSC C7471881
DUMMY = 1e3             # R2/R3 from each OUT to 0

# device -> (drain node, source node) as wired in the current deck
FETS = {
    "Q1": ("V(q1s)", "V(v_batt)"),
    "Q2": ("V(n002)", None),
    "Q3": ("V(q1s)", "V(mid1)"),
    "Q4": ("V(load)", "V(mid1)"),
    "Q5": ("V(mid2)", "V(q1s)"),
    "Q6": ("V(mid2)", "V(load2)"),
}
DIODES = {"D1": ("V(vusb)", "V(load)"), "D9": ("V(vusb)", "V(load2)")}

STATES = [(1, "1 standby"), (21, "21 latched (no load)"), (31, "31 Load battery"),
          (56, "56 Load USB"), (71, "71 latched (no load)")]
WINDOWS = [("idle 0-10", 0.000, 0.010), ("latched 20-30", 0.020, 0.030),
           ("Load batt 30-35", 0.030, 0.035), ("both batt 35-50", 0.035, 0.050),
           ("both USB 50-55", 0.050, 0.055), ("Load USB 55-60", 0.055, 0.060),
           ("Load batt 60-70", 0.060, 0.070), ("latched 70-75", 0.070, 0.075),
           ("off 75-100", 0.075, 0.100)]


def split_steps(t):
    starts = [0] + [i + 1 for i in np.where(np.diff(t) < -0.05)[0]]
    return starts + [len(t)]


def at(t, v, x):
    return float(np.interp(x, t, v))


def window(t, p, a, b):
    m = (t >= a) & (t <= b)
    return float(np.trapezoid(p[m], t[m])) if m.sum() > 2 else 0.0


def powers(v):
    """Instantaneous dissipation, W, for every device."""
    out = {}
    for dev, (dn, sn) in FETS.items():
        key = "Id(%s)" % dev
        if key not in v:
            continue
        vs = 0.0 if sn is None else v[sn]
        out[dev] = (v[dn] - vs) * v[key]
    for dev, (dn, sn) in DIODES.items():
        key = "I(%s)" % dev
        if key in v:
            out[dev] = (v[dn] - v[sn]) * v[key]
    return out


def main():
    plot, d = read_raw(RAW)
    starts = split_steps(d["time"])
    names = ["Rfb 100k"] if len(starts) == 2 else ["case %d" % i for i in range(len(starts) - 1)]
    views, tt = {}, {}
    for k, nm in enumerate(names):
        a, b = starts[k], starts[k + 1]
        views[nm] = {kk: np.asarray(vv[a:b], dtype=float) for kk, vv in d.items()}
        tt[nm] = views[nm]["time"]

    # ------------------------------------------------------------- states
    print("=== %s: split-load sequence, 25 C, 1 A per node ===" % plot)
    print("%-22s %10s %9s %9s %9s %7s %7s %9s %9s" %
          ("state", "Ibatt A", "V(Load)", "V(Load2)", "V(VUSB)", "I(B1)", "I(B2)",
           "P_batt mW", "P_usb mW"))
    for tm, label in STATES:
        for nm in names:
            v, tv = views[nm], tt[nm]
            pb = at(tv, v["V(v_batt)"] * (-v["I(V1)"]), tm / 1e3) * 1e3
            pu = at(tv, v["V(p001)"] * (-v["I(V2)"]), tm / 1e3) * 1e3
            print("%-22s %10.4g %9.4f %9.4f %9.4f %7.3g %7.3g %9.4f %9.4f" %
                  (label, at(tv, -v["I(V1)"], tm / 1e3), at(tv, v["V(load)"], tm / 1e3),
                   at(tv, v["V(load2)"], tm / 1e3), at(tv, v["V(vusb)"], tm / 1e3),
                   at(tv, v["I(B1)"], tm / 1e3), at(tv, v["I(B2)"], tm / 1e3), pb, pu))

    # ------------------------------------------- per-device at the 5 states
    print("\n=== semiconductor loss at the five sample points (mW) ===")
    print("%-22s %8s %7s %8s %8s %8s | %7s %7s %7s | %9s %9s" %
          ("state", "Q1", "Q2", "Q3", "Q4", "D1", "Q5", "Q6", "D9", "ref total", "alt total"))
    for tm, label in STATES:
        for nm in names:
            v, tv = views[nm], tt[nm]
            pw = powers(v)
            g = lambda k: at(tv, pw[k], tm / 1e3) * 1e3
            ref = g("Q1") + g("Q2") + g("Q3") + g("Q4") + g("D1")
            alt = g("Q5") + g("Q6") + g("D9")
            print("%-22s %8.4f %7.4f %8.4f %8.4f %8.4f | %7.4f %7.4f %7.4f | %9.4f %9.4f" %
                  (label, g("Q1"), g("Q2"), g("Q3"), g("Q4"), g("D1"), g("Q5"), g("Q6"),
                   g("D9"), ref, alt))

    # ------------------------------------------- window averages (same table)
    print("\n=== window-averaged semiconductor loss (mW) ===")
    print("%-18s %8s %7s %8s %8s %8s | %7s %7s %7s | %9s | %9s %9s" %
          ("window", "Q1", "Q2", "Q3", "Q4", "D1", "Q5", "Q6", "D9", "ref total",
           "P_batt", "P_usb"))
    for nm in names:
        v, tv = views[nm], tt[nm]
        pw = powers(v)
        for lab, a, b in WINDOWS:
            g = lambda k: window(tv, pw[k], a, b) / (b - a) * 1e3
            ref = g("Q1") + g("Q2") + g("Q3") + g("Q4") + g("D1")
            pb = window(tv, v["V(v_batt)"] * (-v["I(V1)"]), a, b) / (b - a) * 1e3
            pu = window(tv, v["V(p001)"] * (-v["I(V2)"]), a, b) / (b - a) * 1e3
            print("%-18s %8.4f %7.4f %8.4f %8.4f %8.4f | %7.4f %7.4f %7.4f | %9.4f | %9.4f %9.4f" %
                  (lab, g("Q1"), g("Q2"), g("Q3"), g("Q4"), g("D1"), g("Q5"), g("Q6"),
                   g("D9"), ref, pb, pu))

    # --------------------------------------------------------- swaps + surge
    print("\n=== events ===")
    for nm in names:
        v, tv = views[nm], tt[nm]
        ib = -v["I(V1)"]
        m = (tv >= 0.0099) & (tv <= 0.0115)
        pe = v["I(Cout1)"] ** 2 * CAP_ESR + v["I(Cout2)"] ** 2 * CAP_ESR
        print("  %-9s 10 ms surge: peak %6.2f A, charge %.3f mC, ESR %.3f mJ" %
              (nm, ib[m].max(), window(tv, ib, 0.0099, 0.0115) * 1e3,
               window(tv, pe, 0.0099, 0.0115) * 1e3))
        m = (tv >= 0.0499) & (tv <= 0.0515)
        print("             %-9s 50 ms USB in: peak I(V2) %6.3f A, Ibatt min %+8.4g A" %
              (nm, (-v["I(V2)"])[m].max(), ib[m].min()))
        m = (tv >= 0.060) & (tv <= 0.062)
        print("             %-9s 60 ms USB out: peak Ibatt %6.3f A, min %+8.4g A, V(Load) min %.4f V" %
              (nm, ib[m].max(), ib[m].min(), v["V(load)"][m].min()))
        v75 = at(tv, v["V(load)"], 0.075)
        v100 = at(tv, v["V(load)"], 0.100)
        print("             %-9s 75-100 ms decay: %.4f -> %.4f V, %.2f mV/ms" %
              (nm, v75, v100, (v75 - v100) / 25e-3))
        print("             %-9s 0-100 ms battery energy: %.4f J" %
              (nm, window(tv, v["V(v_batt)"] * ib, 0.0, 0.1)))

    # ------------------------------------------------------------ csv
    os.makedirs(RESULTS, exist_ok=True)
    csv = os.path.join(RESULTS, "05C_states.csv")
    with open(csv, "w", newline="") as f:
        f.write("state,t_ms,Ibatt_A,Vload_V,Vload2_V,Vusb_V,Iload_A,Iload2_A,Pbatt_mW,Pusb_mW,"
                "Q1_mW,Q2_mW,Q3_mW,Q4_mW,D1_mW,Q5_mW,Q6_mW,D9_mW\n")
        for tm, label in STATES:
            for nm in names:
                v, tv = views[nm], tt[nm]
                pw = powers(v)
                g = lambda k: at(tv, pw[k], tm / 1e3) * 1e3
                pb = at(tv, v["V(v_batt)"] * (-v["I(V1)"]), tm / 1e3) * 1e3
                pu = at(tv, v["V(p001)"] * (-v["I(V2)"]), tm / 1e3) * 1e3
                f.write("%s,%d,%.6g,%.6f,%.6f,%.6f,%.3g,%.3g,%.5f,%.5f,%.5f,%.5f,%.5f,%.5f,%.5f,%.5f,%.5f,%.5f\n" %
                        (label, tm, at(tv, -v["I(V1)"], tm / 1e3), at(tv, v["V(load)"], tm / 1e3),
                         at(tv, v["V(load2)"], tm / 1e3), at(tv, v["V(vusb)"], tm / 1e3),
                         at(tv, v["I(B1)"], tm / 1e3), at(tv, v["I(B2)"], tm / 1e3), pb, pu,
                         g("Q1"), g("Q2"), g("Q3"), g("Q4"), g("D1"), g("Q5"), g("Q6"), g("D9")))
    print("\nwrote", csv)
    make_plots(views, tt, names)


def make_plots(views, tt, names):
    params = ("25 C  |  1 A per node  |  Rfb 100 k (model only)  |  L1 100 nH + 100 mOhm  |  "
              "L2 1 uH + 300 mOhm  |  Cout 2 x 220 uF + 160 mOhm  |  1 k on each OUT")
    nm = names[0]
    v, tv = views[nm], tt[nm]

    def foot(fig):
        fig.text(0.5, 0.012, params, ha="center", fontsize=7, color="#666")

    bands = [(0, 10, "standby"), (10, 20, "button"), (20, 30, "GPIO"), (30, 35, "Load"),
             (35, 50, "Load+Load2"), (50, 55, "both/USB"), (55, 60, "Load/USB"),
             (60, 70, "Load/batt"), (70, 75, "no load"), (75, 100, "off")]

    # ---- figure 1: sequence
    fig, ax = plt.subplots(2, 1, figsize=(10, 7.2), sharex=True)
    for i, (a, b, lab) in enumerate(bands):
        for axis in ax:
            axis.axvspan(a, b, color=("#eef2f7" if i % 2 == 0 else "#dde6ef"), zorder=0)
        if (b - a) < 8:  # narrow windows: rotate the label so it does not collide
            ax[0].text((a + b) / 2, 2.2e-9, lab, ha="center", va="bottom", fontsize=6.5,
                       color="#444", rotation=90)
        else:
            ax[0].text((a + b) / 2, 2.2e-9, lab, ha="center", va="bottom", fontsize=6.5, color="#444")
    box = np.ones(11) / 11.0
    ax[0].semilogy(tv * 1e3, np.maximum(np.convolve(np.abs(-v["I(V1)"]), box, mode="same"), 1e-10),
                   color="C0", lw=1.3, label="battery |I(V1)|")
    ax[0].semilogy(tv * 1e3, np.maximum(np.convolve(np.abs(-v["I(V2)"]), box, mode="same"), 1e-10),
                   color="C1", lw=1.0, alpha=0.7, label="USB |I(V2)|")
    ax[0].set_ylabel("current magnitude (A)")
    ax[0].set_title("05C split-load sequence: battery and USB current")
    ax[0].legend(loc="lower right", fontsize=7)
    ax[0].set_ylim(1e-9, 60)
    ax[1].plot(tv * 1e3, v["V(load)"], color="C0", lw=1.2, label="V(Load) - Q3/Q4/D1")
    ax[1].plot(tv * 1e3, v["V(load2)"], "--", color="C3", lw=1.0, alpha=0.8,
               label="V(Load2) - Q5/Q6/D9")
    ax[1].plot(tv * 1e3, v["V(vusb)"], color="C2", lw=0.9, alpha=0.7, label="V(VUSB)")
    ax[1].set_ylabel("node voltage (V)")
    ax[1].set_xlabel("time (ms)")
    ax[1].legend(loc="upper right", fontsize=7, ncol=2)
    ax[1].set_ylim(0, 5)
    fig.tight_layout(rect=(0, 0.035, 1, 1))
    foot(fig)
    fig.savefig(os.path.join(RESULTS, "05C_battery_current.png"), dpi=140)
    plt.close(fig)

    # ---- figure 2: the two swaps
    fig, ax = plt.subplots(2, 1, figsize=(10, 7.2))
    m = (tv >= 0.04990) & (tv <= 0.0512)
    ax[0].plot(tv[m] * 1e3, -v["I(V2)"][m], color="C1", lw=1.4, label="I(V2), USB")
    ax[0].plot(tv[m] * 1e3, v["I(D1)"][m], color="C0", lw=0.9, alpha=0.6, label="I(D1)")
    ax[0].set_ylabel("current (A)")
    ax[0].set_title("50 ms: USB plugged in through a 1.5 m cable, Load only")
    ax[0].legend(fontsize=7)
    ax[0].grid(alpha=0.25)
    m2 = (tv >= 0.0599) & (tv <= 0.0615)
    ax[1].plot(tv[m2] * 1e3, -v["I(V1)"][m2], color="C0", lw=1.4, label="Ibatt")
    ax[1].plot(tv[m2] * 1e3, v["V(load)"][m2], color="C2", lw=1.0, alpha=0.7, label="V(Load)")
    ax[1].axhline(0, color="k", lw=0.5)
    ax[1].set_ylabel("Ibatt (A) / V(Load) (V)")
    ax[1].set_xlabel("time (ms)")
    ax[1].set_title("60 ms: USB removed - battery picks up the 1 A Load")
    ax[1].legend(fontsize=7)
    ax[1].grid(alpha=0.25)
    fig.tight_layout(rect=(0, 0.035, 1, 1))
    foot(fig)
    fig.savefig(os.path.join(RESULTS, "05C_mode_swap.png"), dpi=140)
    plt.close(fig)

    # ---- figure 3: shutdown at 75 ms
    fig, ax = plt.subplots(2, 1, figsize=(10, 7), sharex=True)
    m = (tv >= 0.074) & (tv <= 0.1)
    t = tv[m] * 1e3
    ax[0].plot(t, v["V(load)"][m], color="C0", lw=1.4, label="V(Load)")
    ax[0].plot(t, v["V(load2)"][m], "--", color="C3", lw=1.0, alpha=0.8, label="V(Load2)")
    ax[0].plot(t, v["V(q1s)"][m], color="C2", lw=0.9, alpha=0.55, label="V(Q1S)")
    ax[0].axvline(75, color="k", lw=0.8, ls=":")
    ax[0].set_ylabel("node voltage (V)")
    ax[0].set_title("75 ms: GPIO low - battery disconnected, OUT decays through the 1 k")
    ax[0].legend(fontsize=7)
    ax[0].grid(alpha=0.25)
    ax[1].semilogy(t, np.abs(v["I(B1)"][m]) + 1e-12, color="C0", lw=1.2, label="I(B1)")
    ax[1].semilogy(t, (v["V(load)"][m] / DUMMY) + 1e-12, color="C2", lw=0.9, alpha=0.6,
                   label="I(1 k dummy)")
    ax[1].semilogy(t, np.abs(v["I(Cout1)"][m]) + 1e-12, color="C4", lw=0.8, alpha=0.4,
                   label="|I(Cout1)|")
    ax[1].axvline(75, color="k", lw=0.8, ls=":")
    ax[1].set_ylabel("current (A)")
    ax[1].set_xlabel("time (ms)")
    ax[1].legend(fontsize=7)
    ax[1].grid(alpha=0.25)
    fig.tight_layout(rect=(0, 0.035, 1, 1))
    foot(fig)
    fig.savefig(os.path.join(RESULTS, "05C_shutdown_decay.png"), dpi=140)
    plt.close(fig)

    # ---- figure 4: reference channel vs alternative
    pw = powers(v)
    ref = pw["Q1"] + pw["Q2"] + pw["Q3"] + pw["Q4"] + pw["D1"]
    alt = pw["Q5"] + pw["Q6"] + pw["D9"]
    fig, ax = plt.subplots(2, 1, figsize=(10, 7.5))
    ax[0].semilogy(tv * 1e3, np.maximum(ref, 1e-9), color="C0", lw=1.3,
                   label="reference: Q1+Q2+Q3+Q4+D1 (Load)")
    ax[0].semilogy(tv * 1e3, np.maximum(pw["Q3"] + pw["Q4"] + pw["D1"], 1e-9), color="C0",
                   lw=0.9, alpha=0.5, label="reference pair+diode only (Q3+Q4+D1)")
    ax[0].semilogy(tv * 1e3, np.maximum(alt, 1e-9), "--", color="C3", lw=1.2,
                   label="alternative: Q5+Q6+D9 (Load2)")
    for tm, lab in STATES:
        ax[0].axvline(tm, color="k", lw=0.6, ls=":", alpha=0.6)
    ax[0].set_ylabel("dissipation (W)")
    ax[0].set_title("Semiconductor loss: reference channel vs alternative (sample points dotted)")
    ax[0].legend(fontsize=7)
    ax[0].grid(alpha=0.25)
    ax[0].set_ylim(1e-9, 5)
    m = (tv >= 0.028) & (tv <= 0.032)
    ax[1].plot(tv[m] * 1e3, pw["Q1"][m] * 1e3, color="C0", lw=1.4, label="Q1")
    ax[1].plot(tv[m] * 1e3, pw["Q3"][m] * 1e3, color="C2", lw=1.2, label="Q3")
    ax[1].plot(tv[m] * 1e3, pw["Q4"][m] * 1e3, color="C4", lw=1.2, label="Q4")
    ax[1].plot(tv[m] * 1e3, pw["D1"][m] * 1e3, color="C5", lw=1.0, label="D1")
    ax[1].set_ylabel("dissipation (mW)")
    ax[1].set_xlabel("time (ms)")
    ax[1].set_title("Load turn-on at 30 ms: reference channel device losses")
    ax[1].legend(fontsize=7, ncol=2)
    ax[1].grid(alpha=0.25)
    fig.tight_layout(rect=(0, 0.035, 1, 1))
    foot(fig)
    fig.savefig(os.path.join(RESULTS, "05C_pmos_loss_AB.png"), dpi=140)
    plt.close(fig)
    print("wrote 4 plots in", RESULTS)


if __name__ == "__main__":
    main()
