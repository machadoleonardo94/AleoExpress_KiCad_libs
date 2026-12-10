"""Plots for the 05F load x temperature matrix.

Reads results/05F_matrix.csv and results/05F_summary.json and writes the
heatmaps, loss curves and the safe-operating boundary.

Usage:  python tools/make_05F_plots.py
"""
from __future__ import annotations

import csv
import json
import math
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCHEM = ROOT / "schematics" / "05F_load_and_temperatures_steps"
RES = SCHEM / "results"
os.environ.setdefault("MPLCONFIGDIR", str(RES / ".mplconfig"))

import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

plt.rcParams.update({
    "figure.dpi": 140,
    "font.size": 9,
    "axes.titlesize": 10,
    "axes.labelsize": 9,
    "axes.grid": True,
    "grid.alpha": 0.25,
    "savefig.bbox": "tight",
})

SELECTED = (0.5, 1.0, 1.5, 2.0, 2.5, 3.0)


def load_rows() -> tuple[list[dict], list[float], list[int]]:
    rows = []
    with (RES / "05F_matrix.csv").open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            for k, v in r.items():
                if k in ("case",):
                    continue
                if k in ("rail_ok", "t100", "t125", "t150", "d1_ok",
                         "safe", "rated"):
                    r[k] = str(v).lower() == "true"
                else:
                    try:
                        r[k] = float(v)
                    except (TypeError, ValueError):
                        r[k] = math.nan
            rows.append(r)
    loads = sorted({r["I"] for r in rows})
    temps = sorted({int(r["T"]) for r in rows})
    return rows, loads, temps


def grid(rows: list[dict], loads: list[float], temps: list[int],
         field: str) -> np.ndarray:
    z = np.full((len(temps), len(loads)), np.nan)
    for r in rows:
        i = loads.index(r["I"])
        j = temps.index(int(r["T"]))
        z[j, i] = r[field]
    return np.ma.masked_invalid(z)


def heat(ax, rows, loads, temps, field, title, cmap, vmin, vmax,
         levels=(), fmt="%d C", cbar_label=""):
    z = grid(rows, loads, temps, field)
    pc = ax.pcolormesh(loads, temps, z, shading="nearest", cmap=cmap,
                       vmin=vmin, vmax=vmax)
    if levels:
        cs = ax.contour(loads, temps, z, levels=list(levels),
                        colors=["white", "yellow", "red"][:len(levels)],
                        linewidths=1.1)
        ax.clabel(cs, fmt=fmt, fontsize=7)
    ax.set_xlabel("load current (A)")
    ax.set_ylabel("ambient temperature (C)")
    ax.set_title(title)
    ax.set_xticks([0.5, 1.0, 1.5, 2.0, 2.5, 3.0])
    ax.set_yticks(temps)
    cb = plt.colorbar(pc, ax=ax)
    if cbar_label:
        cb.set_label(cbar_label)
    return pc


