from pathlib import Path
import textwrap, shutil
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Rectangle
from matplotlib.lines import Line2D

ROOT = Path(r"C:\Users\macha\OneDrive\Documentos\LTspice\PMOS decoupler")
RES = ROOT / "schematics" / "04_load_switcher" / "results"
PDF = ROOT / "Load decoupler and voltage source selector circuit.PDF"
TMP = ROOT / "Load decoupler and voltage source selector circuit.report_build.pdf"

PAGE = (8.27, 11.69)
INK = "#1d1d1f"
MUTED = "#55555c"
RULE = "#d8d8dd"
HEAD = "#ececf0"
ACCENT = "#1f6f8b"
plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["pdf.fonttype"] = 42
plt.rcParams["ps.fonttype"] = 42


def page():
    fig = plt.figure(figsize=PAGE, dpi=300)
    fig.patch.set_facecolor("white")
    return fig


def footer(fig, n):
    fig.text(0.08, 0.035, f"Load decoupler and voltage source selector circuit  ·  page {n}", fontsize=7.2, color=MUTED)
    fig.add_artist(Line2D([0.08, 0.92], [0.045, 0.045], transform=fig.transFigure, color=RULE, lw=0.6))


def h1(fig, text, y=0.925, size=15):
    fig.text(0.08, y, text, fontsize=size, fontweight="bold", color=INK)
    fig.add_artist(Line2D([0.08, 0.92], [y - 0.018, y - 0.018], transform=fig.transFigure, color=INK, lw=1.1))


def body(fig, text, y, width=105, size=9.0, leading=0.0165, color=INK):
    lines = textwrap.wrap(text, width=width)
    for i, line in enumerate(lines):
        fig.text(0.08, y - i * leading, line, fontsize=size, color=color)
    return y - len(lines) * leading


def table(fig, x, y_top, widths, rows, row_h=0.024, size=7.0, aligns=None):
    total = sum(widths)
    if rows:
        fig.add_artist(Rectangle((x, y_top - row_h), total, row_h, transform=fig.transFigure, facecolor=HEAD, edgecolor="none"))
    for r, row in enumerate(rows):
        yy = y_top - row_h * (r + 1)
        fig.add_artist(Line2D([x, x + total], [yy, yy], transform=fig.transFigure, color=RULE, lw=0.45))
        xx = x
        for c, cell in enumerate(row):
            ha = "right" if aligns and c < len(aligns) and aligns[c] == "r" else "left"
            tx = xx + (widths[c] - 0.0015 if ha == "right" else 0.0015)
            fig.text(tx, yy + row_h * 0.35, str(cell), fontsize=size, color=INK, ha=ha, va="center")
            xx += widths[c]
    fig.add_artist(Line2D([x, x + total], [y_top, y_top], transform=fig.transFigure, color=RULE, lw=0.45))
    fig.add_artist(Line2D([x, x + total], [y_top - row_h * len(rows), y_top - row_h * len(rows)], transform=fig.transFigure, color=RULE, lw=0.45))
    return y_top - row_h * len(rows)


def image(fig, path, bbox):
    ax = fig.add_axes(bbox)
    ax.axis("off")
    ax.imshow(plt.imread(path))


def caption(fig, text, y):
    fig.text(0.08, y, text, fontsize=7.3, color=MUTED)


