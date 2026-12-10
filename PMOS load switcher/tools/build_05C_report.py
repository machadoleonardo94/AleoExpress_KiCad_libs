"""Build the standalone 05C report.

Output:
    Load decoupler and voltage source selector circuit - 05C report.PDF

The report is self-contained: it does not refer to the earlier report PDF.
"""
from __future__ import annotations

import json
import shutil
import textwrap
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle

ROOT = Path(__file__).resolve().parent.parent
SCHEM = ROOT / "schematics" / "05C_load_switcher_drain_source_compare"
RES = SCHEM / "results"
REF = ROOT / "References"
TMP = ROOT / "05C_report.report_build.pdf"
PDF = ROOT / "Load decoupler and voltage source selector circuit - 05C report.PDF"
DATA = json.loads((RES / "05C_update_summary.json").read_text(encoding="utf-8"))

PAGE = (8.27, 11.69)
INK = "#1d1d1f"
MUTED = "#55555c"
RULE = "#d8d8dd"
HEAD = "#ececf0"
ACCENT = "#1f6f8b"
WARN = "#a33a2b"
plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["pdf.fonttype"] = 42
plt.rcParams["ps.fonttype"] = 42

RTH_FET = 125.0  # AO3401A SOT-23, 1 in^2 copper


def get(case: str) -> dict:
    for group in ("seq", "bnd", "order"):
        for r in DATA[group]:
            if r["case"] == case:
                return r
    raise KeyError(case)


S = {c: get(c) for c in (
    "seq_1A_25C", "seq_2A_25C", "seq_1A_50C", "seq_2A_50C",
    "seq_1A_55C", "seq_1A_70C", "seq_2A_55C", "seq_2A_70C",
    "seq_1A_85C", "seq_2A_85C",
    "order_ref_1A_25C_real", "order_alt_1A_25C_real",
    "order_ref_2A_25C_real", "order_alt_2A_25C_real",
    "order_ref_1A_85C_real", "order_alt_1A_85C_real",
    "order_ref_2A_85C_real", "order_alt_2A_85C_real",
    "order_ref_1A_25C_stiff", "order_alt_1A_25C_stiff",
    "order_ref_1A_85C_stiff", "order_alt_1A_85C_stiff",
    "order_ref_2A_25C_stiff", "order_alt_2A_25C_stiff",
    "order_ref_2A_85C_stiff", "order_alt_2A_85C_stiff",
    "bnd_batt_low_1A_25C", "bnd_batt_high_1A_25C",
    "bnd_batt_low_2A_85C", "bnd_batt_high_2A_85C",
    "bnd_cable_low_1A_25C", "bnd_cable_high_1A_25C",
    "bnd_cable_low_2A_85C", "bnd_cable_high_2A_85C",
)}


def tj(p_w: float, tamb: float, rth: float = RTH_FET) -> float:
    return tamb + p_w * rth


def mw(x: float) -> str:
    return f"{x*1e3:.1f} mW"


def pct(x: float) -> str:
    return f"{x*100:.1f} %"


def page():
    fig = plt.figure(figsize=PAGE, dpi=300)
    fig.patch.set_facecolor("white")
    return fig


def footer(fig, n):
    fig.text(0.08, 0.035, f"Load decoupler and voltage source selector circuit  ·  05C report  ·  page {n}",
             fontsize=7.2, color=MUTED)
    fig.add_artist(Line2D([0.08, 0.92], [0.045, 0.045], transform=fig.transFigure,
                          color=RULE, lw=0.6))


def h1(fig, text, y=0.925, size=15):
    fig.text(0.08, y, text, fontsize=size, fontweight="bold", color=INK)
    fig.add_artist(Line2D([0.08, 0.92], [y - 0.018, y - 0.018], transform=fig.transFigure,
                          color=INK, lw=1.1))


def body(fig, text, y, width=108, size=8.8, leading=0.0155, color=INK):
    lines = textwrap.wrap(text, width=width)
    for i, line in enumerate(lines):
        fig.text(0.08, y - i * leading, line, fontsize=size, color=color)
    return y - len(lines) * leading


def table(fig, x, y_top, widths, rows, row_h=0.024, size=7.0, aligns=None, header=True):
    total = sum(widths)
    if rows and header:
        fig.add_artist(Rectangle((x, y_top - row_h), total, row_h, transform=fig.transFigure,
                                 facecolor=HEAD, edgecolor="none"))
    for r, row in enumerate(rows):
        yy = y_top - row_h * (r + 1)
        fig.add_artist(Line2D([x, x + total], [yy, yy], transform=fig.transFigure,
                              color=RULE, lw=0.45))
        xx = x
        for c, cell in enumerate(row):
            ha = "right" if aligns and c < len(aligns) and aligns[c] == "r" else "left"
            tx = xx + (widths[c] - 0.0015 if ha == "right" else 0.0015)
            fig.text(tx, yy + row_h * 0.35, str(cell), fontsize=size, color=INK, ha=ha, va="center")
            xx += widths[c]
    fig.add_artist(Line2D([x, x + total], [y_top, y_top], transform=fig.transFigure,
                          color=RULE, lw=0.45))
    fig.add_artist(Line2D([x, x + total], [y_top - row_h * len(rows), y_top - row_h * len(rows)],
                          transform=fig.transFigure, color=RULE, lw=0.45))
    return y_top - row_h * len(rows)


def image(fig, path, bbox):
    ax = fig.add_axes(bbox)
    ax.axis("off")
    ax.imshow(plt.imread(path))


def caption(fig, text, y, size=7.1, color=MUTED, width=118):
    lines = textwrap.wrap(text, width=width)
    for i, line in enumerate(lines):
        fig.text(0.08, y - i * 0.0115, line, fontsize=size, color=color)


