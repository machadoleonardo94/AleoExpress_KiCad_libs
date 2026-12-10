#!/usr/bin/env python3
"""
fit_models.py -- generate simple LTspice models from measured / datasheet
setpoints.

Why this exists
---------------
Vendor SPICE models are not always available for low-cost parts.  For a
load-switch study we usually need only:

  * the linear-region RDS(on) vs VGS of a MOSFET, and
  * the forward IF-VF and reverse leakage of a diode.

This script fits those two simple models with NumPy only (no SciPy).

MOSFET mode
-----------
Input CSV columns (case-insensitive):

    Vgs,Vds,Id          full output-curve points (PMOS: negative values
                        are fine; the script uses magnitudes)
or
    Vgs,Rds             one RDS(on) value per gate voltage

The script groups Id-Vds points by VGS, takes the lowest-|VDS| point in
each group as the linear-region slope, and fits

    RDS(VGS) = Rd + Rs + 1 / (Kp * (|VGS| - |Vto|))

It writes an LTspice VDMOS model (p-channel) of the form used by
models/XR5P04.lib.  Capacitances are not fitted from DC data; pass them
with --ciss/--coss/--crss (datasheet values).

Diode mode
----------
Input CSV columns:

    If,Vf               forward points (A, V)

Optional reverse points can be supplied with --reverse-csv (Ir,Vr).
The script fits

    VF = N*Vt*ln(IF/Is) + IF*Rs

and adds a reverse-leakage floor Isr (default 0.2 mA).  It writes an
LTspice .model D(...) card.

Examples
--------
    python tools/fit_models.py mosfet examples/xr5p04_id_vds.csv \
        --name XR5P04 --ciss 869p --coss 94p --crss 69p \
        --vds 40 --out models/XR5P04_fit.lib

    python tools/fit_models.py diode examples/ss34_forward.csv \
        --name SS34 --cjo 250p --isr 0.2m --out models/SS34_fit.lib
"""

from __future__ import annotations

import argparse
import csv
import math
import os
import sys

import numpy as np

VT = 0.025852  # thermal voltage at 25 C


def read_csv(path: str) -> list[dict[str, float]]:
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None:
            raise SystemExit(f"{path}: empty CSV")
        # Normalise headers: strip, lower-case.
        rows = []
        for raw in reader:
            row = {}
            for k, v in raw.items():
                if k is None:
                    continue
                row[k.strip().lower()] = v.strip()
            rows.append(row)
    return rows


def col(row: dict[str, str], *names: str) -> float | None:
    for n in names:
        if n in row and row[n] not in ("", None):
            try:
                return float(row[n])
            except ValueError:
                pass
    return None


def fit_mosfet(args: argparse.Namespace) -> int:
    rows = read_csv(args.csv)
    points: list[tuple[float, float]] = []  # (|Vgs|, Rds)

    has_rds = any("rds" in r for r in rows)
    if has_rds:
        for r in rows:
            vgs = col(r, "vgs", "vg", "vgs(v)", "vgs_v")
            rds = col(r, "rds", "rds(on)", "rds_on", "rds(ohm)")
            if vgs is None or rds is None:
                continue
            points.append((abs(vgs), abs(rds)))
    else:
        # Group by VGS and use the lowest-|VDS| point as the linear slope.
        groups: dict[float, list[tuple[float, float, float]]] = {}
        for r in rows:
            vgs = col(r, "vgs", "vg")
            vds = col(r, "vds", "vd")
            idd = col(r, "id", "ids", "idrain", "id(a)")
            if vgs is None or vds is None or idd is None:
                continue
            key = round(abs(vgs), 3)
            groups.setdefault(key, []).append((abs(vds), abs(idd), abs(vgs)))
        for key, group in groups.items():
            # Ignore exact-zero VDS; take the smallest positive one.
            cand = [g for g in group if g[0] > 1e-6 and g[1] > 0]
            if not cand:
                continue
            vds, idd, _ = min(cand, key=lambda g: g[0])
            points.append((key, vds / idd))

    if len(points) < 2:
        raise SystemExit("Need at least two (Vgs, Rds) points; check the CSV headers.")

    vgs = np.array([p[0] for p in points])
    rds = np.array([p[1] for p in points])

    # RDS(on) vs VGS alone does not determine VTO uniquely: a higher VTO
    # and a higher KP can fit the same slope.  Fix VTO at the datasheet
    # threshold (default 1.6 V for the XR5P04) and fit KP and the fixed
    # series resistance.  Override with --vto for another device.
    vto = float(args.vto)
    mask = vgs > vto + 0.05
    if mask.sum() < 2:
        raise SystemExit("Need at least two RDS points with |VGS| > VTO + 0.05 V.")
    x = 1.0 / (vgs[mask] - vto)
    y = rds[mask]
    A = np.column_stack([np.ones_like(x), x])
    (a, b), *_ = np.linalg.lstsq(A, y, rcond=None)
    if a <= 0 or b <= 0:
        raise SystemExit("Fit gave a non-physical Rfixed or Kp; check the data / --vto.")
    pred = a + b * x
    err = float(np.sqrt(np.mean(((pred - y) / y) ** 2)))
    kp = 1.0 / b
    rfixed = float(a)
    rd = rfixed / 2.0
    rs = rfixed / 2.0
    ron = rfixed + 1.0 / (kp * (4.5 - vto))

    ciss = args.ciss
    coss = args.coss
    crss = args.crss
    cgs = max(ciss - crss, 10e-12)
    cgdmax = args.cgdmax if args.cgdmax is not None else max(4 * crss, 100e-12)
    cjo = args.cjo if args.cjo is not None else max(coss - crss, 50e-12)

    name = args.name
    lines = [
        f"* {name} -- fitted by tools/fit_models.py",
        f"* Input: {args.csv}",
        f"* Points: {len(points)}   RMS relative RDS error: {err*100:.2f}%",
        f"* Vto={vto:.4f} V  Kp={kp:.3f} A/V^2  Rd+Rs={rfixed*1e3:.2f} mOhm",
        f"* Capacitances from command line: Ciss={ciss*1e12:.0f} pF "
        f"Coss={coss*1e12:.0f} pF Crss={crss*1e12:.0f} pF",
        f".model {name} VDMOS(pchan",
        f"+ Rg={args.rg}",
        f"+ Rd={rd:.6g}",
        f"+ Rs={rs:.6g}",
        f"+ Vto=-{vto:.4f}",
        f"+ Kp={kp:.4f}",
        f"+ Cgdmax={cgdmax:.6g}",
        f"+ Cgdmin={crss:.6g}",
        f"+ A=1",
        f"+ Cgs={cgs:.6g}",
        f"+ Cjo={cjo:.6g}",
        f"+ M=0.5",
        f"+ Is={args.isat}",
        f"+ Rb=10m",
        f"+ ksubthres=.1",
        f"+ mfg={args.mfg}",
        f"+ Vds=-{args.vds}",
        f"+ Ron={ron:.6g}",
        f"+ Qg={args.qg})",
    ]
    text = "\n".join(lines) + "\n"
    print(text)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"Wrote {args.out}", file=sys.stderr)
    return 0


