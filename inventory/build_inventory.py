#!/usr/bin/env python3
"""Build the part inventory for the AleoExpress KiCad consolidation.

Read-only with respect to the libraries. Parses the catalog schematics, the
custom symbol library, the custom footprint library and the KiCad 10 stock
libraries, then writes inventory.csv / missing.md / summary.md next to this
script.

Every unresolved part gets a proposed fix (remap to a stock part, remap a
renamed footprint, or author a new one) so the list can be reviewed as a
decision, not a bug report.

Usage:  python inventory/build_inventory.py
"""
import csv
import difflib
import os
import re
from collections import Counter, defaultdict
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
PACK = REPO / "Combined_Common_Components_Pack"
SYMLIB = REPO / "symbols" / "ALeoExpress.kicad_sym"
FPLIB = REPO / "footprints" / "Aleoexpress.pretty"
OUT = Path(__file__).resolve().parent
KICAD = Path(r"C:\Program Files\KiCad\10.0\share\kicad")
STOCK_SYM = KICAD / "symbols"
STOCK_FP = KICAD / "footprints"
GITHUB = Path(r"C:\Github")

# Legacy generic symbols that duplicate a stock symbol. The catalog should use
# the stock part and carry the LCSC data in fields, not fork the symbol.
GENERIC = {
    "R_SMD_0805": "Device:R",
    "C_THT_RECT": "Device:C",
    "TestPoint": "Connector:TestPoint",
}

# settled during review: part leaves the catalog
DECISIONS = {
    ("PCM_Espressif", "ESP32-MINI-1"): "drop-part",
    ("PCM_Espressif", "ESP32-WROVER-E"): "drop-part",
}

# footprints kept on purpose for projects outside this catalog
INTENTIONAL = {
    "18650-1S", "A7670G", "DS1307", "INMP441 Chip",
    "LED-SMD_L3.5-W2.8-RD_LT2835KYCT", "MPU6050",
    "Speaker_4R_3W_35x25mm", "VQFN-HR-12_L2.5-W2.0-P0.50-BL",
    "X2QFN-10_L2.0-W1.5-P0.50-BL",
}

TOKEN = re.compile(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()]+')


def parse_sexpr(text):
    """Minimal KiCad s-expression reader. Returns nested lists of strings."""
    text = text.lstrip("\ufeff")
    stack = [[]]
    for m in TOKEN.finditer(text):
        tok = m.group(0)
        if tok == "(":
            node = []
            stack[-1].append(node)
            stack.append(node)
        elif tok == ")":
            if len(stack) > 1:
                stack.pop()
        else:
            if tok.startswith('"'):
                tok = tok[1:-1].replace('\\"', '"').replace("\\\\", "\\")
            stack[-1].append(tok)
    return stack[0][0]


def kids(node, tag):
    return [c for c in node if isinstance(c, list) and c and c[0] == tag]


def text_of(node, tag):
    k = kids(node, tag)
    return k[0][1] if k and len(k[0]) > 1 else ""


# ---------------------------------------------------------------- pack parts
class Part:
    __slots__ = ("sheet", "lib_id", "props")

    def __init__(self, sheet, lib_id, props):
        self.sheet = sheet
        self.lib_id = lib_id
        self.props = props


def load_pack():
    parts = []
    for sch in sorted(PACK.rglob("*.kicad_sch")):
        root = parse_sexpr(sch.read_text(encoding="utf-8", errors="replace"))
        for inst in kids(root, "symbol"):
            lib_id = text_of(inst, "lib_id")
            if not lib_id:
                continue
            props = {}
            for p in kids(inst, "property"):
                if len(p) >= 3:
                    props[p[1]] = p[2]
            parts.append(Part(sch.stem, lib_id, props))
    return parts


LCSC_RE = re.compile(r"^C\d{4,}$")
LCSC_FIELDS = ("LCSC", "LCSC Part", "LCSC Part Name", "SUPPLIER PART NUMBER 1",
               "Sup. Part Number", "Supplier Part")