def build():
    with PdfPages(TMP, metadata={
        "Title": "Load decoupler and voltage source selector circuit - 05C report",
        "Author": "Simulation report",
        "Subject": "Real cell/cable boundaries, PMOS order, 1 A/25 C, 2 A/50 C and 2 A/85 C",
    }) as pdf:
        # ============================================================ page 1
        fig = page()
        fig.text(0.08, 0.958, "SIMULATION REPORT  ·  11 NOVEMBER 2026  ·  05C",
                 fontsize=8, color=MUTED)
        fig.add_artist(Line2D([0.08, 0.28], [0.938, 0.938], transform=fig.transFigure,
                              color=INK, lw=2.2))
        fig.text(0.08, 0.858, "Load decoupler and", fontsize=23, fontweight="bold", color=INK)
        fig.text(0.08, 0.805, "voltage source selector circuit", fontsize=23, fontweight="bold", color=INK)
        fig.text(0.08, 0.762,
                 "05C characterisation: real 18650 / USB-cable boundaries, PMOS order, "
                 "and thermal limits",
                 fontsize=9.6, color=MUTED)
        fig.text(0.08, 0.742,
                 "Normal load 1 A / 25 °C  ·  maximum ambient 2 A / 50 °C  ·  over-limit 2 A / 85 °C",
                 fontsize=9.6, color=MUTED)

        box_y, box_h = 0.500, 0.230
        fig.add_artist(Rectangle((0.08, box_y), 0.84, box_h, transform=fig.transFigure,
                                 facecolor="#f5f5f7", edgecolor="none"))
        fig.text(0.095, box_y + box_h - 0.022, "RESULT IN BRIEF", fontsize=7.4, color=ACCENT,
                 fontweight="bold")
        bullets = [
            "At 1 A / 25 °C the common-source path is healthy: 210.7 mW in Q1 + Q3 + Q4 plus 1.3 mW "
            "of D1 leakage; 92.2 % cell-to-load and 81.9 % USB source-to-load with the 300 mΩ cable.",
            "The accepted ambient limit is 50 °C. At 2 A / 50 °C Q4 is already at ≈148 °C Tj (150 °C "
            "rating) and D1 at 87–133 °C depending on package; 2 A / 50 °C is a thermal risk. 1 A / "
            "50 °C is safe (Q4 67 °C, D1 66–87 °C).",
            "At 2 A / 85 °C — above the limit — the VUSB gate bias collapses: 3.78 W PMOS, Q4 2.92 W, "
            "Q4 Tj >400 °C. This is a registered failure mode, not an operating point.",
            "Inverting the pair is neutral with a stiff gate (126.5 vs 126.5 mW at 1 A / 25 °C; 566.2 "
            "vs 566.2 mW at 2 A / 85 °C). At 85 °C real gate common-drain is 21–22 % lower but still "
            "2.45 W; not a fix. Cable R costs 7.9 / 13.6 efficiency points; cell R costs 2.3 / 4.6.",
        ]
        y = box_y + box_h - 0.040
        for i, t in enumerate(bullets, 1):
            lines = textwrap.wrap(t, width=118)
            fig.text(0.095, y, f"{i}.", fontsize=7.5, color=ACCENT, fontweight="bold")
            for j, line in enumerate(lines):
                fig.text(0.108, y - j * 0.0118, line, fontsize=7.3, color=INK)
            y -= len(lines) * 0.0118 + 0.004

        fig.text(0.08, 0.475, "Benchmark at a glance", fontsize=11, fontweight="bold", color=INK)
        a, b, c = S["seq_1A_25C"], S["seq_2A_85C"], S["seq_2A_50C"]
        rows = [
            ["Case", "Path", "V(Load)", "PMOS", "Diode", "Total semi.", "Efficiency"],
            ["1 A / 25 °C", "battery", f"{a['Vload_31']:.3f} V", mw(a["pmos_31"]),
             mw(a["PD1_31"]), mw(a["pmos_31"] + a["PD1_31"]), pct(a["eff_cell_31"]) + " cell"],
            ["1 A / 25 °C", "USB", f"{a['Vload_56']:.3f} V", mw(a["pmos_56"]),
             mw(a["PD1_56"]), mw(a["pmos_56"] + a["PD1_56"]), pct(a["eff_usb5_56"]) + " 5 V"],
            ["2 A / 50 °C", "battery", f"{c['Vload_31']:.3f} V", mw(c["pmos_31"]),
             mw(c["PD1_31"]), mw(c["pmos_31"] + c["PD1_31"]), pct(c["eff_cell_31"]) + " cell"],
            ["2 A / 50 °C", "USB", f"{c['Vload_56']:.3f} V", mw(c["pmos_56"]),
             mw(c["PD1_56"]), mw(c["pmos_56"] + c["PD1_56"]), pct(c["eff_usb5_56"]) + " 5 V"],
            ["2 A / 85 °C", "battery", f"{b['Vload_31']:.3f} V", mw(b["pmos_31"]),
             mw(b["PD1_31"]), mw(b["pmos_31"] + b["PD1_31"]), pct(b["eff_cell_31"]) + " cell"],
        ]
        table(fig, 0.08, 0.455, [0.13, 0.10, 0.11, 0.11, 0.11, 0.12, 0.16], rows,
              row_h=0.022, size=7.0, aligns=["l", "l", "r", "r", "r", "r", "r"])

        y = 0.295
        fig.text(0.08, y, "Scope", fontsize=10, fontweight="bold")
        y -= 0.022
        y = body(fig,
                 "This report characterises the 05C split-load source selector with real cell and cable "
                 "boundaries. It sets 1 A / 25 °C as the normal-load benchmark, 2 A / 50 °C as the "
                 "maximum-ambient thermal case, and 2 A / 85 °C as a deliberately over-limit run used only "
                 "to register the gate-collapse failure mode. The PMOS-order comparison and the cell/cable "
                 "sensitivity are included because they change the interpretation of the loss numbers.", y,
                 width=112, size=8.5)
        y -= 0.008
        y = body(fig,
                 "All runs use the AO3401A and SS34 models, 220 µF + 160 mΩ output capacitors, and a fixed "
                 "1 A or 2 A sink. The order comparison adds a stiff 0 V gate to separate the intrinsic pair "
                 "loss from the leakage-sensitive VUSB bias.", y, width=112, size=8.3)

        fig.text(0.08, 0.088,
                 "Source data: 05C_update_summary.json  ·  05C_update_benchmark.csv  ·  "
                 "05C_update_order.csv  ·  waveforms/05C_update_*.raw and sim/cases/*.log.",
                 fontsize=7.0, color=MUTED)
        footer(fig, 1)
        pdf.savefig(fig)
        plt.close(fig)

        # ============================================================ page 2
        fig = page()
        h1(fig, "1 · Reference circuit and LTspice abstraction")
        y = 0.885
        y = body(fig,
                 "The KiCad reference is the Echoes_V2 power path: Q1 is the battery strangle, Q3/Q4 the "
                 "back-to-back pair, Q2 the button/GPIO latch and D9 the SS34 USB ORing diode. R8/R16/D6/D7 "
                 "set the latch and D10 clamps the MCU sense node. The LTspice abstraction keeps the same "
                 "references, adds explicit cell/cable R–L, the second selector channel Q5/Q6 and the fixed "
                 "sinks used for the 2 A stress.", y, width=112, size=8.5)
        y -= 0.006
        image(fig, REF / "Proposed circuit.jpg", [0.10, y - 0.300, 0.80, 0.295])
        caption(fig, "Proposed circuit (KiCad, Echoes_V2). Q3/Q4 are the common-source PCB pair; D9 is the SS34 "
                     "USB ORing diode. Image: References/Proposed circuit.jpg.", y - 0.313)
        y -= 0.355
        image(fig, REF / "abstracted_ltspice_schem.jpg", [0.08, y - 0.245, 0.84, 0.240])
        caption(fig, "LTspice 05C abstraction. Both channels, explicit L1/Rser cell and L2/Rser cable, Rfb gate "
                     "bleed and fixed current sinks. Image: References/abstracted_ltspice_schem.jpg.",
                y - 0.258)
        y -= 0.285
        y = body(fig,
                 "The 05C deck is a split-load comparison: both channels share Q1 and only one is loaded at a "
                 "time. That is what lets the same cell/cable boundary and the same gate bias serve the "
                 "common-source and common-drain pairs.", y, width=112, size=8.0, color=MUTED)
        footer(fig, 2)
        pdf.savefig(fig)
        plt.close(fig)

        # ============================================================ page 3
        fig = page()
        h1(fig, "2 · Scope, boundary model and test matrix")
        y = 0.885
        y = body(fig,
                 "05C is the split-load variant of the source selector: two channels share Q1, and only one is "
                 "loaded at a time so each sample isolates one pair. The reference channel is the PCB "
                 "arrangement (Q3/Q4, common source); the alternative is the reversed pair (Q5/Q6, common "
                 "drain). Both use an SS34 and a 220 µF output capacitor with 160 mΩ ESR. The accepted ambient "
                 "limit is 50 °C; the 55/70/85 °C runs exist only to locate and register the collapse.", y,
                 width=110, size=8.5)
        y -= 0.006
        image(fig, RES / "05C_update_bench.png", [0.08, y - 0.255, 0.84, 0.250])
        caption(fig, "Simplified 05C test bench. The cell and cable are explicit series R/L; the pair gates sit on "
                     "the as-built VUSB node (Rfb 100 k, R1/R13 2.2 k). The stiff-gate variant drives the pair gates "
                     "from an ideal 0 V source only to isolate the order.", y - 0.268)
        y -= 0.315

        fig.text(0.08, y, "Boundary values", fontsize=10.5, fontweight="bold")
        y -= 0.020
        rows = [
            ["Boundary", "Baseline", "This report", "Range used", "Basis"],
            ["18650 cell + wiring", "100 mΩ / 100 nH", "100 mΩ / 100 nH", "50–150 mΩ / 100–300 nH",
             "30Q + protection + 15 cm 20 AWG"],
            ["USB cable, 1.5 m", "300 mΩ / 1 µH", "300 mΩ / 1 µH", "150–450 mΩ / 0.5–1.5 µH",
             "24 AWG loop + connectors"],
            ["Output capacitor", "220 µF + 160 mΩ", "unchanged", "fixed", "KNSCHA 189RV0019"],
            ["Pair gate bias", "VUSB, Rfb 100 k", "unchanged", "real vs stiff", "sets the 85 °C result"],
        ]
        y = table(fig, 0.08, y, [0.19, 0.14, 0.16, 0.16, 0.19], rows, row_h=0.026, size=6.7,
                  aligns=["l", "l", "l", "l", "l"])
        y -= 0.014
        y = body(fig,
                 "Nominal values are the 05C baseline; the point is the band around them. 50 mΩ is a fresh 30Q "
                 "with short leads, 150 mΩ a protected/worn cell with long leads. 150 mΩ is a short 24 AWG "
                 "cable, 450 mΩ a 1.5 m 26 AWG or long thin cable. The inductance range separates a clean plug-in "
                 "from a multi-amp inrush.", y, width=116, size=8.0)
        y -= 0.008

        fig.text(0.08, y, "Test matrix", fontsize=10.5, fontweight="bold")
        y -= 0.020
        rows = [
            ["Family", "Cases", "Purpose"],
            ["Full sequence", "1 A and 2 A × 25, 50, 55, 70, 85 °C; fixed sinks",
             "device loss, source selection, collapse onset"],
            ["Order isolation", "ref/alt × 1 A/2 A × 25/55/70/85 °C; real and stiff gate",
             "intrinsic order loss vs gate-bias effect"],
            ["Boundaries", "cell 50/150 mΩ and cable 150/450 mΩ at 1 A/25 °C and 2 A/85 °C",
             "efficiency and transient sensitivity"],
        ]
        y = table(fig, 0.08, y, [0.16, 0.40, 0.28], rows, row_h=0.025, size=6.8)
        y -= 0.010
        fig.text(0.08, y, "Fixed sink, not foldback; stiff gate only for order isolation; order cases use one "
                          "channel, one SS34.", fontsize=7.2, color=MUTED)
        fig.text(0.08, y - 0.014, "Above 50 °C the cell is also outside its accepted range; 55/70/85 °C are "
                          "diagnostic only.", fontsize=7.2, color=MUTED)
        footer(fig, 3)
        pdf.savefig(fig)
        plt.close(fig)

        # ============================================================ page 4
        fig = page()
        h1(fig, "3 · Usual load — 1 A / 25 °C")
        a = S["seq_1A_25C"]
        y = 0.885
        y = body(fig,
                 "The reference channel carries 1.005 A from a 4.2 V cell. Q1, Q3 and Q4 drop 62.4 mV, 73.1 mV "
                 "and 74.2 mV respectively; the total PMOS loss is 210.7 mW and the reverse leakage in D1 adds "
                 "1.3 mW. V(Load) is 3.889 V, so the cell-to-load efficiency is 92.2 % after the 100 mΩ cell and "
                 "wiring boundary. This is the normal-load benchmark.", y, width=110, size=8.6)
        y -= 0.020
        ib = a["Ibatt_31"]
        rows = [["Device", "VDS", "ID", "Loss", "Share", "Tj est."],
                ["Q1", f"{a['PQ1_31']/ib*1e3:.1f} mV", f"{ib:.3f} A", mw(a["PQ1_31"]),
                 pct(a["PQ1_31"]/a["pmos_31"]), f"{tj(a['PQ1_31'], 25):.0f} °C"],
                ["Q3", f"{a['PQ3_31']/ib*1e3:.1f} mV", f"{ib:.3f} A", mw(a["PQ3_31"]),
                 pct(a["PQ3_31"]/a["pmos_31"]), f"{tj(a['PQ3_31'], 25):.0f} °C"],
                ["Q4", f"{a['PQ4_31']/ib*1e3:.1f} mV", f"{ib:.3f} A", mw(a["PQ4_31"]),
                 pct(a["PQ4_31"]/a["pmos_31"]), f"{tj(a['PQ4_31'], 25):.0f} °C"],
                ["D1 (reverse)", "—", "—", mw(a["PD1_31"]), pct(a["PD1_31"]/(a["pmos_31"]+a["PD1_31"])), "—"],
                ["Total", "—", "—", mw(a["pmos_31"] + a["PD1_31"]), "100 %", "—"]]
        y = table(fig, 0.08, y, [0.16, 0.12, 0.12, 0.14, 0.12, 0.16], rows, row_h=0.025,
                  size=7.0, aligns=["l", "r", "r", "r", "r", "r"])
        y -= 0.018
        y = body(fig,
                 "The USB path at the same load is limited by the ORing diode, not the PMOS: VUSB is 4.639 V, "
                 "D1 drops 0.429 V and dissipates 432 mW; the 300 mΩ cable plus switch adds 0.37 W. The 5 V "
                 "source delivers 5.14 W for 4.21 W at the load, 81.9 % end-to-end (87.2 % after the cable). "
                 "The two paths are therefore 212 mW vs 432 mW of semiconductor loss at 1 A.", y, width=112, size=8.4)
        y -= 0.010
        image(fig, RES / "05C_update_battery_loss.png", [0.10, y - 0.325, 0.80, 0.315])
        caption(fig, "Battery-path semiconductor loss at the four benchmark corners (common source, as-built VUSB "
                     "bias). The 2 A / 85 °C bar is the over-limit case on page 6.", y - 0.340)
        y -= 0.385
        fig.text(0.08, y, "Why the pair loss is 147.9 mW, not 126.5 mW", fontsize=9.5,
                 fontweight="bold")
        y -= 0.018
        y = body(fig,
                 "Both SS34 diodes leak about 1 mA at 25 °C, so VUSB sits at 1.086 V instead of 0 V; Q3/Q4 see "
                 "−2.88 V instead of the −4 V of a stiff gate. That gate-bias loss is the difference: 147.9 mW "
                 "in the full two-diode sequence, 135.9 mW with one diode, 126.5 mW with a stiff gate. The "
                 "210.7 mW PMOS total is Q1 62.7, Q3 73.4 and Q4 74.5 mW.", y, width=112, size=8.2)
        footer(fig, 4)
        pdf.savefig(fig)
        plt.close(fig)

        # ============================================================ page 5
        fig = page()
        h1(fig, "4 · Maximum ambient — 2 A / 50 °C")
        c = S["seq_2A_50C"]
        y = 0.885
        y = body(fig,
                 "50 °C is the accepted ambient limit. At 2 A the battery path is already outside its comfortable "
                 "gate bias: VUSB 2.107 V, V(Load) 3.214 V, Q3/Q4 VGS −1.50 V, PMOS 1.565 W. Q4 alone is 784 mW, "
                 "which puts its first-order Tj at 148 °C — 2 °C below the 150 °C rating. The 2 A / 50 °C "
                 "battery case is therefore not a qualified operating point.", y, width=110, size=8.5)
        y -= 0.018
        ib = c["Ibatt_31"]
        rows = [["Device", "VDS", "ID", "Loss", "VGS", "Tj est."],
                ["Q1", f"{c['PQ1_31']/ib*1e3:.1f} mV", f"{ib:.3f} A", mw(c["PQ1_31"]), "−4.00 V",
                 f"{tj(c['PQ1_31'], 50):.0f} °C"],
                ["Q3", f"{c['PQ3_31']/ib*1e3:.1f} mV", f"{ib:.3f} A", mw(c["PQ3_31"]), "−1.50 V",
                 f"{tj(c['PQ3_31'], 50):.0f} °C"],
                ["Q4", f"{c['PQ4_31']/ib*1e3:.1f} mV", f"{ib:.3f} A", mw(c["PQ4_31"]), "−1.50 V",
                 f"{tj(c['PQ4_31'], 50):.0f} °C"],
                ["D1 (reverse)", "—", "—", mw(c["PD1_31"]), "—", "—"],
                ["Total", "—", "—", mw(c["pmos_31"] + c["PD1_31"]), "—", "—"]]
        y = table(fig, 0.08, y, [0.14, 0.12, 0.11, 0.13, 0.11, 0.15], rows, row_h=0.024,
                  size=7.0, aligns=["l", "r", "r", "r", "r", "r"])
        y -= 0.016
        y = body(fig,
                 "D1 on the USB path carries 2.036 A at V(Load) 3.872 V; it drops 0.413 V and dissipates 831.5 mW. "
                 "Its Tj depends on package and copper. The BOM footprint is SMC (45 °C/W), which gives 87 °C; the "
                 "same die in SMA (75–100 °C/W) gives 112–133 °C. All are below 150 °C, but the SMA cases have only "
                 "17–38 °C margin. At 1 A / 50 °C D1 is 365 mW (66–87 °C) and Q4 is 135 mW (67 °C), so 1 A / "
                 "50 °C is safe.", y, width=112, size=8.2)
        y -= 0.014

        fig.text(0.08, y, "Junction-temperature estimate at 2 A / 50 °C", fontsize=9.5, fontweight="bold")
        y -= 0.018
        rows = [["Device", "Package / RθJA", "P at 2 A / 50 °C", "Tj", "Margin to 150 °C"],
                ["Q4", "SOT-23 / 125 °C/W", mw(c["PQ4_31"]), "148 °C", "2 °C"],
                ["D1", "SMC / 45 °C/W", mw(c["PD1_56"]), "87 °C", "63 °C"],
                ["D1", "SMA / 75 °C/W", mw(c["PD1_56"]), "112 °C", "38 °C"],
                ["D1", "SMA / 100 °C/W", mw(c["PD1_56"]), "133 °C", "17 °C"]]
        y = table(fig, 0.08, y, [0.09, 0.22, 0.20, 0.12, 0.19], rows, row_h=0.022,
                  size=6.8, aligns=["l", "l", "r", "r", "r"])
        y -= 0.010
        image(fig, RES / "05C_update_thermal50.png", [0.10, y - 0.270, 0.80, 0.260])
        caption(fig, "Estimated junction temperature at the 50 °C ambient limit. Q4 is at the 150 °C rating; "
                     "D1 is safe in SMC, marginal in SMA. Blue = 1 A, red = 2 A; dashed = 150 °C limit, dotted = "
                     "50 °C ambient. RθJA is a first-order board estimate, not a thermal simulation.", y - 0.283)
        footer(fig, 5)
        pdf.savefig(fig)
        plt.close(fig)

        # ============================================================ page 6
        fig = page()
        h1(fig, "5 · Above the limit — 2 A / 85 °C (registered collapse)")
        b = S["seq_2A_85C"]
        y = 0.885
        y = body(fig,
                 "This run is outside the 50 °C limit and is retained only to register the failure mode. The "
                 "SS34 reverse leakage at 85 °C lifts the high-impedance VUSB gate node to 2.14 V. The pair's "
                 "gate-source voltage is then only ≈−1.43 V, so Q4 is no longer fully enhanced: it drops 1.46 V "
                 "at 2 A and dissipates 2.92 W. V(Load) collapses to 2.106 V and the three PMOS devices burn "
                 "3.78 W.", y, width=110, size=8.5)
        y -= 0.018
        ib = b["Ibatt_31"]
        rows = [["Device", "VDS", "ID", "Loss", "VGS", "Share", "Tj est."],
                ["Q1", f"{b['PQ1_31']/ib*1e3:.1f} mV", f"{ib:.3f} A", mw(b["PQ1_31"]),
                 "−4.00 V", pct(b["PQ1_31"]/b["pmos_31"]), f"{tj(b['PQ1_31'], 85):.0f} °C"],
                ["Q3", f"{b['PQ3_31']/ib*1e3:.1f} mV", f"{ib:.3f} A", mw(b["PQ3_31"]),
                 "−1.43 V", pct(b["PQ3_31"]/b["pmos_31"]), f"{tj(b['PQ3_31'], 85):.0f} °C"],
                ["Q4", f"{b['PQ4_31']/ib*1e3:.1f} mV", f"{ib:.3f} A", mw(b["PQ4_31"]),
                 "−1.43 V", pct(b["PQ4_31"]/b["pmos_31"]), f"{tj(b['PQ4_31'], 85):.0f} °C"],
                ["D1 (reverse)", "—", "—", mw(b["PD1_31"]), "—", "—", "—"],
                ["Total", "—", "—", mw(b["pmos_31"] + b["PD1_31"]), "—", "100 %", "—"]]
        y = table(fig, 0.08, y, [0.14, 0.11, 0.10, 0.13, 0.10, 0.09, 0.15], rows, row_h=0.024,
                  size=7.0, aligns=["l", "r", "r", "r", "r", "r", "r"])
        y -= 0.012
        warn = ("Tj is a first-order estimate: Tj = Tamb + P × 125 °C/W (SOT-23, 1 in² copper). "
                "At 2 A / 85 °C Q4 is at ≈450 °C and Q3 at ≈159 °C; the 150 °C rating is exceeded "
                "before any thermal coupling is considered.")
        warn_lines = textwrap.wrap(warn, width=112)
        wh = 0.016 + len(warn_lines) * 0.0115
        fig.add_artist(Rectangle((0.08, y - wh), 0.84, wh, transform=fig.transFigure,
                                 facecolor="#fbeeea", edgecolor="none"))
        for i, line in enumerate(warn_lines):
            fig.text(0.092, y - 0.014 - i * 0.0115, line, fontsize=7.2, color=WARN,
                     fontweight="bold")
        y -= wh + 0.012
        image(fig, RES / "05C_update_collapse.png", [0.10, y - 0.290, 0.80, 0.280])
        caption(fig, "Left: VUSB and V(Load) vs ambient temperature at 1 A and 2 A. The gate node collapses "
                     "between 25 and 55 °C and saturates near 2.6 V. Right: PMOS loss vs temperature; the 2 A "
                     "case is already 2.8 W at 55 °C.", y - 0.305)
        y -= 0.345
        fig.text(0.08, y, "USB path at 2 A / 85 °C", fontsize=9.5, fontweight="bold")
        y -= 0.018
        y = body(fig,
                 "With USB present the load is powered through D1, and the battery path is off. VUSB is 4.285 V, "
                 "V(Load) is 3.963 V, D1 drops 0.322 V and dissipates 648 mW; the 300 mΩ cable plus switch burns "
                 "1.46 W. The 5 V source delivers 10.19 W for 7.93 W at the load, 77.8 % end-to-end. USB is the "
                 "better over-limit path, but the cable is now the largest single loss and the SS34 junction is "
                 "hot.", y, width=112, size=8.2)
        y -= 0.022
        note = ("Bench note: the model's SS34 reverse leakage is a floor, so the 05C deck — which reverse-biases "
                "both D1 and D9 — underestimates VUSB. The production board holds only D1, so the VUSB divider and "
                "the Q4/Q5 gate bias are different. With real diode leakage the 50 °C failure will be worse than "
                "simulated; treat 148 °C Q4 and 87–133 °C D1 as optimistic and verify at 50 °C.")
        note_lines = textwrap.wrap(note, width=112)
        nh = 0.030 + len(note_lines) * 0.0118
        fig.add_artist(Rectangle((0.08, y - nh), 0.84, nh, transform=fig.transFigure,
                                 facecolor="#fff4e5", edgecolor="none"))
        fig.text(0.095, y - 0.015, "BENCH NOTE", fontsize=7.4, color="#b5651d",
                 fontweight="bold")
        for i, line in enumerate(note_lines):
            fig.text(0.095, y - 0.030 - i * 0.0118, line, fontsize=7.2, color=INK)
        footer(fig, 6)
        pdf.savefig(fig)
        plt.close(fig)

        # ============================================================ page 7
        fig = page()
        h1(fig, "6 · Does inverting the PMOS order help?")
        y = 0.885
        y = body(fig,
                 "The PCB pair is common source: Q3 and Q4 have their sources joined at MID1, drains at the "
                 "battery and load. The reversed pair is common drain: Q5 and Q6 have their drains joined at MID2, "
                 "sources at the battery and load. Both block current in both directions when off; the difference "
                 "is which node is the mid-point, how VGS is distributed, and which body diode faces the load.", y,
                 width=110, size=8.6)
        y -= 0.014
        rows = [["Device", "Drain", "Source", "Body diode", "Load-current path when the channel is weak"],
                ["Q3", "Q1S", "MID1", "battery → MID1 (forward)", "channel; diode is in the wrong direction for the pair"],
                ["Q4", "Load", "MID1", "Load → MID1 (reverse)", "channel only — no diode fallback"],
                ["Q5", "MID2", "Q1S", "MID2 → battery (reverse)", "channel"],
                ["Q6", "MID2", "Load", "MID2 → Load (forward)", "channel + forward body diode"]]
        y = table(fig, 0.08, y, [0.09, 0.11, 0.11, 0.22, 0.31], rows, row_h=0.024, size=6.8)
        y -= 0.012
        y = body(fig,
                 "In the one-channel order isolation, both orders are identical: 135.9 mW pair loss at 1 A and "
                 "559.3 mW at 2 A. With a stiff gate they are identical at every temperature: 126.5 mW at "
                 "1 A / 25 °C and 566.2 mW at 2 A / 85 °C. The order only separates after the gate collapses: at "
                 "50 °C both still match (165.3 / 696.2 mW); at 85 °C Q6's forward body diode keeps the reversed "
                 "pair from becoming a pure resistor.", y, width=112, size=8.4)
        y -= 0.020
        rows = [["Case", "Ref real", "Alt real", "Ref stiff", "Alt stiff", "Δ real", "V(Load) ref / alt"],
                ["1 A / 25 °C", mw(S['order_ref_1A_25C_real']['Ppair']), mw(S['order_alt_1A_25C_real']['Ppair']),
                 mw(S['order_ref_1A_25C_stiff']['Ppair']), mw(S['order_alt_1A_25C_stiff']['Ppair']), "0.0 %",
                 f"{S['order_ref_1A_25C_real']['Vload']:.3f} / {S['order_alt_1A_25C_real']['Vload']:.3f} V"],
                ["2 A / 25 °C", mw(S['order_ref_2A_25C_real']['Ppair']), mw(S['order_alt_2A_25C_real']['Ppair']),
                 mw(S['order_ref_2A_25C_stiff']['Ppair']), mw(S['order_alt_2A_25C_stiff']['Ppair']), "0.0 %",
                 f"{S['order_ref_2A_25C_real']['Vload']:.3f} / {S['order_alt_2A_25C_real']['Vload']:.3f} V"],
                ["1 A / 85 °C", mw(S['order_ref_1A_85C_real']['Ppair']), mw(S['order_alt_1A_85C_real']['Ppair']),
                 mw(S['order_ref_1A_85C_stiff']['Ppair']), mw(S['order_alt_1A_85C_stiff']['Ppair']),
                 f"−{100*(S['order_ref_1A_85C_real']['Ppair']-S['order_alt_1A_85C_real']['Ppair'])/S['order_ref_1A_85C_real']['Ppair']:.0f} %",
                 f"{S['order_ref_1A_85C_real']['Vload']:.3f} / {S['order_alt_1A_85C_real']['Vload']:.3f} V"],
                ["2 A / 85 °C", mw(S['order_ref_2A_85C_real']['Ppair']), mw(S['order_alt_2A_85C_real']['Ppair']),
                 mw(S['order_ref_2A_85C_stiff']['Ppair']), mw(S['order_alt_2A_85C_stiff']['Ppair']),
                 f"−{100*(S['order_ref_2A_85C_real']['Ppair']-S['order_alt_2A_85C_real']['Ppair'])/S['order_ref_2A_85C_real']['Ppair']:.0f} %",
                 f"{S['order_ref_2A_85C_real']['Vload']:.3f} / {S['order_alt_2A_85C_real']['Vload']:.3f} V"]]
        y = table(fig, 0.08, y, [0.11, 0.12, 0.12, 0.12, 0.12, 0.08, 0.17], rows, row_h=0.024,
                  size=6.5, aligns=["l", "r", "r", "r", "r", "r", "r"])
        y -= 0.010
        image(fig, RES / "05C_update_order.png", [0.08, y - 0.280, 0.84, 0.270])
        caption(fig, "Left: pair loss with the as-built VUSB node. The two orders are indistinguishable until the "
                     "gate node collapses; at 85 °C the common-drain pair is 21–22 % lower. Right: the 85 °C "
                     "comparison, with the percentage reduction.", y - 0.292)
        y -= 0.335
        fig.text(0.08, y, "Verdict", fontsize=9.8, fontweight="bold", color=ACCENT)
        y -= 0.018
        y = body(fig,
                 "Inverting the pair is not a loss fix. It changes nothing at the design point; at 85 °C it cuts "
                 "pair loss by about a fifth, but the pair still dissipates 2.45 W and Q6 is at ≈230 °C Tj. The "
                 "reversed order is a second-order robustness measure, not a substitute for a gate drive that "
                 "holds VGS.", y, width=112, size=8.2)
        footer(fig, 7)
        pdf.savefig(fig)
        plt.close(fig)

        # ============================================================ page 8
        fig = page()
        h1(fig, "7 · Real-life boundaries")
        y = 0.885
        y = body(fig,
                 "The 05C baseline values were already in the right range; this report quantifies how much they "
                 "matter. Cell resistance is a second-order term for semiconductor loss (the current is fixed, so "
                 "the FET loss barely moves) but a first-order term for cell-to-load efficiency. Cable resistance "
                 "is first-order for the USB path, and at 2 A it is larger than the SS34 loss. Inductance does not "
                 "change steady-state loss; it sets the 10 ms surge, the 50 ms inrush and the 60 ms back-charge.", y,
                 width=110, size=8.5)
        y -= 0.010
        image(fig, RES / "05C_update_boundaries.png", [0.08, y - 0.255, 0.84, 0.250])
        caption(fig, "Left: cell-to-load efficiency vs 18650 + wiring resistance. Right: 5 V-source-to-load "
                     "efficiency vs USB cable loop resistance, including cable and connector. The 2 A curve is the "
                     "over-limit 85 °C case; the direction is the same at 50 °C.", y - 0.268)
        y -= 0.315
        fig.text(0.08, y, "What the numbers say", fontsize=9.8, fontweight="bold")
        y -= 0.018
        y = body(fig,
                 "Cell 50 → 150 mΩ costs 2.3 points at 1 A / 25 °C (93.3 → 91.0 %) and 4.6 at 2 A / 85 °C "
                 "(52.5 → 47.9 %); PMOS loss stays at 3.77–3.78 W because the collapse sets it. Cable 150 → "
                 "450 mΩ costs 7.9 points at 1 A / 25 °C (85.5 → 77.6 %) and 13.6 at 2 A / 85 °C (84.4 → 70.8 %). "
                 "At 2 A the cable burns more than the SS34.", y, width=114, size=8.0)
        y -= 0.010
        image(fig, RES / "05C_update_transients.png", [0.05, y - 0.205, 0.90, 0.195])
        caption(fig, "Left: 10 ms button surge vs cell boundary. Middle: 50 ms USB inrush vs cable boundary. "
                     "Right: the 50 ms inrush waveform for the 150 mΩ / 0.5 µH and 450 mΩ / 1.5 µH cables at "
                     "1 A / 25 °C.", y - 0.218)
        y -= 0.245
        y = body(fig,
                 "The 10 ms surge falls 12.1 → 8.2 A as the cell boundary goes from 50 mΩ / 100 nH to "
                 "150 mΩ / 300 nH. The 50 ms inrush at 2 A / 85 °C falls 9.1 → 4.5 A over the cable range; the "
                 "60 ms back-charge at 1 A / 25 °C falls −0.50 → −0.02 A. Inductance does as much work as "
                 "resistance in the transient: a resistance-only boundary is not enough.", y, width=114, size=7.9)
        footer(fig, 8)
        pdf.savefig(fig)
        plt.close(fig)

        # ============================================================ page 9
        fig = page()
        h1(fig, "8 · Conclusions and recommendations")
        y = 0.885
        conclusions = [
            ("The normal-load benchmark is healthy.",
             "At 1 A / 25 °C the battery path is 210.7 mW of PMOS loss plus 1.3 mW of D1 leakage, 212.0 mW total; "
             "cell-to-load efficiency is 92.2 %. The USB path is 432 mW of D1 loss plus 0.37 W of cable/switch, "
             "81.9 % source-to-load. Neither is a thermal problem."),
            ("The maximum ambient is 50 °C, and 2 A at 50 °C is marginal.",
             "Q4 dissipates 784 mW at 2 A / 50 °C, a first-order Tj of 148 °C against the 150 °C rating. D1 on "
             "USB is 832 mW; with the SMC footprint (45 °C/W) its Tj is 87 °C, but the same die in SMA "
             "(75–100 °C/W) is 112–133 °C. Q4 is at the limit and D1 has 17–63 °C margin depending on package, so "
             "2 A / 50 °C needs parallel/lower-RDS FETs and an SMC D1 with copper before it can be qualified. "
             "1 A / 50 °C is safe (Q4 67 °C, D1 66–87 °C). The model's leakage is a floor and the "
             "production board has only D1, so treat these 50 °C numbers as optimistic."),
            ("2 A / 85 °C is a registered failure mode.",
             "Above the 50 °C limit the SS34 reverse leakage lifts VUSB to 2.14 V, the pair's VGS collapses to "
             "−1.43 V and the PMOS loss rises to 3.78 W. Q4 alone is 2.92 W and its first-order Tj is ≈450 °C. "
             "The run is useful as evidence, not as an operating point."),
            ("Inverting the pair is not a loss fix.",
             "With a stiff gate the two orders are identical: 126.5 mW vs 126.5 mW at 1 A / 25 °C and 566.2 mW vs "
             "566.2 mW at 2 A / 85 °C. With the real gate at 85 °C the common-drain pair is 21–22 % lower because "
             "Q6's body diode takes over, but 2.45 W and >200 °C Tj are still not acceptable. Keep the PCB order "
             "unless layout or a second-order robustness argument forces the change."),
            ("Cable resistance is a first-order USB term.",
             "150 → 450 mΩ costs 7.9 efficiency points at 1 A / 25 °C and 13.6 points at 2 A / 85 °C. At 2 A the "
             "cable burns 1.46 W, more than the 648 mW SS34. Specify the cable, not just the connector."),
            ("Cell resistance is an efficiency term, not a FET-loss term.",
             "50 → 150 mΩ costs 2.3 points at 1 A / 25 °C and 4.6 points at 2 A / 85 °C; the 2 A / 85 °C PMOS loss "
             "stays at 3.77–3.78 W because the gate collapse dominates. A 30Q with short 20 AWG leads is the right "
             "default; a protected/worn cell is the high case."),
            ("Inductance sets the transients.",
             "The 10 ms surge is 12.1 A at 100 nH and 8.2 A at 300 nH; the 50 ms inrush at 2 A / 85 °C is 9.1 A at "
             "0.5 µH and 4.5 A at 1.5 µH; the 60 ms back-charge at 1 A / 25 °C falls from −0.50 A to −0.02 A. "
             "These are package/connector stress numbers, not steady-state loss."),
        ]
        for i, (head, text) in enumerate(conclusions, 1):
            fig.text(0.08, y, f"{i}.", fontsize=7.8, color=ACCENT, fontweight="bold")
            fig.text(0.095, y, head, fontsize=8.4, fontweight="bold", color=INK)
            y -= 0.0165
            lines = textwrap.wrap(text, width=112)
            for j, line in enumerate(lines):
                fig.text(0.095, y - j * 0.0145, line, fontsize=7.8, color=INK)
            y -= len(lines) * 0.0145 + 0.006

        box_y = y - 0.135
        fig.add_artist(Rectangle((0.08, box_y), 0.84, 0.135, transform=fig.transFigure,
                                 facecolor="#eef5f8", edgecolor="none"))
        fig.text(0.095, box_y + 0.113, "RECOMMENDED NEXT STEPS", fontsize=7.4, color=ACCENT,
                 fontweight="bold")
        recs = [
            "For 1 A / 25 °C and 1 A / 50 °C: keep the common-source PCB pair; no change is justified by loss.",
            "For 2 A / 50 °C: use parallel or lower-RDS(on) FETs for Q4 and an SMC D1 with extra copper; verify "
            "Tj at 50 °C, or derate the load until Q4 and D1 have real margin.",
            "For anything above 50 °C ambient: replace the passive VUSB gate bias with an active driver that "
            "holds VGS below −2.5 V independent of diode leakage, or use a low-leakage / ideal-diode controller.",
            "Bench-verify the SS34 reverse leakage at 50 °C and the resulting VUSB; the model's 0.2 mA Isr floor "
            "is conservative, but the high-impedance node is real.",
            "If a layout change is unavoidable, common-drain is the more tolerant order at high temperature — but "
            "treat it as a robustness margin, not a thermal fix.",
        ]
        yy = box_y + 0.094
        for t in recs:
            lines = textwrap.wrap(t, width=116)
            fig.text(0.095, yy, "•", fontsize=7.6, color=ACCENT, fontweight="bold")
            for j, line in enumerate(lines):
                fig.text(0.105, yy - j * 0.0113, line, fontsize=7.1, color=INK)
            yy -= len(lines) * 0.0113 + 0.0025

        y = box_y - 0.028
        fig.text(0.08, y, "References and data", fontsize=9.5, fontweight="bold")
        y -= 0.017
        refs = [
            "schematics/05C_load_switcher_drain_source_compare/README-05C.md — deck, sequence and results.",
            "schematics/07_15V_switcher/README-15V.md and 08_15V_switcher_gpio/README-08.md — the same hot-leakage "
            "gate-collapse mechanism at 15 V.",
            "AO3401A and SS34 model notes (models/AO3401A.lib, models/SS34.lib); Samsung INR18650-30Q DCIR; "
            "USB 2.0 cable AWG tables; KiCad BOM footprint D_SMC for D9.",
            "Data: 05C_update_summary.json, 05C_update_benchmark.csv, 05C_update_order.csv, 05C_update_*.png; "
            "key raw dumps in waveforms/05C_update_*.raw.",
        ]
        for r in refs:
            lines = textwrap.wrap(r, width=118)
            for j, line in enumerate(lines):
                fig.text(0.08, y - j * 0.0118, line, fontsize=7.1, color=MUTED)
            y -= len(lines) * 0.0118 + 0.002
        footer(fig, 9)
        pdf.savefig(fig)
        plt.close(fig)

    shutil.copyfile(TMP, PDF)
    print("PDF", PDF, PDF.stat().st_size)


if __name__ == "__main__":
    build()
