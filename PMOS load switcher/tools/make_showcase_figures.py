"""Build the showcase charts from the generated JSON and captured waveform.

Outputs (300 dpi, transparent=False):
    showcase/figures/r13_tradeoff.png
    showcase/figures/efficiency_split.png
    showcase/figures/load_voltage_100ms.png   (with --voltage-raw PATH)
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import FuncFormatter, NullLocator

ROOT = Path(__file__).resolve().parent.parent
FIG = ROOT / "showcase" / "figures"

INK = "#1b1b1f"
MUTED = "#5c5c66"
RULE = "#dcdce3"
TEAL = "#1f6f8b"
RED = "#a33a2b"
GOLD = "#c08a3e"
GREEN = "#2f7a4f"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
    "axes.edgecolor": RULE,
    "axes.labelcolor": MUTED,
    "xtick.color": MUTED,
    "ytick.color": INK,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
})

SHIP = json.loads((ROOT / "report" / "data" / "05_combined_shipped.json").read_text())
BLEED = json.loads((ROOT / "report" / "data" / "05_combined_bleed.json").read_text())
D05 = json.loads((ROOT / "schematics" / "05D_overheating_performance_degradation"
                  / "results" / "05D_summary.json").read_text())


def bleed_tj(r1: int, model: str, t: int) -> float:
    return next(r["TjQ4"] for r in BLEED["rows"]
                if r["R1"] == r1 and r["model"] == model and r["T"] == t)


def r13_chart() -> None:
    fig, ax = plt.subplots(figsize=(6.6, 4.0), dpi=300)
    labels = ["2200 Ω  previous", "1100 Ω  rejected", "733 Ω  rejected", "470 Ω  shipped"]
    nominal = [
        next(r["TjQ4"] for r in D05["rows"]
             if r["family"] == "r1" and r["R1"] == 2200 and r["T"] == 50),
        bleed_tj(1100, "nom", 50),
        bleed_tj(733, "nom", 50),
        bleed_tj(470, "nom", 50),
    ]
    leak5 = [None, bleed_tj(1100, "leak5", 50), bleed_tj(733, "leak5", 50), bleed_tj(470, "leak5", 50)]
    y = range(len(labels))
    h = 0.34

    ax.barh([i + h / 2 for i in y], nominal, height=h, color=TEAL, zorder=3, label="nominal leakage")
    for i, v in enumerate(nominal):
        ax.text(v * 1.035, i + h / 2, f"{v:.1f} °C", va="center", ha="left",
                fontsize=10.5, color=TEAL, fontweight="bold", zorder=5)
    for i, v in enumerate(leak5):
        if v is None:
            ax.text(70, i - h / 2, "no 5× case — already 132 °C nominal", va="center",
                    ha="left", fontsize=8.2, color=RED, style="italic")
            continue
        ax.barh(i - h / 2, v, height=h, color=RED, alpha=0.88, zorder=3,
                label="5× leakage stress" if i == 1 else None)
        ax.text(v * 1.035, i - h / 2, f"{v:.0f} °C", va="center", ha="left",
                fontsize=10.5, color=RED, fontweight="bold", zorder=5)

    ax.axvline(125, color=INK, lw=1.0, ls=(0, (4, 3)), zorder=4)
    ax.text(119, 3.73, "125 °C industrial", ha="right", va="bottom", fontsize=8.3, color=INK)
    ax.axvline(150, color=RED, lw=1.0, ls=(0, (2, 2)), zorder=4)
    ax.text(158, 3.73, "150 °C rating", ha="left", va="bottom", fontsize=8.3, color=RED)

    ax.set_xscale("log")
    ax.set_xlim(60, 620)
    ax.set_ylim(-0.65, 4.05)
    ax.set_yticks(list(y))
    ax.set_yticklabels(labels, fontsize=10.5)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0f}"))
    ax.xaxis.set_minor_locator(NullLocator())
    ax.set_xlabel("first-order Q4 junction at 2 A / 50 °C ambient  (°C, log scale)", fontsize=9.5)
    ax.grid(axis="x", color=RULE, lw=0.7, zorder=0)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.tick_params(axis="both", length=0)
    ax.legend(loc="lower right", frameon=False, fontsize=9.2)
    ax.set_title("Q4 at 2 A / 50 °C — nominal vs 5× leakage",
                 loc="left", fontsize=12.2, color=INK, fontweight="bold", pad=14)
    fig.tight_layout()
    fig.savefig(FIG / "r13_tradeoff.png", dpi=300, facecolor="white")
    plt.close(fig)


def efficiency_chart() -> None:
    rows = {r["T"]: r for r in SHIP["rows"]}
    c25 = next(c for c in SHIP["corners_1A"] if c["T"] == 25)
    usb = json.loads((ROOT / "report" / "data" / "05_combined_usb_order.json").read_text())
    u = next(x for x in usb["usb"] if x["Iload"] == 1.0 and x["T"] == 25)
    battery = c25["Ptot"] * 1e3
    diode = u["Pd1"] * 1e3
    cable = 302.0  # report value at 1 A: 301 mΩ x 1.002 A^2

    fig, ax = plt.subplots(figsize=(6.4, 3.1), dpi=300)
    labels = ["Battery path\nQ1 + Q3/Q4", "USB  D9 SS34", "USB cable\n301 mΩ"]
    vals = [battery, diode, cable]
    colors = [TEAL, RED, GOLD]
    bars = ax.barh(range(3), vals, color=colors, height=0.50, zorder=3)
    for i, (b, v) in enumerate(zip(bars, vals)):
        ax.text(v + 14, i, f"{v:.0f} mW", va="center", ha="left",
                fontsize=11.5, fontweight="bold", color=colors[i])
    ax.set_yticks(range(3))
    ax.set_yticklabels(labels, fontsize=10.2)
    ax.invert_yaxis()
    ax.set_xlim(0, 780)
    ax.set_xlabel("loss at 1 A / 25 °C  (mW)", fontsize=9.5)
    ax.grid(axis="x", color=RULE, lw=0.7, zorder=0)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.tick_params(length=0)
    ax.set_title("Same 1 A / 25 °C — loss by element\n"
                 "V(Load): 3.91 V battery  ·  4.22 V USB",
                 loc="left", fontsize=10.6, color=INK, fontweight="bold", pad=10)
    fig.tight_layout()
    fig.savefig(FIG / "efficiency_split.png", dpi=300, facecolor="white")
    plt.close(fig)


def voltage_trace(raw_path: Path, out_path: Path | None = None) -> None:
    """Plot V(Load) from a shipped-25C transient raw (100 ms, 2 A)."""
    from read_ltraw import read_raw

    _, d = read_raw(raw_path)
    t = d["time"] * 1e3
    v = d["V(load)"]
    step = max(1, len(t) // 8000)
    ts, vs = t[::step], v[::step]
    if ts[-1] < t[-1]:
        ts = np.append(ts, t[-1])
        vs = np.append(vs, v[-1])

    def at(ms: float) -> float:
        return float(v[np.searchsorted(t, ms)])

    fig, ax = plt.subplots(figsize=(5.2, 2.8), dpi=300)
    ax.plot(ts, vs, color=TEAL, lw=1.6, zorder=3)
    ax.axvspan(50, 60, color=GOLD, alpha=0.13, lw=0, zorder=1)
    ax.axvline(10, color=RULE, lw=0.8, ls=(0, (2, 3)), zorder=0)
    ax.axvline(30, color=RULE, lw=0.8, ls=(0, (2, 3)), zorder=0)
    ax.axvline(70, color=RULE, lw=0.8, ls=(0, (2, 3)), zorder=0)
    ax.axvline(75, color=RULE, lw=0.8, ls=(0, (2, 3)), zorder=0)

    ax.annotate("4.20 V cap", xy=(21, at(21)), xytext=(23, 4.38),
                fontsize=8.0, color=MUTED, va="center")
    ax.annotate("3.61 V battery", xy=(31, at(31)), xytext=(34, 3.26),
                fontsize=8.0, color=TEAL, va="center",
                arrowprops=dict(arrowstyle="-", color=TEAL, lw=0.7))
    ax.annotate("3.82 V USB", xy=(55, at(55)), xytext=(56, 3.97),
                fontsize=8.0, color=GOLD, va="center")
    ax.annotate("3.49 V min", xy=(60.1, at(60.1)), xytext=(63, 3.24),
                fontsize=8.0, color=RED, va="center",
                arrowprops=dict(arrowstyle="-", color=RED, lw=0.7))
    ax.text(78, 3.56, "1 kΩ decay", fontsize=7.2, color=MUTED, style="italic")

    ax.text(55, 4.48, "USB present", ha="center", va="center", fontsize=7.3,
            color=GOLD, fontweight="bold")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 4.6)
    ax.set_xticks([0, 20, 40, 60, 80, 100])
    ax.set_yticks([0, 1, 2, 3, 4])
    ax.set_xlabel("time (ms)", fontsize=8.8)
    ax.set_ylabel("V(Load)  (V)", fontsize=8.8)
    ax.tick_params(labelsize=7.8, length=0)
    ax.grid(axis="y", color=RULE, lw=0.7, zorder=0)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.set_title("Output rail, shipped 2 A / 25 °C",
                 loc="left", fontsize=9.4, color=INK, fontweight="bold", pad=8)
    fig.tight_layout()
    fig.savefig(out_path or (FIG / "load_voltage_100ms.png"),
                dpi=300, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    r13_chart()
    efficiency_chart()
    ap = argparse.ArgumentParser()
    ap.add_argument("--voltage-raw", type=Path,
                    help="LTspice raw from shipped_25C.cir, enables the voltage trace")
    args = ap.parse_args()
    if args.voltage_raw:
        voltage_trace(args.voltage_raw)
        print("wrote", FIG / "load_voltage_100ms.png")
    print("wrote", FIG / "r13_tradeoff.png")
    print("wrote", FIG / "efficiency_split.png")