MPN_FIELDS = ("Mfr. Part Number", "MPN", "Manufacturer Part", "Part Number",
              "PART NUMBER", "MANUFACTURER PART NUMBER", "CPN")
MFR_FIELDS = ("Manufacturer", "MF", "Mfr", "MFR")


def pick(props, fields):
    for f in fields:
        v = (props.get(f) or "").strip()
        if v and v != "~":
            return v
    return ""


def pick_lcsc(props):
    for v in props.values():
        if isinstance(v, str) and LCSC_RE.match(v.strip()):
            return v.strip()
    return pick(props, LCSC_FIELDS)


# ------------------------------------------------------------ library indexes
def lib_symbol_names(path):
    """Top-level symbol names; one tab of indentation in KiCad files."""
    try:
        txt = Path(path).read_text(encoding="utf-8", errors="replace")
    except Exception:
        return set()
    return set(re.findall(r'^\t\(symbol "([^"]+)"', txt, re.M))


def pretty_names(path):
    return {p.stem for p in Path(path).glob("*.kicad_mod")}


ALEO_SYMBOLS = lib_symbol_names(SYMLIB)

# footprints claimed by an ALeoExpress symbol, regardless of catalog use
ALEO_CLAIMED = set()
for _sym in kids(parse_sexpr(SYMLIB.read_text(encoding="utf-8", errors="replace")), "symbol"):
    for _p in kids(_sym, "property"):
        if len(_p) >= 3 and _p[1] == "Footprint" and ":" in _p[2]:
            ALEO_CLAIMED.add(_p[2].split(":", 1)[1])

# stock symbol index: name -> [lib, ...]
STOCK_INDEX = defaultdict(list)
STOCK_BY_LIB = {}
for f in STOCK_SYM.glob("*.kicad_sym"):
    names = lib_symbol_names(f)
    STOCK_BY_LIB[f.stem] = names
    for n in names:
        STOCK_INDEX[n].append(f.stem)

FP_BY_LIB = {"Aleoexpress": pretty_names(FPLIB)}
FP_EXACT = {("Aleoexpress", s): FPLIB / f"{s}.kicad_mod" for s in FP_BY_LIB["Aleoexpress"]}
FP_BY_NAME = defaultdict(list)
for s in FP_BY_LIB["Aleoexpress"]:
    FP_BY_NAME[s].append(FP_EXACT[("Aleoexpress", s)])

for d in sorted(STOCK_FP.glob("*.pretty")):
    nick = d.name[: -len(".pretty")]
    names = pretty_names(d)
    FP_BY_LIB[nick] = names
    for s in names:
        p = d / f"{s}.kicad_mod"
        FP_EXACT.setdefault((nick, s), p)
        FP_BY_NAME[s].append(p)

SKIP_DIRS = {"node_modules", ".git", "__pycache__", ".venv", "venv", "dist",
             "build", ".cache", "deepseek-harness"}


def walk_external():
    syms, pretties = [], []
    for root, dirs, files in os.walk(GITHUB):
        here = Path(root)
        if here == REPO or REPO in here.parents:
            dirs[:] = []
            continue
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for d in list(dirs):
            if d.endswith(".pretty"):
                pretties.append(here / d)
                dirs.remove(d)
        for f in files:
            if f.endswith(".kicad_sym"):
                syms.append(here / f)
    return syms, pretties


EXT_SYM_FILES, EXT_PRETTY = walk_external()
EXTERNAL_SYM = [(p, lib_symbol_names(p)) for p in EXT_SYM_FILES]

for d in EXT_PRETTY:
    nick = d.name[: -len(".pretty")]
    names = pretty_names(d)
    FP_BY_LIB.setdefault(nick, names)
    for s in names:
        p = d / f"{s}.kicad_mod"
        FP_EXACT.setdefault((nick, s), p)
        FP_BY_NAME[s].append(p)

