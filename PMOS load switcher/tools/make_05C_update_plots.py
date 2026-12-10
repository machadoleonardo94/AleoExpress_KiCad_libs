"""Plots for the 05C update report."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch, Rectangle

sys.path.insert(0, str(Path(__file__).resolve().parent))
from read_ltraw import read_raw  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SCHEM = ROOT / "schematics" / "05C_load_switcher_drain_source_compare"
RES = SCHEM / "results"
CASES = SCHEM / "sim" / "cases"

DATA = json.loads((RES / "05C_update_summary.json").read_text(encoding="utf-8"))


def get(case: str) -> dict:
    for group in ("seq", "bnd", "order"):
        for r in DATA[group]:
            if r["case"] == case:
                return r
    raise KeyError(case)


def style(ax):
    ax.grid(axis="y", color="#d9d9de", lw=0.6, alpha=0.7)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)


def fig_loss_breakdown():
    cases = [("1 A / 25 °C", "seq_1A_25C"), ("2 A / 25 °C", "seq_2A_25C"),
             ("1 A / 85 °C", "seq_1A_85C"), ("2 A / 85 °C", "seq_2A_85C")]
    labels = [c[0] for c in cases]
    q1 = [get(c[1])["PQ1_31"] * 1e3 for c in cases]
    q3 = [get(c[1])["PQ3_31"] * 1e3 for c in cases]
    q4 = [get(c[1])["PQ4_31"] * 1e3 for c in cases]
    d1 = [get(c[1])["PD1_31"] * 1e3 for c in cases]
    x = np.arange(len(cases))

    fig, ax = plt.subplots(figsize=(9.2, 4.6))
    b1 = ax.bar(x, q1, 0.58, label="Q1 (series)", color="#4c78a8")
    b2 = ax.bar(x, q3, 0.58, bottom=q1, label="Q3 (battery-side pair)", color="#f58518")
    b3 = ax.bar(x, q4, 0.58, bottom=np.array(q1) + np.array(q3),
                label="Q4 (load-side pair)", color="#e45756")
    b4 = ax.bar(x, d1, 0.58, bottom=np.array(q1) + np.array(q3) + np.array(q4),
                label="D1 / D9 leakage", color="#54a24b")
    for i, c in enumerate(cases):
        total = q1[i] + q3[i] + q4[i] + d1[i]
        ax.text(i, total + 60, f"{total:.0f} mW", ha="center", va="bottom", fontsize=8.5,
                fontweight="bold")
    ax.set_xticks(x, labels)
    ax.set_ylabel("dissipation (mW)")
    ax.set_title("Battery-path semiconductor loss, common-source order, as-built VUSB gate bias",
                 fontsize=10.5)
    ax.set_ylim(0, 4300)
    style(ax)
    ax.legend(ncol=2, fontsize=7.5, frameon=False, loc="upper left")
    fig.tight_layout()
    fig.savefig(RES / "05C_update_battery_loss.png", dpi=180)
    plt.close(fig)


def fig_order():
    temps = [25, 50, 55, 70, 85]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.4), gridspec_kw={"width_ratios": [1.35, 1]})

    for current, color in ((1, "#4c78a8"), (2, "#e45756")):
        for order, ls, marker in (("ref", "-", "o"), ("alt", "--", "s")):
            vals = []
            for t in temps:
                r = get(f"order_{order}_{current}A_{t}C_real")
                vals.append(r["Ppair"] * 1e3)
            ax1.plot(temps, vals, ls, marker=marker, ms=4.5, lw=1.7, color=color,
                     label=f"{current} A, {'common source' if order == 'ref' else 'common drain'}")
    ax1.set_xticks([25, 50, 70, 85])
    ax1.set_xlabel("ambient temperature (°C)")
    ax1.set_ylabel("pair loss (mW)")
    ax1.set_title("Pair loss with the as-built VUSB gate node", fontsize=10)
    ax1.legend(fontsize=7, frameon=False)
    style(ax1)

    vals_ref = [get(f"order_ref_{i}A_85C_real")["Ppair"] * 1e3 for i in (1, 2)]
    vals_alt = [get(f"order_alt_{i}A_85C_real")["Ppair"] * 1e3 for i in (1, 2)]
    x = np.arange(2)
    w = 0.34
    ax2.bar(x - w / 2, vals_ref, w, label="common source", color="#e45756")
    ax2.bar(x + w / 2, vals_alt, w, label="common drain", color="#54a24b")
    for i in range(2):
        ax2.text(i - w / 2, vals_ref[i] + 60, f"{vals_ref[i]:.0f}", ha="center", fontsize=8)
        ax2.text(i + w / 2, vals_alt[i] + 60, f"{vals_alt[i]:.0f}", ha="center", fontsize=8)
        ax2.text(i, max(vals_ref[i], vals_alt[i]) + 300,
                 f"−{100*(vals_ref[i]-vals_alt[i])/vals_ref[i]:.0f} %", ha="center",
                 fontsize=8, color="#2f6b2f", fontweight="bold")
    ax2.set_xticks(x, ["1 A / 85 °C", "2 A / 85 °C"])
    ax2.set_ylabel("pair loss (mW)")
    ax2.set_ylim(0, 3700)
    ax2.set_title("At 85 °C the order matters only after gate collapse", fontsize=10)
    ax2.legend(fontsize=7.5, frameon=False, loc="upper left")
    style(ax2)

    fig.tight_layout()
    fig.savefig(RES / "05C_update_order.png", dpi=180)
    plt.close(fig)


def fig_collapse():
    temps = [25, 55, 70, 85]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.2))
    for current, color in ((1, "#4c78a8"), (2, "#e45756")):
        vusb = [get(f"seq_{current}A_{t}C")["Vusb_31"] for t in temps]
        vload = [get(f"seq_{current}A_{t}C")["Vload_31"] for t in temps]
        loss = [get(f"seq_{current}A_{t}C")["pmos_31"] * 1e3 for t in temps]
        ax1.plot(temps, vusb, "-o", ms=4, color=color, label=f"VUSB, {current} A")
        ax1.plot(temps, vload, "--s", ms=4, color=color, alpha=0.65, label=f"V(Load), {current} A")
        ax2.plot(temps, loss, "-o", ms=4, color=color, label=f"{current} A")
    ax1.set_xticks(temps)
    ax1.set_xlabel("ambient temperature (°C)")
    ax1.set_ylabel("voltage (V)")
    ax1.set_title("Gate node and output voltage", fontsize=10)
    ax1.legend(fontsize=7, frameon=False, ncol=2)
    style(ax1)

    ax2.set_xticks(temps)
    ax2.set_xlabel("ambient temperature (°C)")
    ax2.set_ylabel("PMOS loss (mW)")
    ax2.set_title("PMOS loss, full 05C sequence (two diodes)", fontsize=10)
    ax2.legend(fontsize=8, frameon=False)
    style(ax2)
    fig.tight_layout()
    fig.savefig(RES / "05C_update_collapse.png", dpi=180)
    plt.close(fig)


def fig_boundaries():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.3))
    rb = [50, 100, 150]
    eff1 = [get("bnd_batt_low_1A_25C")["eff_cell_31"] * 100,
            get("seq_1A_25C")["eff_cell_31"] * 100,
            get("bnd_batt_high_1A_25C")["eff_cell_31"] * 100]
    eff2 = [get("bnd_batt_low_2A_85C")["eff_cell_31"] * 100,
            get("seq_2A_85C")["eff_cell_31"] * 100,
            get("bnd_batt_high_2A_85C")["eff_cell_31"] * 100]
    ax1.plot(rb, eff1, "-o", color="#4c78a8", label="1 A / 25 °C")
    ax1.plot(rb, eff2, "-s", color="#e45756", label="2 A / 85 °C")
    ax1.set_xticks(rb)
    ax1.set_xlabel("18650 cell + wiring resistance (mΩ)")
    ax1.set_ylabel("cell-to-load efficiency (%)")
    ax1.set_title("Battery boundary", fontsize=10)
    ax1.legend(fontsize=8, frameon=False)
    ax1.set_ylim(40, 100)
    style(ax1)

    rc = [150, 300, 450]
    eff3 = [get("bnd_cable_low_1A_25C")["eff_usb5_56"] * 100,
            get("seq_1A_25C")["eff_usb5_56"] * 100,
            get("bnd_cable_high_1A_25C")["eff_usb5_56"] * 100]
    eff4 = [get("bnd_cable_low_2A_85C")["eff_usb5_56"] * 100,
            get("seq_2A_85C")["eff_usb5_56"] * 100,
            get("bnd_cable_high_2A_85C")["eff_usb5_56"] * 100]
    ax2.plot(rc, eff3, "-o", color="#4c78a8", label="1 A / 25 °C")
    ax2.plot(rc, eff4, "-s", color="#e45756", label="2 A / 85 °C")
    ax2.set_xticks(rc)
    ax2.set_xlabel("USB cable loop resistance (mΩ)")
    ax2.set_ylabel("5 V-source-to-load efficiency (%)")
    ax2.set_title("USB boundary", fontsize=10)
    ax2.legend(fontsize=8, frameon=False)
    ax2.set_ylim(60, 92)
    style(ax2)
    fig.tight_layout()
    fig.savefig(RES / "05C_update_boundaries.png", dpi=180)
    plt.close(fig)


def fig_transients():
    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(12.5, 3.9))

    # 10 ms battery surge
    cell_labels = ["50 mΩ\n100 nH", "100 mΩ\n100 nH", "150 mΩ\n300 nH"]
    cell_vals = [get("bnd_batt_low_1A_25C")["surge_10ms"],
                 get("seq_1A_25C")["surge_10ms"],
                 get("bnd_batt_high_1A_25C")["surge_10ms"]]
    ax1.bar(range(3), cell_vals, color=["#54a24b", "#4c78a8", "#e45756"], width=0.62)
    for i, v in enumerate(cell_vals):
        ax1.text(i, v + 0.25, f"{v:.1f} A", ha="center", fontsize=8)
    ax1.set_xticks(range(3), cell_labels, fontsize=7)
    ax1.set_ylabel("peak battery current (A)")
    ax1.set_title("10 ms button surge", fontsize=9.5)
    ax1.set_ylim(0, 14)
    style(ax1)

    # 50 ms USB inrush
    cable_labels = ["150 mΩ\n0.5 µH", "300 mΩ\n1 µH", "450 mΩ\n1.5 µH"]
    v1 = [get("bnd_cable_low_1A_25C")["inrush_50ms"],
          get("seq_1A_25C")["inrush_50ms"],
          get("bnd_cable_high_1A_25C")["inrush_50ms"]]
    v2 = [get("bnd_cable_low_2A_85C")["inrush_50ms"],
          get("seq_2A_85C")["inrush_50ms"],
          get("bnd_cable_high_2A_85C")["inrush_50ms"]]
    x = np.arange(3)
    ax2.bar(x - 0.18, v1, 0.34, color="#4c78a8", label="1 A / 25 °C")
    ax2.bar(x + 0.18, v2, 0.34, color="#e45756", label="2 A / 85 °C")
    for i in range(3):
        ax2.text(i - 0.18, v1[i] + 0.2, f"{v1[i]:.1f}", ha="center", fontsize=7)
        ax2.text(i + 0.18, v2[i] + 0.2, f"{v2[i]:.1f}", ha="center", fontsize=7)
    ax2.set_xticks(x, cable_labels, fontsize=7)
    ax2.set_ylabel("peak I(V2) (A)")
    ax2.set_title("50 ms USB plug-in", fontsize=9.5)
    ax2.legend(fontsize=7, frameon=False)
    ax2.set_ylim(0, 10.5)
    style(ax2)

    # waveform overlay
    for fn, color, label in (("05C_update_cable_low_1A_25C.raw", "#54a24b", "150 mΩ / 0.5 µH"),
                             ("05C_update_cable_high_1A_25C.raw", "#e45756", "450 mΩ / 1.5 µH")):
        _, d = read_raw(ROOT / "waveforms" / fn)
        t = d["time"]
        m = (t >= 0.0495) & (t <= 0.0525)
        ax3.plot((t[m] - 0.05) * 1e3, -d["I(V2)"][m], color=color, lw=1.4, label=label)
    ax3.set_xlabel("time after plug-in (ms)")
    ax3.set_ylabel("USB current (A)")
    ax3.set_title("Cable L sets di/dt and peak", fontsize=9.5)
    ax3.legend(fontsize=6.5, frameon=False)
    style(ax3)
    fig.tight_layout()
    fig.savefig(RES / "05C_update_transients.png", dpi=180)
    plt.close(fig)


def fig_bench():
    fig, ax = plt.subplots(figsize=(10, 4.3))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 4.4)
    ax.axis("off")

    def box(x, y, w, h, text, fc="#f2f4f7", ec="#8a8a92"):
        ax.add_patch(Rectangle((x, y), w, h, facecolor=fc, edgecolor=ec, lw=1.2))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=8)

    box(0.2, 2.6, 1.7, 0.9, "18650 cell\n4.2 V", "#e8f1f8")
    box(2.1, 2.6, 1.7, 0.9, "Rcell / Lcell\n50–150 mΩ\n100–300 nH", "#e8f1f8")
    box(4.0, 2.6, 1.2, 0.9, "Q1\nseries", "#fdecec")
    box(5.4, 2.6, 1.9, 0.9, "Q3/Q4\nor Q5/Q6", "#fdecec")
    box(7.5, 2.6, 1.0, 0.9, "Load\n1–2 A", "#eef7ea")
    box(0.2, 0.5, 1.7, 0.9, "USB 5 V", "#fff4e5")
    box(2.1, 0.5, 1.7, 0.9, "Rcable / Lcable\n150–450 mΩ\n0.5–1.5 µH", "#fff4e5")
    box(4.0, 0.5, 1.2, 0.9, "D1\nSS34", "#fdecec")

    for x0, y0, x1, y1 in ((1.9, 3.05, 2.1, 3.05), (3.8, 3.05, 4.0, 3.05),
                           (5.2, 3.05, 5.4, 3.05), (7.3, 3.05, 7.5, 3.05)):
        ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>",
                                     mutation_scale=10, lw=1.3, color="#333"))
    ax.add_patch(FancyArrowPatch((1.9, 0.95), (2.1, 0.95), arrowstyle="-|>",
                                 mutation_scale=10, lw=1.3, color="#333"))
    ax.add_patch(FancyArrowPatch((3.8, 0.95), (4.0, 0.95), arrowstyle="-|>",
                                 mutation_scale=10, lw=1.3, color="#333"))
    # diode output joins the load node
    ax.plot([5.2, 8.0], [0.95, 0.95], color="#333", lw=1.3)
    ax.plot([8.0, 8.0], [0.95, 2.55], color="#333", lw=1.3)
    ax.add_patch(FancyArrowPatch((8.0, 2.40), (8.0, 2.58), arrowstyle="-|>",
                                 mutation_scale=10, lw=1.3, color="#333"))
    # gate bias note
    ax.text(5.4, 1.9, "all PMOS gates tied to VUSB", fontsize=7.2, color="#555",
            ha="center")
    ax.text(5.4, 1.65, "Rfb 100 k + R1/R13 2.2 k", fontsize=7.2, color="#555", ha="center")
    ax.text(0.2, 3.95, "Battery path", fontsize=9, fontweight="bold", color="#1f6f8b")
    ax.text(0.2, 1.55, "USB path", fontsize=9, fontweight="bold", color="#b5651d")
    ax.text(5.0, 0.05, "Stiff-gate variant: pair gates driven by an ideal 0 V source to isolate the order.",
            fontsize=7, color="#666", ha="center")
    fig.tight_layout()
    fig.savefig(RES / "05C_update_bench.png", dpi=180)
    plt.close(fig)



def fig_thermal50():
    labels = ["Q4 SOT-23\n125 °C/W", "D1 SMC\n45 °C/W", "D1 SMA\n75 °C/W", "D1 SMA\n100 °C/W"]
    q4_1, q4_2 = 135.1e-3, 784.1e-3
    d1_1, d1_2 = 365.4e-3, 831.5e-3
    t1 = [50 + q4_1 * 125, 50 + d1_1 * 45, 50 + d1_1 * 75, 50 + d1_1 * 100]
    t2 = [50 + q4_2 * 125, 50 + d1_2 * 45, 50 + d1_2 * 75, 50 + d1_2 * 100]
    x = np.arange(len(labels))
    fig, ax = plt.subplots(figsize=(8.6, 4.2))
    ax.bar(x - 0.19, t1, 0.36, color="#9ecae1", label="1 A / 50 °C")
    ax.bar(x + 0.19, t2, 0.36, color="#e45756", label="2 A / 50 °C")
    for i in range(len(labels)):
        ax.text(i - 0.19, t1[i] + 2, f"{t1[i]:.0f}", ha="center", fontsize=7.5)
        ax.text(i + 0.19, t2[i] + 2, f"{t2[i]:.0f}", ha="center", fontsize=7.5, fontweight="bold")
    ax.axhline(150, color="#a33a2b", ls="--", lw=1.1, label="150 °C limit")
    ax.axhline(50, color="#666666", ls=":", lw=0.9, label="50 °C ambient")
    ax.set_xticks(x, labels, fontsize=7.5)
    ax.set_ylabel("estimated junction temperature (°C)")
    ax.set_title("Junction temperature at the 50 °C ambient limit", fontsize=10.5)
    ax.set_ylim(0, 170)
    style(ax)
    fig.tight_layout()
    fig.savefig(RES / "05C_update_thermal50.png", dpi=180)
    plt.close(fig)


if __name__ == "__main__":
    fig_loss_breakdown()
    fig_order()
    fig_collapse()
    fig_boundaries()
    fig_transients()
    fig_bench()
    fig_thermal50()
    print("wrote plots to", RES)