def fit_diode(args: argparse.Namespace) -> int:
    rows = read_csv(args.csv)
    pts: list[tuple[float, float]] = []
    for r in rows:
        i_f = col(r, "if", "i", "current", "if(a)")
        v_f = col(r, "vf", "v", "voltage", "vf(v)")
        if i_f is None or v_f is None:
            continue
        if i_f > 0:
            pts.append((i_f, abs(v_f)))
    if len(pts) < 2:
        raise SystemExit("Need at least two forward (If, Vf) points.")

    if_arr = np.array([p[0] for p in pts])
    vf_arr = np.array([p[1] for p in pts])

    best = None
    for n in np.arange(0.8, 2.51, 0.01):
        for rs in np.arange(0.0, 0.201, 0.001):
            vj = vf_arr - if_arr * rs
            # Is_i = If / exp(Vj/(N*Vt)); use the geometric mean.
            is_i = if_arr / np.exp(vj / (n * VT))
            isat = float(np.exp(np.mean(np.log(np.maximum(is_i, 1e-15)))))
            pred = n * VT * np.log(if_arr / isat) + if_arr * rs
            err = float(np.sqrt(np.mean((pred - vf_arr) ** 2)))
            if best is None or err < best[0]:
                best = (err, float(n), float(rs), isat)

    if best is None:
        raise SystemExit("Diode fit failed.")

    err, n, rs, isat = best

    if args.reverse_csv:
        rev = read_csv(args.reverse_csv)
        ir_vals = []
        for r in rev:
            ir = col(r, "ir", "i", "current", "ir(a)")
            if ir is not None and abs(ir) > 0:
                ir_vals.append(abs(ir))
        if ir_vals:
            args.isr = float(np.median(ir_vals))

    name = args.name
    lines = [
        f"* {name} -- fitted by tools/fit_models.py",
        f"* Input: {args.csv}",
        f"* Points: {len(pts)}   RMS VF error: {err*1e3:.2f} mV",
        model_text(name, isat, n, rs, args),
    ]
    text = "\n".join(lines) + "\n"
    print(text)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"Wrote {args.out}", file=sys.stderr)
    return 0


def model_text(name: str, isat: float, n: float, rs: float, args: argparse.Namespace) -> str:
    return (
        f".model {name} D("
        f"Is={isat:.6g} N={n:.4f} Rs={rs:.6g} Cjo={args.cjo} M=0.5 Vj=0.5 "
        f"Isr={args.isr} Nr={args.nr} Bv={args.bv} Ibv={args.ibv} tt=0 "
        f"mfg={args.mfg} type=Schottky)"
    )


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="mode", required=True)

    m = sub.add_parser("mosfet", help="fit a p-channel VDMOS model")
    m.add_argument("csv")
    m.add_argument("--name", default="PMOS")
    m.add_argument("--out")
    m.add_argument("--vto", type=float, default=1.6,
                   help="datasheet |VGS(th)| magnitude (default 1.6 V for XR5P04)")
    m.add_argument("--ciss", type=float, default=869e-12)
    m.add_argument("--coss", type=float, default=94e-12)
    m.add_argument("--crss", type=float, default=69e-12)
    m.add_argument("--cgdmax", type=float, default=None)
    m.add_argument("--cjo", type=float, default=None)
    m.add_argument("--rg", type=float, default=3.0)
    m.add_argument("--isat", type=float, default=10e-12)
    m.add_argument("--vds", type=float, default=40.0)
    m.add_argument("--qg", type=float, default=8e-9)
    m.add_argument("--mfg", default="fit")
    m.set_defaults(func=fit_mosfet)

    d = sub.add_parser("diode", help="fit a Schottky diode model")
    d.add_argument("csv")
    d.add_argument("--name", default="D")
    d.add_argument("--out")
    d.add_argument("--reverse-csv", default=None)
    d.add_argument("--cjo", type=float, default=250e-12)
    d.add_argument("--isr", type=float, default=0.2e-3)
    d.add_argument("--nr", type=float, default=4.0)
    d.add_argument("--bv", type=float, default=45.0)
    d.add_argument("--ibv", type=float, default=1e-6)
    d.add_argument("--mfg", default="fit")
    d.set_defaults(func=fit_diode)

    args = p.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