ALL_FP_STEMS = sorted({s for names in FP_BY_LIB.values() for s in names})


def resolve_footprint(field):
    """status, path, nick, stem, note"""
    if not field:
        return "empty", None, "", "", ""
    nick, stem = field.split(":", 1) if ":" in field else ("", field)
    p = FP_EXACT.get((nick, stem))
    if p is not None and Path(p).exists():
        return "ok", Path(p), nick, stem, ""
    cands = FP_BY_NAME.get(stem, [])
    if cands:
        repo_c = [c for c in cands if FPLIB in c.parents]
        pick_c = repo_c[0] if repo_c else cands[0]
        where = "repo" if repo_c else str(pick_c.parent)
        return "renamed", pick_c, nick, stem, f"nickname '{nick}' not registered ({where})"
    return "dangling", None, nick, stem, "no such .kicad_mod"


def suggest_symbol(lib, name):
    """(proposal, basis, confidence). 'high' is safe to apply, 'review' is a guess."""
    if name in GENERIC:
        return GENERIC[name], "generic duplicate of a stock part", "high"
    if STOCK_INDEX.get(name):
        return f"{STOCK_INDEX[name][0]}:{name}", "same name in another stock library", "high"
    close = difflib.get_close_matches(name, STOCK_INDEX.keys(), n=1, cutoff=0.70)
    if close:
        c = close[0]
        return f"{STOCK_INDEX[c][0]}:{c}", "similar stock name, not equivalent", "review"
    return "", "", ""


def suggest_footprint(nick, stem):
    pool = FP_BY_LIB.get(nick) or set(ALL_FP_STEMS)
    close = difflib.get_close_matches(stem, list(pool), n=1, cutoff=0.75)
    if close:
        return f"{nick}:{close[0]}", "similar footprint in the same library"
    close = difflib.get_close_matches(stem, ALL_FP_STEMS, n=1, cutoff=0.85)
    if close:
        return close[0], "similar footprint in another library"
    return "", ""


def model_of(path):
    if not path:
        return "", "none"
    try:
        txt = Path(path).read_text(encoding="utf-8", errors="replace")
    except Exception:
        return "", "unreadable"
    m = re.search(r'\(model\s+"([^"]*)"', txt)
    if not m:
        return "", "none"
    mp = m.group(1)
    if "${" in mp:
        return mp, "variable"
    if re.match(r"^[A-Za-z]:[/\\]", mp) or mp.startswith("/"):
        return mp, "absolute"
    return mp, "relative"


