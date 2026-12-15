"""Map the Accusize set pages to CamCraft tools.

Run: python3 -I map_accusize.py   (reads ../cache/accusize-products.json)
Writes ../accusize-inch.camtools and ../reports/accusize.json.

Three sets, 22 tools (kinds as CamCraft defines them):
- 1011-0008 corner rounding end mills -> `form_mill` with a "roundover"
  preset (the outline is the concave quarter arc of the page's radius);
- 3800-1101 Woodruff keyseat cutters -> `keyseat` (a disc head on a neck);
- 4400-6245 45-degree dovetail cutters -> `dovetail` (flank angle 45).

Everything the pages publish is used as published. A dimension a page does
not publish is ASSUMED, by the rule written next to it below, and listed in
`notes` of reports/accusize.json. Part numbers are only those on the pages:
Accusize gives the Woodruff and dovetail cutters no part number of their own,
so those names carry the SET number plus the size (and the Woodruff #).
"""
import json
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import fmt_in, frac, mm, sane, tool, write_library  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ---- assumptions (each applies only where the page is silent) -------------
# Corner rounding: the page gives radius, shank and OAL, no cutting diameter
# and no length of cut. Cutting diameter is assumed = the shank diameter,
# raised to 2R + 1/8 in where the shank is too small to hold the radius
# (CamCraft needs a flat tip of radius > 0 inside the arc). Cutting height is
# assumed = R: the arc itself and no straight land above it.
RO_MIN_FLAT = 1 / 8        # in: 2R + this is the least assumed diameter
# Woodruff: no OAL and no neck on the page (1/2 in straight shank only).
# OAL is assumed 2-1/8 in, the OAL Accusize publishes for its similar
# 3/8-in-shank dovetail cutters. CamCraft's keyseat head sits on a neck
# narrower than the head, so where the 1/2 in shank is not under the head
# (head 1/2 in or less) the neck is assumed head diameter - 1/16 in.
WR_OAL = 2.125             # in
WR_SHANK = 0.5             # in, published
WR_NECK_REL = 1 / 16       # in under the head diameter
# Dovetail: published numbers are used as is, except the neck: CamCraft's
# dovetail law needs the neck no wider than the top of the flank, and the
# page's shanks are wider than that (see map_dovetail).
DT_ANGLE = 45.0


def clean_q(s):
    return s.replace("''", "").replace("″", "").replace('"', "").strip()


def f_in(s):
    return frac(clean_q(s))


def mm_floor(x_in):
    """inches -> mm, floored to the micron (never above the stated number)."""
    return math.floor(x_in * 25.4 * 1e6) / 1e6


def map_roundover(p):
    tools, notes, unmapped = [], [], []
    ls = p["description_lines"]
    i = next(k for k, l in enumerate(ls) if l.lower().startswith("set includes"))
    in_set = set(re.findall(r"\b1011-\d{4}\b", ls[i + 1]))
    tb = next(t for t in p["tables"] if t[0][0] == "Item")
    for row in tb[1:]:
        pn, r_s, sh_s, oal_s = row[:4]
        if pn not in in_set:
            unmapped.append({"url": p["url"], "sku": pn, "reason":
                             "listed in the page's size table but not in the 8-piece set's 'Set includes' line"})
            continue
        R, shank, oal = f_in(r_s), f_in(sh_s), f_in(oal_s)
        if None in (R, shank, oal):
            unmapped.append({"url": p["url"], "sku": pn, "reason": "radius, shank or OAL not a clean number"})
            continue
        D = max(shank, 2 * R + RO_MIN_FLAT)
        pr_mm = round(mm(D / 2 - R), 6)
        r_mm = round(mm(R), 6)
        d_mm = round(2 * (pr_mm + r_mm), 6)
        t = tool("form_mill", d_mm, r_mm, mm(shank), mm(oal), None, tool_mat="hss", center_cutting=False)
        t["form"] = {"preset": {"kind": "roundover", "radius": r_mm, "pilot_radius": pr_mm, "height": r_mm}}
        n = [f"assumed: cutting diameter {fmt_in(D)} in (page gives radius, shank and OAL only; "
             f"diameter = shank, or 2R + 1/8 in where the shank cannot hold the radius)",
             f"assumed: length of cut = radius {fmt_in(R)} in (the arc only; no LOC published)",
             "assumed: flute count not published; flutes left unset"]
        name = f'Accusize {pn} R{fmt_in(R)}" corner rounding HSS shank {fmt_in(shank)}" OAL {fmt_in(oal)}"'
        tools.append((name, t, n))
    return tools, unmapped