def main() -> None:
    rows, loads, temps = load_rows()
    RES.mkdir(exist_ok=True)
    summary = json.loads((RES / "05F_summary.json").read_text(encoding="utf-8"))
    b = summary["boundaries"]

    # 1. Q4 junction temperature -----------------------------------------
    fig, ax = plt.subplots(figsize=(11.5, 4.6))
    heat(ax, rows, loads, temps, "TjQ4",
         "Q4 junction temperature (first-order, 125 C/W; clipped at 250 C)",
         "inferno", 20, 250, levels=(100, 125, 150), fmt="%d C",
         cbar_label="Tj (C)")
    fig.savefig(RES / "05F_tj_q4.png")
    plt.close(fig)

    # 2. Efficiency ------------------------------------------------------
    fig, ax = plt.subplots(figsize=(11.5, 4.6))
    z = grid(rows, loads, temps, "eff_cell") * 100
    pc = ax.pcolormesh(loads, temps, z, shading="nearest", cmap="viridis",
                       vmin=40, vmax=100)
    cs = ax.contour(loads, temps, z, levels=[70, 80, 85, 90],
                    colors="white", linewidths=0.9)
    ax.clabel(cs, fmt="%d%%", fontsize=7)
    ax.set_xlabel("load current (A)")
    ax.set_ylabel("ambient temperature (C)")
    ax.set_title("Battery-path efficiency (4.2 V cell to load)")
    ax.set_xticks([0.5, 1.0, 1.5, 2.0, 2.5, 3.0])
    ax.set_yticks(temps)
    plt.colorbar(pc, ax=ax, label="efficiency (%)")
    fig.savefig(RES / "05F_efficiency.png")
    plt.close(fig)

    # 3. Load voltage ----------------------------------------------------
    fig, ax = plt.subplots(figsize=(11.5, 4.6))
    heat(ax, rows, loads, temps, "Vload",
         "Load voltage at 31 ms (fixed sink)", "turbo", 0, 4.3,
         levels=(2.7, 3.0, 3.5), fmt="%.1f V", cbar_label="V(Load)")
    fig.savefig(RES / "05F_vload.png")
    plt.close(fig)

    # 4. D1 junction temperature ----------------------------------------
    fig, ax = plt.subplots(figsize=(11.5, 4.6))
    heat(ax, rows, loads, temps, "TjD1",
         "D1 (SS34) junction temperature on USB (45 C/W)",
         "inferno", 20, 220, levels=(100, 125, 150), fmt="%d C",
         cbar_label="Tj (C)")
    fig.savefig(RES / "05F_d1_tj.png")
    plt.close(fig)

    # 5. Q4 loss curves --------------------------------------------------
    fig, ax = plt.subplots(figsize=(9.5, 5.2))
    colors = plt.cm.plasma(np.linspace(0.05, 0.9, len(temps)))
    for t, c in zip(temps, colors):
        rs = sorted((r for r in rows if int(r["T"]) == t), key=lambda r: r["I"])
        ax.plot([r["I"] for r in rs], [r["Q4"] * 1e3 for r in rs],
                color=c, label=f"{t} C")
    ax.set_xlabel("load current (A)")
    ax.set_ylabel("Q4 loss (mW)")
    ax.set_title("Q4 conduction loss vs load, one line per ambient")
    ax.legend(ncol=3, fontsize=8)
    fig.savefig(RES / "05F_q4_loss.png")
    plt.close(fig)

    # 6. Safe-operating boundary ----------------------------------------
    fig, ax = plt.subplots(figsize=(9.5, 5.2))
    series = (
        ("max_load_safe", "safe: Tj<=100 C + rail + D1", "seagreen", "o-"),
        ("max_load_rated", "rated: Tj<=150 C + rail + D1", "darkorange", "s-"),
        ("max_load_tj150", "Q4 Tj<=150 C only", "crimson", "^--"),
        ("max_load_rail", "Vload>=2.7 V only", "steelblue", "d--"),
        ("max_load_d1", "D1 Tj<=150 C only", "purple", "v--"),
    )
    for key, label, color, style in series:
        y = [b[str(t)][key] for t in temps]
        ax.plot(temps, y, style, color=color, label=label, ms=4, lw=1.4)
    ax.fill_between(temps, 0, [b[str(t)]["max_load_safe"] for t in temps],
                    color="seagreen", alpha=0.10)
    ax.axhline(3.0, color="grey", ls=":", lw=1)
    ax.text(25.5, 3.02, "sweep ceiling 3.0 A", fontsize=7, color="grey")
    ax.set_xlabel("ambient temperature (C)")
    ax.set_ylabel("maximum load current (A)")
    ax.set_title("05F safe-operating boundary")
    ax.set_xlim(22, 98)
    ax.set_ylim(0, 3.15)
    ax.legend(fontsize=7.5, loc="center left", bbox_to_anchor=(1.01, 0.5))
    fig.savefig(RES / "05F_boundary.png")
    plt.close(fig)

    # 7. Loss breakdown at 25 C -----------------------------------------
    fig, ax = plt.subplots(figsize=(9.5, 5.2))
    xs = np.arange(len(SELECTED))
    q1 = np.array([next(r["Q1"] for r in rows
                        if int(r["T"]) == 25 and abs(r["I"] - i) < 1e-9)
                   for i in SELECTED]) * 1e3
    q3 = np.array([next(r["Q3"] for r in rows
                        if int(r["T"]) == 25 and abs(r["I"] - i) < 1e-9)
                   for i in SELECTED]) * 1e3
    q4 = np.array([next(r["Q4"] for r in rows
                        if int(r["T"]) == 25 and abs(r["I"] - i) < 1e-9)
                   for i in SELECTED]) * 1e3
    ax.bar(xs, q1, label="Q1", color="#4c72b0")
    ax.bar(xs, q3, bottom=q1, label="Q3", color="#dd8452")
    ax.bar(xs, q4, bottom=q1 + q3, label="Q4", color="#55a868")
    for x, total in zip(xs, q1 + q3 + q4):
        ax.text(x, total + 15, f"{total:.0f}", ha="center", fontsize=7)
    ax.set_xticks(xs)
    ax.set_xticklabels([f"{i:.1f} A" for i in SELECTED])
    ax.set_ylabel("loss (mW)")
    ax.set_title("Battery-path PMOS loss breakdown at 25 C")
    ax.legend()
    fig.savefig(RES / "05F_loss_breakdown_25C.png")
    plt.close(fig)

    # 8. Pass map --------------------------------------------------------
    fig, ax = plt.subplots(figsize=(9.5, 4.6))
    for r in rows:
        color = ("#2ca25f" if r["safe"] else
                 "#fdae6b" if r["rated"] else "#de2d26")
        marker = "o" if r["safe"] else ("s" if r["rated"] else "x")
        ax.scatter(r["I"], r["T"], s=22, c=color, marker=marker)
    ax.set_xlabel("load current (A)")
    ax.set_ylabel("ambient temperature (C)")
    ax.set_title("05F pass map: green safe (Tj<=100 C), orange rated "
                 "(Tj<=150 C), red fail")
    ax.set_xticks([0.5, 1.0, 1.5, 2.0, 2.5, 3.0])
    ax.set_yticks(temps)
    fig.savefig(RES / "05F_pass_map.png")
    plt.close(fig)

    # 9. Four-panel dashboard -------------------------------------------
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 8.2))
    heat(axes[0, 0], rows, loads, temps, "TjQ4",
         "Q4 junction temperature (clipped 250 C)", "inferno", 20, 250,
         levels=(100, 125, 150), fmt="%d C", cbar_label="Tj (C)")
    z = grid(rows, loads, temps, "eff_cell") * 100
    pc = axes[0, 1].pcolormesh(loads, temps, z, shading="nearest",
                               cmap="viridis", vmin=40, vmax=100)
    axes[0, 1].set_title("Battery-path efficiency")
    axes[0, 1].set_xlabel("load current (A)")
    axes[0, 1].set_ylabel("ambient (C)")
    axes[0, 1].set_xticks([0.5, 1.0, 1.5, 2.0, 2.5, 3.0])
    axes[0, 1].set_yticks(temps)
    plt.colorbar(pc, ax=axes[0, 1], label="%")
    heat(axes[1, 0], rows, loads, temps, "Vload",
         "Load voltage at 31 ms", "turbo", 0, 4.3,
         levels=(2.7, 3.0, 3.5), fmt="%.1f V", cbar_label="V")
    heat(axes[1, 1], rows, loads, temps, "TjD1",
         "D1 (SS34) junction temperature", "inferno", 20, 220,
         levels=(100, 125, 150), fmt="%d C", cbar_label="Tj (C)")
    fig.suptitle("05F load x temperature matrix", fontsize=13)
    fig.tight_layout()
    fig.savefig(RES / "05F_dashboard.png")
    plt.close(fig)

    print("wrote plots to", RES)


if __name__ == "__main__":
    main()