# ------------------------------------------------------------------ inventory
def build():
    parts = load_pack()
    groups = {}
    for p in parts:
        lib, name = (p.lib_id.split(":", 1) + [""])[:2]
        key = (lib, name, pick(p.props, ("Value",)), pick(p.props, ("Footprint",)),
               pick_lcsc(p.props), pick(p.props, MPN_FIELDS))
        g = groups.setdefault(key, {"inst": 0, "sheets": Counter(), "props": p.props,
                                    "lib_id": p.lib_id})
        g["inst"] += 1
        g["sheets"][p.sheet] += 1

    rows = []
    for (lib, name, value, fp, lcsc, mpn), g in sorted(groups.items(),
                                                       key=lambda kv: (kv[0][0], kv[0][1], kv[0][2])):
        props = g["props"]
        if name in STOCK_BY_LIB.get(lib, ()):
            source, proposed, candidate, basis = "stock", "", "", ""
        elif name in ALEO_SYMBOLS:
            source, proposed, candidate, basis = "aleo", f"ALeoExpress:{name}", "", ""
        else:
            source = "missing"
            s, why, conf = suggest_symbol(lib, name)
            proposed = s if conf == "high" else ""
            candidate = s if conf == "review" else ""
            basis = why

        fstatus, fpath, fnick, fstem, fnote = resolve_footprint(fp)
        fproposed, fcandidate = "", ""
        if fstatus == "renamed" and fpath:
            parent = fpath.parent.name
            newnick = parent[: -len(".pretty")] if parent.endswith(".pretty") else fnick
            fproposed = f"{newnick}:{fpath.stem}"
        elif fstatus == "dangling":
            fcandidate, _why = suggest_footprint(fnick, fstem)
        model, mstatus = model_of(fpath)

        virtual = lib == "power"
        decision = DECISIONS.get((lib, name))
        if decision:
            action = decision
        elif virtual:
            action = "none"
        elif source == "missing":
            action = ("remap-symbol" if proposed else
                      "review-symbol" if candidate else "author-symbol")
        elif fstatus == "empty":
            action = "assign-footprint"
        elif fstatus == "renamed":
            action = "fix-nickname"
        elif fstatus == "dangling":
            action = "review-footprint" if fcandidate else "create-footprint"
        else:
            action = "keep"

        rows.append({
            "layer": "library" if (source != "stock" and action != "remap-symbol") else "cheatsheet",
            "lib_id": g["lib_id"],
            "symbol_lib": lib,
            "symbol_name": name,
            "symbol_source": source,
            "symbol_proposed": proposed,
            "symbol_candidate": candidate,
            "symbol_basis": basis,
            "value": value,
            "lcsc": lcsc,
            "mpn": mpn,
            "manufacturer": pick(props, MFR_FIELDS),
            "footprint_raw": fp,
            "footprint_lib": fnick,
            "footprint_name": fstem,
            "footprint_status": fstatus,
            "footprint_proposed": fproposed,
            "footprint_candidate": fcandidate,
            "footprint_note": fnote,
            "model_path": model,
            "model_status": mstatus,
            "instances": g["inst"],
            "sheets": ";".join(sorted(g["sheets"])),
            "action": action,
        })

    referenced = {r["footprint_name"] for r in rows
                  if r["footprint_name"] and r["footprint_status"] in ("ok", "renamed")}
    orphans = sorted(n for n in pretty_names(FPLIB) if n not in referenced)

    missing = [r for r in rows if r["symbol_source"] == "missing"]
    norm = lambda s: re.sub(r"[^a-z0-9]", "", (s or "").lower())
    ext_names = [(norm(n), n, p) for p, names in EXTERNAL_SYM for n in names]
    cand = defaultdict(list)
    for r in missing:
        targets = {norm(r["symbol_name"]), norm(r["mpn"])} - {""}
        for nn, n, p in ext_names:
            if nn in targets:
                cand[r["symbol_name"]].append(f"{n} ({p.relative_to(GITHUB)})")
    return rows, orphans, missing, cand, parts