def map_woodruff(p):
    tools, unmapped = [], []
    ls = p["description_lines"]
    listed = []  # (number, dia, width) from the page's set list
    for l in ls:
        m = re.match(r"^(\d{3})\s+(\S+?)\s*x\s*(\S+?)\s*$", clean_q(l).replace("'", ""))
        if m:
            listed.append((m.group(1), f_in(m.group(2)), f_in(m.group(3))))
    tb = next(t for t in p["tables"] if t[0][0] == "Specification")
    spec = []  # (number, dia, width) from the page's cutting-parameter table
    for row in tb[1:]:
        m = re.fullmatch(r"(\d{3})#", row[0])
        d, w = (f_in(x) for x in row[1].split("*"))
        spec.append((m.group(1), d, w))
    key = lambda x: (x[1], x[2])  # noqa: E731
    if sorted(map(key, listed)) != sorted(map(key, spec)) or len(spec) != 10:
        raise SystemExit("Woodruff: the set list and the table do not hold the same ten sizes")
    list_no = {key(x): x[0] for x in listed}
    for no, d, w in sorted(spec, key=lambda x: (x[1], x[2])):
        neck = WR_SHANK if WR_SHANK < d - 1e-9 else d - WR_NECK_REL
        n = [f"assumed: overall length {fmt_in(WR_OAL)} in (no OAL published)",
             "assumed: flute count not published; flutes left unset"]
        if neck != WR_SHANK:
            n.append(f"assumed: neck {fmt_in(neck)} in (page gives only the 1/2 in shank, which is not under a "
                     f"{fmt_in(d)} in head; CamCraft's keyseat neck must be narrower than the head)")
        if list_no[(d, w)] != no:
            n.append(f"page's set list numbers this {fmt_in(d)} x {fmt_in(w)} in size #{list_no[(d, w)]}; "
                     f"its cutting-parameter table numbers it #{no}; the table's number is used (sizes agree)")
        t = tool("keyseat", mm(d), mm(w), mm(neck), mm(WR_OAL), None, tool_mat="hss", center_cutting=False)
        name = f'Accusize 3800-1101 #{no} Woodruff {fmt_in(d)}" x {fmt_in(w)}" HSS shank {fmt_in(WR_SHANK)}"'
        tools.append((name, t, n))
    return tools, unmapped


def map_dovetail(p):
    tools, unmapped = [], []
    tb = next(t for t in p["tables"] if t[1][0] == "4400-6245")
    rows = [tb[1]] + tb[2:]
    rows[0] = rows[0][1:]  # first data row carries the item number in its first cell
    for size_s, w_s, sh_s, oal_s, ang_s in (r[:5] for r in rows):
        D, w, shank, oal = f_in(size_s), f_in(w_s), f_in(sh_s), f_in(oal_s)
        ang = frac(ang_s.replace("°", ""))
        if None in (D, w, shank, oal, ang) or ang != DT_ANGLE:
            unmapped.append({"url": p["url"], "sku": "4400-6245", "reason": f"row {size_s} not clean / not 45 deg"})
            continue
        n = ["assumed: flute count not published; flutes left unset"]
        # CamCraft's dovetail: radius falls by (height / tan(angle)) up the flank
        # and the neck must be no wider than that top.
        top_d = D - 2 * w / math.tan(math.radians(ang))
        neck = shank
        if shank > top_d - 1e-9:
            neck = mm_floor(top_d) / 25.4
            n.append(f"neck written {neck * 25.4:.4f} mm ({fmt_in(top_d)} in, the width of the flank top), NOT the "
                     f"page's {fmt_in(shank)} in shank: CamCraft refuses a dovetail whose neck is wider than the "
                     f"top of its flank, and this cutter's shank is. The model understates the real shank.")
        t = tool("dovetail", mm(D), mm(w), neck * 25.4, mm(oal), None, tip_angle=ang, tool_mat="hss",
                 center_cutting=False)
        name = (f'Accusize 4400-6245 {ang:g}deg dovetail {fmt_in(D)}" x {fmt_in(w)}" HSS RH Weldon shank '
                f'{fmt_in(shank)}" OAL {fmt_in(oal)}"')
        tools.append((name, t, n))
    return tools, unmapped


def main():
    data = json.load(open(os.path.join(ROOT, "cache", "accusize-products.json")))
    by = {p["set_sku"]: p for p in data["products"]}
    entries, unmapped, notes, kinds, sets = [], [], [], {}, {}
    for sku, fn in (("1011-0008", map_roundover), ("3800-1101", map_woodruff), ("4400-6245", map_dovetail)):
        ts, um = fn(by[sku])
        unmapped += um
        sets[sku] = len(ts)
        for name, t, n in ts:
            if not sane(t):
                raise SystemExit(f"fails sanity: {name} {t}")
            entries.append((name, t))
            kinds[t["kind"]] = kinds.get(t["kind"], 0) + 1
            notes.append({"name": name, "notes": n})
    n = write_library(os.path.join(ROOT, "accusize-inch.camtools"), entries)
    os.makedirs(os.path.join(ROOT, "reports"), exist_ok=True)
    json.dump({"products": len(data["products"]), "written": n, "sets": sets, "kinds": kinds,
               "unmapped": unmapped, "notes": notes, "fetch_stats": data["stats"],
               "source": {p["set_sku"]: p["url"] for p in data["products"]}},
              open(os.path.join(ROOT, "reports", "accusize.json"), "w"), indent=1)
    print("accusize:", len(data["products"]), "pages,", n, "written", sets, kinds, len(unmapped), "unmapped")


if __name__ == "__main__":
    main()