def build():
    with PdfPages(TMP, metadata={
        "Title": "Load decoupler and voltage source selector circuit",
        "Author": "Simulation report",
        "Subject": "Cold start, source selector, PMOS loss, battery isolation",
    }) as pdf:
        # ---------------- page 1 ----------------
        fig = page()
        fig.text(0.08, 0.955, "SIMULATION REPORT  ·  31 OCTOBER 2026  ·  25 °C", fontsize=8, color=MUTED)
        fig.add_artist(Line2D([0.08, 0.26], [0.935, 0.935], transform=fig.transFigure, color=INK, lw=2.2))
        fig.text(0.08, 0.855, "Load decoupler and", fontsize=24, fontweight="bold", color=INK)
        fig.text(0.08, 0.800, "voltage source selector circuit", fontsize=24, fontweight="bold", color=INK)
        fig.text(0.08, 0.755, "Cold-start transient, source-selector behaviour, battery isolation and PMOS loss at 1 A", fontsize=10.2, color=MUTED)
        box_y, box_h = 0.585, 0.135
        fig.add_artist(Rectangle((0.08, box_y), 0.84, box_h, transform=fig.transFigure, facecolor="#f5f5f7", edgecolor="none"))
        fig.text(0.095, box_y + box_h - 0.022, "RESULT IN BRIEF", fontsize=7.4, color=ACCENT, fontweight="bold")
        summary = ("With R3 changed to 2.2 kΩ, the M4 latch still holds: the M4 gate is 2.68–2.74 V and the M3 gate is 0.0002 V "
                   "through the button, USB and GPIO phases. The battery-only path at 1 A drops 273.4 mW across M3 + M1 + M2. "
                   "The USB path carries 1.0049 A from the 5 V source while the PMOS switches contribute essentially zero loss. "
                   "Battery leakage before power-up is 5.408 nA; after shutdown it is 5.94 nA.")
        body(fig, summary, box_y + box_h - 0.043, width=118, size=8.7, leading=0.0145)
        fig.text(0.08, 0.505, "Benchmark conditions", fontsize=11, fontweight="bold", color=INK)
        rows = [
            ["Condition", "Value"],
            ["Ambient / initial state", "25 °C, cold start, no initial conditions"],
            ["Button", "high 10–75 ms"],
            ["GPIO", "high 20–120 ms"],
            ["USB", "plugged 50–100 ms"],
            ["Button release", "75 ms; GPIO latch holds"],
            ["USB unplug", "100 ms"],
            ["GPIO shutdown", "120 ms"],
            ["Run / load", "0–200 ms; 1 A"],
            ["Battery", "4.2 V nominal, 30 mΩ series"],
            ["R3 / D5", "2.2 kΩ / BZX84C3V3 on Button_read"],
        ]
        table(fig, 0.08, 0.480, [0.30, 0.54], rows, row_h=0.024, size=7.4, aligns=["l", "l"])
        fig.text(0.08, 0.095, "The USB source is 5 V with 50 mΩ series resistance through the S1 switch model; D1 is an SS34 Schottky. "
                              "The battery is the only source before 50 ms and after 100 ms.", fontsize=7.6, color=MUTED)
        footer(fig, 1)
        pdf.savefig(fig)
        plt.close(fig)

        # ---------------- page 2 ----------------
        fig = page()
        h1(fig, "1 · Circuit and measurement points")
        y = 0.885
        y = body(fig, "The power path is a battery “strangle” M3 in series with the back-to-back pair M1/M2. M4 is a 2N7002 that pulls "
                       "the M3/M1/M2 gate node low. The button and GPIO drive M4 through D3/D2; R3 limits the button current and D5 "
                       "clamps Button_read to 3.3 V for the MCU sense input. USB power reaches the load through D1, and the M1/M2 "
                       "gates are tied to VUSB, so the battery path turns off when USB is present.", y, width=110, size=8.8)
        y -= 0.018
        rows = [
            ["Device", "Connection / role"],
            ["M3", "AO3401A, source = V_BATT, drain = M1D, gate = M3G"],
            ["M1 / M2", "AO3401A common-source back-to-back pair; M1D / MID / Load"],
            ["M4", "2N7002, source/bulk = 0, drain = M3G, gate = N001"],
            ["D5", "BZX84C3V3, Button_read to 0; protects the MCU sense input"],
            ["R3", "2.2 kΩ, button series resistor (board value)"],
            ["D1", "SS34, VUSB to Load; USB source selector"],
        ]
        y = table(fig, 0.08, y, [0.18, 0.66], rows, row_h=0.022, size=7.2)
        y -= 0.035
        fig.text(0.08, y, "Node / current summary", fontsize=11, fontweight="bold")
        y -= 0.018
        rows = [
            ["Time", "V(Load)", "Iload", "Ibat draw", "I(VUSB)", "V(M4)", "V(M3G)"],
            ["5 ms cold", "6.69 µV", "0", "5.408 nA", "0", "41.5 µV", "4.200 V"],
            ["25 ms button+GPIO", "3.897 V", "1 A", "1.0026 A", "0", "2.7405 V", "0.000202 V"],
            ["60 ms +USB", "4.471 V", "1 A", "0.482 mA", "1.0049 A", "2.7411 V", "0.000203 V"],
            ["85 ms button off", "4.471 V", "1 A", "42.0 µA", "1.0049 A", "2.6824 V", "0.000213 V"],
            ["110 ms USB out", "3.897 V", "1 A", "1.0022 A", "0", "2.6824 V", "0.000211 V"],
            ["120 ms GPIO low", "3.897 V", "1 A", "1.0022 A", "0", "2.6824 V", "0.000211 V"],
            ["130 ms after", "2.330 V", "0.61 mA", "5.61 nA", "0", "41.5 µV", "4.1999 V"],
            ["199 ms end", "1.930 V", "0.205 µA", "5.94 nA", "0", "41.5 µV", "4.200 V"],
        ]
        y = table(fig, 0.08, y, [0.20, 0.105, 0.085, 0.105, 0.105, 0.10, 0.10], rows, row_h=0.022, size=6.7,
                  aligns=["l", "r", "r", "r", "r", "r", "r"])
        y -= 0.020
        fig.text(0.08, y, "Ibat draw is −I(V1). I(VUSB) is −I(V2). The 5 ms point is before the button is pressed, with M4 off and M3 off; "
                          "the battery is isolated. The 130/199 ms points show the output capacitor discharging after M4/M3 turn off.",
                 fontsize=7.2, color=MUTED)
        y -= 0.038
        fig.text(0.08, y, "M4 latch with R3 = 2.2 kΩ", fontsize=11, fontweight="bold")
        y -= 0.018
        rows = [
            ["State", "M4 gate", "M3 gate", "Result"],
            ["5 ms cold", "41.5 µV", "4.200 V", "M4 off, M3 off; battery isolated"],
            ["25 ms button + GPIO", "2.7405 V", "0.000202 V", "M4 on; M3/M1/M2 on"],
            ["60 ms button + GPIO + USB", "2.7411 V", "0.000203 V", "M4 on; M3 on; M1/M2 off"],
            ["85 ms GPIO latch, button released", "2.6824 V", "0.000213 V", "M4 held by GPIO; M3 on"],
            ["110 ms USB removed", "2.6824 V", "0.000211 V", "M4 held; battery path on"],
            ["130 ms GPIO low", "41.5 µV", "4.1999 V", "M4 off; M3 off; load decays"],
        ]
        table(fig, 0.08, y, [0.29, 0.12, 0.12, 0.31], rows, row_h=0.022, size=6.9, aligns=["l", "r", "r", "l"])
        footer(fig, 2)
        pdf.savefig(fig)
        plt.close(fig)

        # ---------------- page 3 ----------------
        fig = page()
        h1(fig, "2 · PMOS switch loss at 1 A")
        y = 0.885
        y = body(fig, "The battery path at 25 ms and 110 ms carries 1 A through M3, M1 and M2. The drain-source voltages and channel "
                       "currents give the individual losses below. The total is 273.4 mW at 1 A; the measured load is 3.897 V from "
                       "a 4.2 V battery, a 303 mV total drop.", y, width=110, size=8.8)
        y -= 0.022
        rows = [
            ["Device", "VDS", "ID", "Loss", "Notes"],
            ["M3 — battery strangle", "61.84 mV", "1.0021 A", "61.97 mW", "AO3401A, VGS ≈ −4.2 V"],
            ["M1 — back-to-back", "102.09 mV", "1.0021 A", "102.31 mW", "AO3401A, VGS ≈ −2.14 V"],
            ["M2 — back-to-back", "108.88 mV", "1.0021 A", "109.11 mW", "AO3401A, VGS ≈ −2.14 V"],
            ["Total PMOS", "272.80 mV", "1.0021 A", "273.39 mW", "1 A battery path"],
        ]
        y = table(fig, 0.08, y, [0.23, 0.12, 0.12, 0.12, 0.25], rows, row_h=0.023, size=7.0,
                  aligns=["l", "r", "r", "r", "l"])
        y -= 0.015
        image(fig, RES / "load_switcher_pmos_loss.png", [0.10, y - 0.31, 0.80, 0.30])
        caption(fig, "PMOS loss at 1 A. Battery path at 25/110 ms; USB path at 60/85 ms. The USB-path PMOS contribution is below 0.001 mW.", y - 0.325)
        y -= 0.365
        y = body(fig, "With USB present, M1/M2 are off because their gates are tied to VUSB; M3 is on but carries essentially no current. "
                       "The measured PMOS loss at 60/85 ms is below 0.001 mW (M3 0; M1 2.5×10−11 W; M2 1.69×10−10 W). The USB path loss "
                       "is dominated by D1, not by the PMOS switches.", y, width=110, size=8.5)
        y -= 0.008
        rows = [
            ["USB path at 60/85 ms", "Value", "Comment"],
            ["VUSB", "4.8995 V", "5 V source, S1 and 50 mΩ"],
            ["V(Load)", "4.4713 V", "1 A load"],
            ["D1 drop", "0.4282 V", "SS34 Schottky"],
            ["D1 loss", "≈0.430 W", "dominant USB-path loss"],
            ["VUSB supply current", "1.0049 A", "load + bias"],
            ["PMOS loss", "<0.001 mW", "M1/M2 off; M3 no current"],
        ]
        table(fig, 0.08, y, [0.27, 0.18, 0.39], rows, row_h=0.022, size=7.0, aligns=["l", "r", "l"])
        footer(fig, 3)
        pdf.savefig(fig)
        plt.close(fig)

        # ---------------- page 4 ----------------
        fig = page()
        h1(fig, "3 · Currents and source selection")
        y = 0.885
        y = body(fig, "Top: 1 A load current. Middle: battery current draw. Bottom: VUSB supply current. Button 10–75 ms; "
                       "GPIO 20–120 ms; USB 50–100 ms; shutdown 120 ms.", y, width=110, size=8.5)
        image(fig, RES / "load_switcher_currents_200ms.png", [0.08, 0.25, 0.84, 0.61])
        caption(fig, "Cold-start transient, 0–200 ms, 25 °C, 1 A. The load is on USB from 50–100 ms; the battery is isolated before 50 ms and after 100 ms.", 0.235)
        y = 0.185
        y = body(fig, "The source selector transfers the 1 A load to USB at 50 ms. The battery current falls from 1.0026 A to 0.482 mA at 60 ms; "
                       "the remaining battery current is the button/R3 path and M3 gate bias, not load current. After the button is released at 75 ms, "
                       "the battery current falls to 42 µA. When USB is removed at 100 ms the battery current returns to 1.0022 A and the three-PMOS "
                       "battery path carries the load again.", y, width=115, size=7.9)
        footer(fig, 4)
        pdf.savefig(fig)
        plt.close(fig)

        # ---------------- page 5 ----------------
        fig = page()
        h1(fig, "4 · Battery isolation, hold time and conclusions")
        y = 0.885
        image(fig, RES / "load_switcher_leakage_zoom_200ms.png", [0.08, 0.58, 0.84, 0.30])
        caption(fig, "Left: 5.408 nA battery draw at 5 ms, before the button. Right: after GPIO release the battery settles at 5.94 nA while the load current decays (dashed).", 0.565)
        y = 0.525
        rows = [
            ["Condition", "Battery current", "Interpretation"],
            ["5 ms, cold, before power-up", "5.408 nA", "M4 off, M3 off, load 0; battery isolated"],
            ["25 ms, battery path 1 A", "1.0026 A", "load + PMOS + bias"],
            ["60 ms, USB present", "0.482 mA", "button/R3 + M3 gate bias; load on USB"],
            ["85 ms, USB present, button released", "42.0 µA", "M3 gate bias; load on USB"],
            ["110 ms, USB removed, GPIO latch", "1.0022 A", "battery path 1 A"],
            ["130 ms, after shutdown", "5.61 nA", "M3 off; battery isolated"],
            ["199 ms", "5.94 nA", "M3 off; battery isolated"],
        ]
        y = table(fig, 0.08, y, [0.34, 0.14, 0.36], rows, row_h=0.022, size=6.9, aligns=["l", "r", "l"])
        y -= 0.022
        fig.text(0.08, y, "Circuit-only hold time", fontsize=11, fontweight="bold")
        y -= 0.020
        y = body(fig, "2000 mAh / 5.4 nA = 370,370,370 h ≈ 42,300 years. Using the 5.94 nA post-shutdown value gives ≈ 38,400 years. "
                       "Practical Li-ion self-discharge dominates: at 2–3 %/month, about 23–35 months to 50 % and 3.5–5 months to 90 %. "
                       "The BMS/protection quiescent current will usually dominate over the 5.94 nA circuit leakage.", y, width=115, size=8.0)
        y -= 0.008
        fig.text(0.08, y, "Conclusions", fontsize=11, fontweight="bold")
        y -= 0.018
        conclusions = [
            "R3 = 2.2 kΩ is acceptable: the M4 gate stays at 2.68–2.74 V while button or GPIO is high; M3G is 0.0002 V.",
            "Battery isolation is verified: 5.408 nA at 5 ms before power-up; 5.94 nA after shutdown.",
            "Battery-path PMOS loss at 1 A is 273.4 mW: M3 62.0 mW, M1 102.3 mW, M2 109.1 mW; V(Load) 3.897 V.",
            "USB-path PMOS loss is negligible (<0.001 mW); D1 dominates at ≈0.430 W.",
            "VUSB supplies 1.0049 A; the source selector transfers the load cleanly and returns it to battery at 100 ms.",
            "Circuit leakage is irrelevant to shelf life; 2–3 %/month cell self-discharge sets the practical 2–3 years to 50 %.",
        ]
        for i, t in enumerate(conclusions, 1):
            lines = textwrap.wrap(t, width=118)
            fig.text(0.08, y, f"{i}.", fontsize=7.8, color=ACCENT, fontweight="bold")
            for j, line in enumerate(lines):
                fig.text(0.095, y - j * 0.0145, line, fontsize=7.8, color=INK)
            y -= len(lines) * 0.0145 + 0.004
        footer(fig, 5)
        pdf.savefig(fig)
        plt.close(fig)

    shutil.copyfile(TMP, PDF)
    print("PDF", PDF, PDF.stat().st_size)


if __name__ == "__main__":
    build()