def write_csv(rows):
    with (OUT / "inventory.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def write_missing(rows, orphans, missing, cand):
    L = ["# Missing and broken parts", "",
         f"- catalog rows: **{len(rows)}**  |  instances parsed: **{sum(r['instances'] for r in rows)}**",
         "", "Two confidence levels: **remap** is safe to apply, **review** is a guess "
         "that needs a human decision.", ""]

    L += ["## Symbols not in KiCad 10 stock and not in ALeoExpress", ""]

    dropped = [r for r in missing if r["action"] == "drop-part"]
    missing = [r for r in missing if r["action"] != "drop-part"]

    safe = [r for r in missing if r["symbol_proposed"]]
    guess = [r for r in missing if r["symbol_candidate"]]
    author = [r for r in missing if not r["symbol_proposed"] and not r["symbol_candidate"]]

    L += [f"### Safe remap ({len(safe)})", ""]
    if safe:
        L += ["| symbol | lib | value | LCSC | inst. | remap to | basis |", "|---|---|---|---|---:|---|---|"]
        for r in sorted(safe, key=lambda r: (r["symbol_name"], r["value"])):
            L.append(f"| `{r['symbol_name']}` | {r['symbol_lib']} | {r['value']} | {r['lcsc']} | "
                     f"{r['instances']} | `{r['symbol_proposed']}` | {r['symbol_basis']} |")
    else:
        L.append("none")
    L.append("")

    L += [f"### Needs a decision ({len(guess)})", ""]
    if guess:
        L += ["| symbol | lib | value | LCSC | inst. | candidate | why it is not safe |", "|---|---|---|---|---:|---|---|"]
        for r in sorted(guess, key=lambda r: r["symbol_name"]):
            cands = "<br>".join(cand.get(r["symbol_name"], [])[:2])
            note = r["symbol_basis"] + (f"; also found: {cands}" if cands else "")
            L.append(f"| `{r['symbol_name']}` | {r['symbol_lib']} | {r['value']} | {r['lcsc']} | "
                     f"{r['instances']} | `{r['symbol_candidate']}` | {note} |")
    else:
        L.append("none")
    L.append("")

    L += [f"### Author a new ALeoExpress symbol ({len(author)})", ""]
    if author:
        L += ["| symbol | lib | value | LCSC | sheets |", "|---|---|---|---|---|"]
        for r in sorted(author, key=lambda r: r["symbol_name"]):
            L.append(f"| `{r['symbol_name']}` | {r['symbol_lib']} | {r['value']} | {r['lcsc']} | {r['sheets']} |")
    else:
        L.append("none")
    L.append("")

    L += [f"### Removed by decision ({len(dropped)})", ""]
    if dropped:
        L += ["| symbol | lib | reason |", "|---|---|---|"]
        for r in sorted(dropped, key=lambda r: r["symbol_name"]):
            L.append(f"| `{r['symbol_name']}` | {r['symbol_lib']} | not in RF_Module; part dropped from the catalog |")
    else:
        L.append("none")
    L.append("")

    bad = [r for r in rows if r["footprint_status"] == "dangling"]
    L += ["## Footprint references that do not resolve", ""]
    if bad:
        L += ["| field | used by | inst. | proposed | confidence |", "|---|---|---:|---|---|"]
        for r in sorted(bad, key=lambda r: r["footprint_raw"]):
            if r["footprint_candidate"]:
                L.append(f"| `{r['footprint_raw']}` | `{r['symbol_name']}` | {r['instances']} | "
                         f"`{r['footprint_candidate']}` | review |")
            else:
                L.append(f"| `{r['footprint_raw']}` | `{r['symbol_name']}` | {r['instances']} | - | create new |")
    else:
        L.append("none")
    L.append("")

    renamed = [r for r in rows if r["footprint_status"] == "renamed"]
    if renamed:
        L += ["### Wrong nickname, file exists (safe)", "",
              "| field | resolves to | used by |", "|---|---|---|"]
        for r in sorted(renamed, key=lambda r: r["footprint_raw"]):
            L.append(f"| `{r['footprint_raw']}` | `{r['footprint_proposed']}` | `{r['symbol_name']}` |")
        L.append("")

    L += ["## ALeoExpress footprints no catalog part references", ""]
    claimed = [o for o in orphans if o in ALEO_CLAIMED]
    intentional = [o for o in orphans if o not in ALEO_CLAIMED and o in INTENTIONAL]
    unclaimed = [o for o in orphans if o not in ALEO_CLAIMED and o not in INTENTIONAL]
    L += [f"### Claimed by an ALeoExpress symbol ({len(claimed)})", "",
          "Not used by the catalog, but the custom library still needs them.", ""]
    L += [f"- `{o}`" for o in claimed] or ["none"]
    L += ["", f"### Kept for other projects ({len(intentional)})", "",
          "Used with generic symbols outside this catalog; keep.", ""]
    L += [f"- `{o}`" for o in intentional] or ["none"]
    L += ["", f"### Unexplained ({len(unclaimed)})", "",
          "No symbol and no decision. Review for deletion.", ""]
    L += [f"- `{o}`" for o in unclaimed] or ["none"]
    L.append("")
    (OUT / "missing.md").write_text("\n".join(L), encoding="utf-8")


def write_summary(rows, orphans, parts):
    by = lambda k: Counter(r[k] for r in rows)
    L = ["# Inventory summary", "",
         f"From {len(list(PACK.rglob('*.kicad_sch')))} pack sheets, "
         f"`symbols/ALeoExpress.kicad_sym` ({len(ALEO_SYMBOLS)} symbols), "
         f"`footprints/Aleoexpress.pretty` ({len(pretty_names(FPLIB))} footprints), "
         f"checked against KiCad **10.0.4** stock libraries.", "",
         "## Catalog", "",
         f"- distinct rows: **{len(rows)}**",
         f"- instances: **{sum(r['instances'] for r in rows)}**",
         f"- cheat-sheet rows (stock symbol): **{by('layer')['cheatsheet']}**",
         f"- library rows (custom symbol): **{by('layer')['library']}**",
         "", "## Symbol sources", ""]
    for k, v in by("symbol_source").most_common():
        L.append(f"- {k}: {v}")
    L += ["", "## Footprint resolution", ""]
    for k, v in by("footprint_status").most_common():
        L.append(f"- {k}: {v}")
    L += ["", "## 3D model paths", ""]
    for k, v in by("model_status").most_common():
        L.append(f"- {k}: {v}")
    L += ["", "## Recommended actions", ""]
    for k, v in by("action").most_common():
        L.append(f"- {k}: {v}")

    fields = Counter(k for p in parts for k in p.props)
    L += ["", "## Field-name sprawl", "",
          "| concept | spellings found | target |", "|---|---|---|"]
    groups = {
        "LCSC": [k for k in fields if "lcsc" in k.lower()],
        "MPN": [k for k in fields if re.search(r"mpn|mfr|manufacturer part|part number", k, re.I)],
        "Supplier": [k for k in fields if re.search(r"supplier|sup\.", k, re.I)],
        "Manufacturer": [k for k in fields if re.search(r"^manufacturer$|^mf$|^mfr$", k, re.I)],
    }
    for concept, names in groups.items():
        if names:
            L.append(f"| {concept} | {', '.join('`'+n+'`' for n in sorted(names))} | `{concept}` |")
    L += ["", f"Distinct property names across the pack: **{len(fields)}**.", ""]

    by_lcsc = defaultdict(set)
    for r in rows:
        if r["lcsc"]:
            by_lcsc[r["lcsc"]].add(r["value"])
    dups = {k: v for k, v in by_lcsc.items() if len(v) > 1}
    no_lcsc = [r for r in rows if not r["lcsc"]]
    L += ["## Data quality", "",
          f"- rows without an LCSC code: **{len(no_lcsc)}** of {len(rows)}"]
    if dups:
        L += ["", "One LCSC code used for several values (copy-paste risk):", "",
              "| LCSC | values |", "|---|---|"]
        for code, vals in sorted(dups.items()):
            L.append(f"| `{code}` | {', '.join(sorted(vals))} |")
    L.append("")

    L += ["## Files", "",
          "- `inventory.csv` — one row per distinct part",
          "- `missing.md` — unresolved parts with proposed fixes",
          "- `build_inventory.py` — re-runnable, read-only", ""]
    (OUT / "summary.md").write_text("\n".join(L), encoding="utf-8")


if __name__ == "__main__":
    rows, orphans, missing, cand, parts = build()
    write_csv(rows)
    write_missing(rows, orphans, missing, cand)
    write_summary(rows, orphans, parts)
    print(f"rows={len(rows)} instances={sum(r['instances'] for r in rows)} "
          f"missing_symbols={len(missing)} orphans={len(orphans)}")
    print("by action:", dict(Counter(r["action"] for r in rows)))
    print("by footprint:", dict(Counter(r["footprint_status"] for r in rows)))
    print("by source:", dict(Counter(r["symbol_source"] for r in rows)))
    print("stock symbols indexed:", len(STOCK_INDEX))
