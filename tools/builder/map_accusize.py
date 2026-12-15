"""Map the Accusize product pages to CamCraft tools.

Run: python3 -I map_accusize.py   (reads ../cache/accusize-products.json)
Writes ../accusize-inch.camtools, ../accusize-metric.camtools and
../reports/accusize.json (counts, skipped pages, every unmapped row and why,
duplicates dropped, every assumption).

Kinds written (as CamCraft defines them): end_mill, ball_nose, bull_nose,
drill, taper (countersinks as a cone; center drills as a flat-tip 60 deg
cone), tap, reamer, form_mill (corner rounding and radius cutters),
keyseat (Woodruff), dovetail.

Rules (the README's "How they were made"):
- every number comes from the page's own spec table or text. A number a page
  does not publish is ASSUMED by a rule written beside the code below, and
  every tool that uses one carries it as an "assumed: ..." line in its
  `notes` key (and in reports/accusize.json);
- part numbers are only those on the pages. Where a set page lists sizes but
  no number per size, the tool is named by the SET number plus the size and
  its `part_number` is the set number;
- a tool listed twice (a set member and a single item) is written once:
  by part number where the set page names its members, else by identical
  published dimensions, material and coating (the single item wins);
- inch-sized tools go to accusize-inch, mm-sized tools to accusize-metric.
"""
import json
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import fmt_in, frac, mm, sane, tool, write_library  # noqa: E402
from drill_sizes import LETTER, NUMBER, jobber_inch, jobber_metric  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://accusizetools.com/products/"

# ---- assumptions (each applies only where the page is silent) -------------
# Woodruff: no OAL and no neck on the page (1/2 in straight shank only).
# OAL is assumed 2-1/8 in, the OAL Accusize publishes for its similar
# 3/8-in-shank dovetail cutters. CamCraft's keyseat head sits on a neck
# narrower than the head, so where the 1/2 in shank is not under the head
# (head 1/2 in or less) the neck is assumed head diameter - 1/16 in.
WR_OAL = 2.125
WR_SHANK = 0.5
WR_NECK_REL = 1 / 16
DT_OAL_NONE = None
# Drill sets that give sizes but no lengths: the B94.11M (inch) / ISO 235
# (metric) jobber flute and overall lengths in drill_sizes.py, the same
# series drills-inch / drills-metric already use. Number and letter sizes
# take their diameters from the same file.
# A tap whose page gives no shank: shank assumed = major diameter.
# Numbered tap sizes (#2 ... #12): major diameter = 0.060 + 0.013 N inch,
# the defining formula of the numbered series (the page gives only "2-56NC").
# A center drill: modelled as CamCraft's flat-tip chamfer cone (included
# angle 60 as the page says) from the drill diameter out to the body
# diameter; the real drill's pilot length is not published and not modelled.
CENTER_ANGLE = 60.0
# Corner rounding / radius cutters: pilot (core) radius = D/2 - R, the
# arc's centre height as CamCraft's preset draws it.

KIND_WORD = {"end_mill": "end mill", "ball_nose": "ball nose", "bull_nose": "bull nose"}


# ---- parsing helpers ------------------------------------------------------
def clean_q(s):
    return s.replace("''", "").replace("″", "").replace('"', "").replace("”", "").strip()


def L(s, unit="in"):
    """A length cell -> millimetres, or None when the cell is not a clean number.
    A bare number is taken in `unit`; an 'mm' suffix always means mm."""
    if s is None:
        return None
    s = re.sub(r"\s*/\s*", "/", clean_q(s))   # the pages sometimes print "1 /8"
    if s in ("", "-", "—", "–", "N/A", "n/a"):
        return None
    if s.lower().endswith("mm"):
        v = frac(s[:-2])
        return None if v is None else round(v, 6)
    v = frac(s)
    if v is None:
        return None
    return round(v, 6) if unit == "mm" else mm(v)


def cell(row, i):
    return row[i].strip() if i is not None and i < len(row) else ""


def colmap(header, spec):
    out = {}
    for k, rx in spec.items():
        out[k] = next((i for i, h in enumerate(header) if re.search(rx, h, re.I)), None)
    return out


def dlabel(d_mm, system):
    return f'{fmt_in(d_mm / 25.4)}"' if system == "inch" else f"{d_mm:g}mm"


def mat_word(m):
    return {"hss": "HSS", "cobalt": "M42 cobalt", "m35": "M35 cobalt", "carbide": "carbide"}[m]


def is_mm_text(*cells):
    return any(re.search(r"\dmm\b", c.lower()) for c in cells)


class Ctx:
    def __init__(self):
        self.recs = []          # candidate tools
        self.unmapped = []      # {handle, row, reason}
        self.skipped_pages = []  # {handle, reason}
        self.page_counts = {}

    def add(self, **r):
        r.setdefault("notes", [])
        self.recs.append(r)
        self.page_counts[r["handle"]] = self.page_counts.get(r["handle"], 0) + 1

    def skip_row(self, handle, row, reason):
        self.unmapped.append({"page": handle, "row": row, "reason": reason})

    def skip_page(self, handle, reason):
        self.skipped_pages.append({"page": handle, "reason": reason})


def finish(ctx, page, family, system, name, t, pn, own_pn, notes, extra_sig=()):
    sig = (t["kind"], t["diameter"], t["flute_len"], t["shank_d"], t["shank_len"], t.get("flutes"),
           t.get("tool_material"), t.get("corner_r"), t.get("tip_angle"), t.get("coating"), t.get("pitch"),
           t.get("tip_diameter", 0)) + tuple(extra_sig)
    ctx.add(handle=page["handle"], family=family, system=system, name=name, t=t, pn=pn, own_pn=own_pn,
            notes=notes, sig=sig, url=page["url"])


def stamp(t, page, pn, coating, notes, **extra):
    t["vendor"] = "Accusize"
    if pn:
        t["part_number"] = pn
    if coating:
        t["coating"] = coating
    n = list(notes) + [f"source: accusizetools.com/products/{page['handle']}"]
    t["notes"] = "; ".join(n)
    t.update({k: v for k, v in extra.items() if v})
    return t


def page_text(page):
    return " ".join(page["description_lines"] + page["ld_description_lines"] + [page["title"]]).lower()


# ---- end mills, ball nose, bull nose (HSS / cobalt / carbide) ---------------
MILL_COLS = {"item": r"^(item|accusize\s*(item|sku))", "dia": r"^(dia\.?|d1 |\(d\) |cutting dia|d1|d$)",
             "shank": r"shank|shk|^d2|\(d\) shank|^\(d\)\s*shank", "loc": r"flute length|flt\.? length|loc|\(i\)|flute length \(h\)",
             "oal": r"^(oal|o\.?a\.?l|overall|oaverall|\(l\) oal|oal )|overall length", "flutes": r"^(flute|fl|flute no\.?)$",
             "cr": r"corner rad|\(r\)", "coat": r"^coating"}


def mill_page(ctx, page, c):
    h = page["handle"]
    tb = c.get("table", 0)
    tbl = page["tables"][tb]
    cm = colmap(tbl[0], c.get("cols", MILL_COLS))
    ptxt = page_text(page)
    cc = bool(re.search(r"cent(er|re)[ -]cutting", ptxt))
    for row in tbl[1:]:
        pn = cell(row, cm.get("item"))
        unit = c.get("unit", "in")
        dtxt = cell(row, cm["dia"])
        if unit == "in" and is_mm_text(dtxt):
            unit = "mm"
        D = L(dtxt, unit)
        sh, loc, oal = L(cell(row, cm["shank"]), unit), L(cell(row, cm["loc"]), unit), L(cell(row, cm["oal"]), unit)
        z = c.get("flutes")
        if cm.get("flutes") is not None:
            zt = cell(row, cm["flutes"])
            z = int(zt) if zt.isdigit() else z
        if None in (D, sh, loc, oal):
            miss = [n for n, v in (("diameter", D), ("shank", sh), ("length of cut", loc), ("OAL", oal)) if v is None]
            ctx.skip_row(h, row, "not published or not a clean number: " + ", ".join(miss))
            continue
        if loc > oal + 1e-9:
            ctx.skip_row(h, row, "length of cut is longer than OAL")
            continue
        kind = c["kind"]
        cr = 0.0
        if cm.get("cr") is not None:
            crv = L(cell(row, cm["cr"]), unit)
            if crv:
                cr = crv
        if kind == "ball":
            ck, cr = "ball_nose", D / 2
        elif cr > 0:
            ck = "bull_nose"
        else:
            ck = "end_mill"
        if cr > D / 2 + 1e-9:
            ctx.skip_row(h, row, "corner radius is more than half the diameter")
            continue
        coating = c.get("coating")
        if cm.get("coat") is not None and cell(row, cm["coat"]):
            coating = cell(row, cm["coat"])
        notes = list(c.get("notes", []))
        if not cc:
            notes.append("assumed: centre cutting not stated on the page; written non-centre-cutting (the safe side)")
        if z is None:
            notes.append("assumed: flute count not published; flutes left unset")
        t = tool(ck, D, loc, sh, oal, z, corner_r=cr, tool_mat=c["tool_mat"] if c["tool_mat"] != "cobalt" else "hss",
                 center_cutting=cc)
        system = "metric" if unit == "mm" else "inch"
        own = bool(pn)
        label = pn if own else f"set {c['set_no']}"
        zs = f"{z}FL " if z else ""
        crs = f" R{dlabel(cr, system)}" if ck == "bull_nose" else ""
        name = (f"Accusize {label} {dlabel(D, system)} {zs}{KIND_WORD[ck]}{crs} {c.get('desc', '')}"
                f"{mat_word(c['tool_mat'])}{' ' + coating if coating else ''} LOC {dlabel(loc, system)} "
                f"OAL {dlabel(oal, system)}").replace("  ", " ")
        stamp(t, page, pn or c.get("set_no"), coating, notes)
        finish(ctx, page, c["fam"], system, name, t, pn or c.get("set_no"), own, notes, extra_sig=(c["tool_mat"],))


MILLS = {
    "h-s-s-end-mills-tin-coated-4-flute": dict(fam="hss end mill", tool_mat="hss", kind="end", coating="TiN",
                                               cols=dict(MILL_COLS, item=r"^item")),
    "1810-0100": dict(fam="hss end mill", tool_mat="hss", kind="end", coating="TiN", set_no="1810-0100"),
    "1810-0104": dict(fam="hss end mill", tool_mat="hss", kind="end", coating="TiN", set_no="1810-0104", unit="mm"),
    "1822-0206": dict(fam="hss end mill", tool_mat="hss", kind="end", set_no="1822-0206"),
    "m42-8-cobalt-roughing": dict(fam="cobalt end mill", tool_mat="cobalt", kind="end", desc="roughing ",
                                  notes=["M42 8% cobalt written as HSS (CamCraft has HSS and carbide); standard tooth roughing form"]),
    "standard-tooth-tialn": dict(fam="cobalt end mill", tool_mat="cobalt", kind="end", desc="roughing ", coating="TiAlN",
                                 notes=["M42 8% cobalt written as HSS (CamCraft has HSS and carbide); standard tooth roughing form"]),
    "fine-tooth-tialn": dict(fam="cobalt end mill", tool_mat="cobalt", kind="end", desc="fine-tooth roughing ", coating="TiAlN",
                             notes=["M42 8% cobalt written as HSS (CamCraft has HSS and carbide); fine tooth roughing form"]),
    "m42-8-premium-cobalt": dict(fam="cobalt end mill", tool_mat="cobalt", kind="end",
                                 notes=["M42 8% cobalt written as HSS (CamCraft has HSS and carbide)"]),
    "m42-hss-8-cobalt-finishing": dict(fam="cobalt end mill", tool_mat="cobalt", kind="end", flutes=4, coating="TiAlN",
                                       desc="finishing ", notes=["M42 8% cobalt written as HSS (CamCraft has HSS and carbide)"]),
    "2-flute-single-end-solid-carbide": dict(fam="carbide end mill", tool_mat="carbide", kind="end", flutes=2,
                                             coating="Titanium Nitrochloride (as the page words it)"),
    "4-flute-single-end-micrograin": dict(fam="carbide end mill", tool_mat="carbide", kind="end", flutes=4,
                                          coating="Titanium Nitrochloride (as the page words it)"),
    "4-flute-double-end-solid-carbide": dict(fam="carbide end mill", tool_mat="carbide", kind="end", flutes=4,
                                             notes=["double-ended cutter modelled as one end"]),
    "tialn-coated-micrograin-solid-carbide": dict(fam="carbide end mill", tool_mat="carbide", kind="end", coating="TiAlN",
                                                  cols=dict(MILL_COLS, item=r"^item#?$")),
    "2-flute-carbide-tipped-end-mills-for-aluminum": dict(fam="carbide end mill", tool_mat="carbide", kind="end", flutes=2,
                                                          notes=["carbide TIPPED (brazed), written as carbide"]),
    "1-2-dia-x-3-depth-double-flute-extra-long-straight-router-bit": dict(fam="router bit", tool_mat="carbide", kind="end", flutes=2,
        desc="router bit ", notes=["carbide TIPPED router bit, written as a flat end mill in carbide"]),
    "bottom-cutting-dia-double-flute-carbide-tipped-cleaning-bottom-router-bit": dict(fam="router bit", tool_mat="carbide", kind="end",
        flutes=2, desc="bottom-cleaning router bit ", notes=["carbide TIPPED router bit, written as a flat end mill in carbide"]),
}
for _h, _title, _fl, _cr, _co, _kind in (
        ("gorilla-3-flute-square-end-zrn", "Gorilla Silverback", 3, False, "ZrN", "end"),
        ("gorilla-4-flute-radius-end-tialn", "Gorilla Primate", 4, True, "TiAlN", "end"),
        ("gorilla-4-flute-square-end-gms2", "Gorilla Yeti", 4, False, None, "end"),
        ("gorilla-4-flute-square-end-gmx", "Gorilla", 4, False, None, "end"),
        ("gorilla-4-flute-square-end-tialn", "Gorilla", 4, False, "TiAlN", "end"),
        ("gorilla-6-flute-ballnose-end-mills-inch", "Gorilla Kong", 6, False, None, "ball"),
        ("gorilla-6-flute-ballnose-end-mills-metric", "Gorilla Kong", 6, False, None, "ball"),
        ("gorilla-7-flute-square-wtf-coated", "Gorilla Baboon", 7, False, "WTF", "end"),
        ("gorilla-7-flute-square-wtf-gms", "Gorilla Baboon", 7, True, None, "end")):
    MILLS[_h] = dict(fam="carbide end mill", tool_mat="carbide", kind=_kind, flutes=_fl, coating=_co,
                     cols=dict(MILL_COLS, item=r"accusize", loc=r"^loc", oal=r"^oal", shank=r"^d2|shank dia"),
                     notes=["made in USA solid carbide; vendor SKU per the page's Gorilla Mill column"])


def find_cfg(table, handle):
    for k, v in table.items():
        if handle.startswith(k):
            return v
    return None


# ---- corner rounding / radius cutters (form_mill) ---------------------------
def form_tool(R, D, shank, oal, height, preset, z, mat="hss"):
    pr = round(D / 2 - R, 6)
    t = tool("form_mill", D, height, shank, oal, z, corner_r=R, tool_mat=mat, center_cutting=False)
    t["form"] = {"preset": {"kind": preset, "radius": round(R, 6), "pilot_radius": pr, "height": round(height, 6)}}
    return t


def corner_rounding(ctx, page):
    h = page["handle"]
    tbl = page["tables"][0]
    cm = colmap(tbl[0], {"item": r"^item", "R": r"^radius", "sh": r"^shank dia", "D": r"cutt?er dia", "oal": r"^oal",
                         "fl": r"^flute length"})
    for row in tbl[1:]:
        pn = cell(row, cm["item"])
        R, sh, D, oal, fl = (L(cell(row, cm[k])) for k in ("R", "sh", "D", "oal", "fl"))
        if None in (R, sh, D, oal, fl) or not pn:
            ctx.skip_row(h, row, "a needed number is missing")
            continue
        if D / 2 - R <= 0 or fl < R - 1e-9:
            ctx.skip_row(h, row, "radius is not inside the cutter diameter, or the flute is shorter than the radius")
            continue
        n = ["assumed: CamCraft's corner-rounding form is one concave quarter arc of the radius (core radius D/2 - R, "
             "cutting height = the page's flute length); the page's small-end diameter is not used"]
        t = form_tool(R, D, sh, oal, fl, "roundover", None)
        name = f'Accusize {pn} R{dlabel(R, "inch")} corner rounding HSS cutter {dlabel(D, "inch")} shank {dlabel(sh, "inch")} OAL {dlabel(oal, "inch")}'
        stamp(t, page, pn, None, n + ["flute count not published; flutes left unset"])
        finish(ctx, page, "corner rounding", "inch", name, t, pn, True, n)


def corner_rounding_set(ctx, page):
    """1011-0004 (no member numbers) and 1011-0008 (members listed by number)."""
    h = page["handle"]
    tbl = page["tables"][0]
    if h.startswith("1011-0008"):
        ls = page["description_lines"]
        i = next(k for k, l in enumerate(ls) if l.lower().startswith("set includes"))
        members = set(re.findall(r"\b1011-\d{4}\b", ls[i + 1]))
        ctx.set_members = getattr(ctx, "set_members", {})
        ctx.set_members["1011-0008"] = members
        ctx.skip_page(h, "set page: its 8 members are written from the single-item page (hss-corner-rounding-end-mills) "
                         "by part number, with the cutter diameter and flute length that page publishes")
        return
    cm = colmap(tbl[0], {"R": r"^radius", "sh": r"^shank", "D": r"^cutting dia", "oal": r"overall"})
    for row in tbl[1:]:
        R, sh, D, oal = (L(cell(row, cm[k])) for k in ("R", "sh", "D", "oal"))
        if None in (R, sh, D, oal):
            ctx.skip_row(h, row, "a needed number is missing")
            continue
        n = ["assumed: cutting height = the radius R (the arc only); flute count and the page's per-size part numbers not published",
             "assumed: CamCraft's corner-rounding form is one concave quarter arc of the radius (core radius D/2 - R)"]
        t = form_tool(R, D, sh, oal, R, "roundover", None)
        name = f'Accusize set 1011-0004 R{dlabel(R, "inch")} corner rounding HSS cutter {dlabel(D, "inch")} shank {dlabel(sh, "inch")} OAL {dlabel(oal, "inch")}'
        stamp(t, page, "1011-0004", None, n)
        finish(ctx, page, "corner rounding", "inch", name, t, "1011-0004", False, n)


def radius_cutters(ctx, page):
    h = page["handle"]
    concave = "concave" in h
    tbl = page["tables"][0]
    cm = colmap(tbl[0], {"item": r"^item", "R": r"^radius", "D": r"cutting dia", "sh": r"shank", "w": r"cutting width",
                         "oal": r"overall", "z": r"^flute"})
    for row in tbl[1:]:
        pn = cell(row, cm["item"])
        R, D, sh, w, oal = (L(cell(row, cm[k])) for k in ("R", "D", "sh", "w", "oal"))
        zt = cell(row, cm["z"])
        z = int(zt) if zt.isdigit() else None
        if None in (R, D, sh, w, oal) or not pn:
            ctx.skip_row(h, row, "a needed number is missing")
            continue
        if D / 2 - R <= 0:
            ctx.skip_row(h, row, "radius is not inside the cutter diameter")
            continue
        preset = "roundover" if concave else "cove"
        height = w if concave else w / 2
        if height < R - 1e-9:
            ctx.skip_row(h, row, "cutting width is under the radius")
            continue
        n = [f"assumed: CamCraft's {preset} form is ONE quarter arc of the radius; " +
             ("cutting height = the page's cutting width" if concave else
              "this cutter's edge is a half round (page width = 2R), so only its lower quarter arc is modelled, cutting height = width/2")]
        t = form_tool(R, D, sh, oal, height, preset, z)
        name = (f'Accusize {pn} R{dlabel(R, "inch")} {"concave" if concave else "convex"} radius cutter HSS '
                f'{dlabel(D, "inch")} width {dlabel(w, "inch")} shank {dlabel(sh, "inch")} OAL {dlabel(oal, "inch")}')
        stamp(t, page, pn, None, n)
        finish(ctx, page, "radius cutter", "inch", name, t, pn, True, n)


# ---- Woodruff and dovetail (as in the first Accusize library) ---------------
def woodruff(ctx, page):
    h = page["handle"]
    ls = page["description_lines"]
    listed = []
    for l in ls:
        m = re.match(r"^(\d{3})\s+(\S+?)\s*x\s*(\S+?)\s*$", clean_q(l).replace("'", ""))
        if m:
            listed.append((m.group(1), frac(clean_q(m.group(2))), frac(clean_q(m.group(3)))))
    tb = next(t for t in page["tables"] if t[0][0] == "Specification")
    spec = []
    for row in tb[1:]:
        m = re.fullmatch(r"(\d{3})#", row[0])
        d, w = (frac(clean_q(x)) for x in row[1].split("*"))
        spec.append((m.group(1), d, w))
    key = lambda x: (x[1], x[2])  # noqa: E731
    if sorted(map(key, listed)) != sorted(map(key, spec)) or len(spec) != 10:
        raise SystemExit("Woodruff: the set list and the table do not hold the same ten sizes")
    list_no = {key(x): x[0] for x in listed}
    for no, d, w in sorted(spec, key=lambda x: (x[1], x[2])):
        neck = WR_SHANK if WR_SHANK < d - 1e-9 else d - WR_NECK_REL
        n = [f"assumed: overall length {fmt_in(WR_OAL)} in (no OAL published; the OAL Accusize publishes for its 3/8-in-shank dovetail cutters)",
             "assumed: flute count not published; flutes left unset"]
        if neck != WR_SHANK:
            n.append(f"assumed: neck {fmt_in(neck)} in (page gives only the 1/2 in shank, which is not under a "
                     f"{fmt_in(d)} in head; CamCraft's keyseat neck must be narrower than the head)")
        if list_no[(d, w)] != no:
            n.append(f"page's set list numbers this size #{list_no[(d, w)]}; its cutting-parameter table numbers it #{no}; the table's number is used")
        t = tool("keyseat", mm(d), mm(w), mm(neck), mm(WR_OAL), None, tool_mat="hss", center_cutting=False)
        name = f'Accusize set 3800-1101 #{no} Woodruff {fmt_in(d)}" x {fmt_in(w)}" HSS shank {fmt_in(WR_SHANK)}"'
        stamp(t, page, "3800-1101", None, n)
        finish(ctx, page, "woodruff", "inch", name, t, "3800-1101", False, n, extra_sig=(no,))


def dovetail(ctx, page):
    h = page["handle"]
    for tb in page["tables"]:
        sku = tb[1][0]
        rows = [tb[1]] + tb[2:]
        rows[0] = rows[0][1:]
        for size_s, w_s, sh_s, oal_s, ang_s in (r[:5] for r in rows):
            D, w, shank, oal = (L(x) for x in (size_s, w_s, sh_s, oal_s))
            ang = frac(ang_s.replace("°", ""))
            if None in (D, w, shank, oal, ang):
                ctx.skip_row(h, [sku] + [size_s], "row not clean")
                continue
            n = ["assumed: flute count not published; flutes left unset"]
            top_d = D - 2 * w / math.tan(math.radians(ang))
            neck = shank
            if shank > top_d - 1e-6:
                neck = math.floor(top_d * 1e6) / 1e6
                n.append(f"neck written {neck:.4f} mm (the width of the flank top), NOT the page's {fmt_in(shank / 25.4)} in "
                         "shank: CamCraft refuses a dovetail whose neck is wider than the top of its flank, and this cutter's "
                         "shank is. The model understates the real shank.")
            t = tool("dovetail", D, w, neck, oal, None, tip_angle=ang, tool_mat="hss", center_cutting=False)
            name = (f'Accusize set {sku} {ang:g}deg dovetail {dlabel(D, "inch")} x {dlabel(w, "inch")} HSS RH Weldon shank '
                    f'{dlabel(shank, "inch")} OAL {dlabel(oal, "inch")}')
            stamp(t, page, sku, None, n)
            finish(ctx, page, "dovetail", "inch", name, t, sku, False, n)


# ---- taps -------------------------------------------------------------------
def tap_size(s):
    """'M3 x 0.5' / 'M4X0.7' / '1/4-20NC' / '2-56NC' / '1"-8NC' ->
    (major dia mm, pitch mm, label, system, note or None) or None."""
    s = s.strip().replace("″", '"').replace("''", '"')
    m = re.match(r"^M(\d+(?:\.\d+)?)\s*[xX]\s*(\d+(?:\.\d+)?)$", s)
    if m:
        return float(m.group(1)), float(m.group(2)), f"M{m.group(1)}x{m.group(2)}", "metric", None
    m = re.match(r"^(\d+/\d+|\d+(?:\.\d+)?)(\")?-(\d+)\s*(NC|NF|UNC|UNF)?$", s, re.I)
    if not m:
        return None
    head, q, tpi, ser = m.group(1), m.group(2), int(m.group(3)), (m.group(4) or "").upper()
    pitch = round(25.4 / tpi, 6)
    if "/" in head or q:
        d = frac(head)
        return mm(d), pitch, f'{fmt_in(d)}"-{tpi}{ser}', "inch", None
    nn = int(head)
    d = 0.060 + 0.013 * nn
    return (mm(round(d, 4)), pitch, f"#{nn}-{tpi}{ser}", "inch",
            f"assumed: major diameter {d:.3f} in from the numbered-size formula 0.060 + 0.013 N (the page names only the size)")


def taps(ctx, page):
    h = page["handle"]
    tbl = page["tables"][0]
    cm = colmap(tbl[0], {"item": r"^item", "size": r"^(size|description)", "z": r"^flute$", "oal": r"^(oal|overall)",
                         "thr": r"thread length", "sh": r"shank"})
    style = {"hss-metric-spiral-flute-point": ("spiral point", None), "hss-spiral-point-taps": ("spiral point", None),
             "hss-spiral-flute-taps-ansi": ("spiral flute", 52.0), "hss-spiral-flute-taps-metric": ("spiral flute", 35.0)}
    sty, helix = next(v for k, v in style.items() if h.startswith(k))
    for row in tbl[1:]:
        pn = cell(row, cm["item"])
        ts = tap_size(cell(row, cm["size"]))
        oal, thr = L(cell(row, cm["oal"])), L(cell(row, cm["thr"]))
        sh = L(cell(row, cm["sh"])) if cm.get("sh") is not None else None
        zt = cell(row, cm["z"]) if cm.get("z") is not None else ""
        z = int(zt) if zt.isdigit() else None
        if ts is None or oal is None or thr is None or not pn:
            ctx.skip_row(h, row, "size, thread length or OAL not a clean number")
            continue
        D, pitch, label, system, dn = ts
        n = [dn] if dn else []
        if sh is None:
            sh = D
            n.append("assumed: shank diameter not published; taken = the major diameter")
        if thr > oal:
            ctx.skip_row(h, row, "thread length longer than OAL")
            continue
        t = tool("tap", D, thr, sh, oal, z, pitch=pitch, tool_mat="hss", center_cutting=True)
        if helix:
            t["helix_deg"] = helix
        name = f"Accusize {pn} {label} {sty} tap HSS thread {dlabel(thr, system)} OAL {dlabel(oal, system)}"
        stamp(t, page, pn, None, n + ([f"{helix:g} deg helix per the page"] if helix else []))
        finish(ctx, page, "tap", system, name, t, pn, True, n)


# ---- reamers ----------------------------------------------------------------
def reamers(ctx, page):
    h = page["handle"]
    for ti, tbl in enumerate(page["tables"]):
        cm = colmap(tbl[0], {"item": r"^item", "D": r"^(size|reamer dia)", "sh": r"^shank dia", "fl": r"^flute length",
                             "oal": r"^(overall|oal)", "hex": r"hex shank", "K": r"taper dia", "beta": r"taper degree"})
        if cm["D"] is None or cm["fl"] is None:
            continue
        if "reamer-set" in h and ti == 1 and "taper dia" not in " ".join(tbl[0]).lower():
            continue
        for row in tbl[1:]:
            # the page prints some numbers with stray spaces ("1 523 -8035")
            pn = re.sub(r"\s+", "", cell(row, cm["item"])) if cm.get("item") is not None else ""
            D, fl, oal = L(cell(row, cm["D"])), L(cell(row, cm["fl"])), L(cell(row, cm["oal"]))
            n = []
            if cm.get("hex") is not None:
                sh = L(cell(row, cm["hex"]))
                n.append("hex shank: the page's hex size (across flats) is written as the round shank diameter")
            elif cm.get("sh") is not None:
                sh = L(cell(row, cm["sh"]))
            elif "weldon-shank" in h:
                sh = mm(0.75)
                n.append("shank 3/4 in Weldon, from the page title")
            else:
                sh = None
            if None in (D, fl, oal, sh):
                ctx.skip_row(h, row, "diameter, flute length, shank or OAL not published")
                continue
            tip_a, tip_d = 0.0, 0.0
            if cm.get("K") is not None:
                K, beta = L(cell(row, cm["K"])), frac(re.sub(r"[^\d.]", "", cell(row, cm["beta"])) or "x")
                if K and beta and 0 < K < D and (D - K) / 2 / math.tan(math.radians(beta) / 2) < fl:
                    tip_a, tip_d = beta, K
                    n.append(f"lead taper from the page: front diameter {K / 25.4:.3f} in, {beta:g} deg included (CamCraft recomputes the chamfer length from these)")
            elif cm.get("beta") is not None or "Degree of Taper" in " ".join(tbl[0]):
                n.append("page gives a pointed taper but no front diameter: written square-fronted")
            z = 5 if ("spiral-flute" in h and ("aligning" in h or "car-reamer" in h)) else None
            if z is None:
                n.append("assumed: flute count not published; flutes left unset")
            t = tool("reamer", D, fl, sh, oal, z, tip_angle=tip_a, tool_mat="hss", center_cutting=True, tip_diameter=tip_d)
            kindw = "bridge (aligning)" if ("bridge" in h or "aligning" in h) else "car"
            label = pn or f"set {page['page_sku']}"
            name = f'Accusize {label} {dlabel(D, "inch")} {kindw} reamer HSS flute {dlabel(fl, "inch")} OAL {dlabel(oal, "inch")}'
            stamp(t, page, pn or page["page_sku"], None, n)
            finish(ctx, page, "reamer", "inch", name, t, pn or page["page_sku"], bool(pn), n)


# ---- center drills ----------------------------------------------------------
def center_tool(ctx, page, pn, own, label, D, d, oal, mat, coating, fam_notes, setno=None, grade=""):
    if not (0 < d < D):
        ctx.skip_row(page["handle"], [label], "drill diameter not under body diameter")
        return
    h = (D - d) / 2 / math.tan(math.radians(CENTER_ANGLE / 2))
    n = list(fam_notes) + [f"assumed: modelled as a flat-tip 60 deg cone from the {d / 25.4:.4f} in drill diameter out to the "
                           f"{D / 25.4:.4f} in body diameter; the pilot's own length and the countersink's true outer diameter are not published"]
    t = tool("taper", D, h, D, oal, 1, tip_angle=CENTER_ANGLE, tool_mat=mat, center_cutting=True,
             tip_form="flat", tip_diameter=round(d, 6))
    lab = pn if own else f"set {setno}"
    name = f'Accusize {lab} center drill {label} {dlabel(D, "inch")} x {dlabel(d, "inch")} 60deg {mat_word(mat)}{" " + coating if coating else ""} OAL {dlabel(oal, "inch")}'
    stamp(t, page, pn or setno, coating, n)
    finish(ctx, page, "center drill", "inch", name, t, pn or setno, own, n, extra_sig=(grade,))


def center_drills(ctx, page):
    h = page["handle"]
    if h in ("hss-center-drills", "right-hand-solid-carbide-center-drills"):
        mat = "hss" if h.startswith("hss") else "carbide"
        tbl = page["tables"][0]
        cm = colmap(tbl[0], {"item": r"^item", "size": r"^size", "D": r"^body", "d": r"^drill", "oal": r"^oal"})
        for row in tbl[1:]:
            pn = cell(row, cm["item"])
            D, d, oal = (L(cell(row, cm[k])) for k in ("D", "d", "oal"))
            if None in (D, d, oal) or not pn:
                ctx.skip_row(h, row, "a needed number is missing")
                continue
            center_tool(ctx, page, pn, True, cell(row, cm["size"]).replace("NO.", "No."), D, d, oal, mat, None, [])
    elif h.startswith("hyper-center"):
        tbl = page["tables"][0]
        for row in tbl[2:]:
            if len(row) < 6:
                continue
            pn, no, oal, d, D = row[0], row[2], L(row[3]), L(row[4]), L(row[5])
            if None in (oal, d, D):
                ctx.skip_row(h, row, "a needed number is missing")
                continue
            center_tool(ctx, page, pn, True, no, D, d, oal, "hss", None,
                        ["pack of 5; the page gives the diameter as 'small min' (drill) and 'large max' (countersink)"])
    else:
        # sets that list "No.1 (1/8" x 3/64") x 1-1/4" OAL" in the description
        setno = {"5-pc-h-s-s-m2-long": "3560-1001", "5pc-ansi-m42": "0556-5500", "6pc-m35": "3500-6001"}
        key = next(v for k, v in setno.items() if h.startswith(k))
        mat, coat, extra = {"3560-1001": ("hss", None, ["long series"]), "0556-5500": ("hss", None, ["M42 8% cobalt written as HSS"]),
                            "3500-6001": ("hss", "TiAlN", ["M35 5% cobalt written as HSS"])}[key]
        seen = set()
        for l in page["description_lines"]:
            m = re.search(r"No\.?\s*(\d)\s*\(\s*([^x)]+?)\s*x\s*([^x)]+?)\s*(?:x\s*)?\)?\s*(?:x\s*)?([\d/\- ]+)[\"'″]+\s*OAL", l.replace("″", '"'))
            if not m or "mm" in l:
                continue
            no = m.group(1)
            D, d, oal = L(m.group(2)), L(m.group(3)), L(m.group(4))
            if no in seen or None in (D, d, oal):
                continue
            seen.add(no)
            center_tool(ctx, page, None, False, f"No.{no}", D, d, oal, mat, coat, extra, setno=key,
                        grade={"0556-5500": "m42", "3500-6001": "m35"}.get(key, ""))
        if len(seen) != 5:
            raise SystemExit(f"center drill set {key}: expected 5 inch sizes, read {len(seen)}")
        if key == "3500-6001":
            ctx.skip_row(h, ["3500-6002 metric A1.0-A5.0"], "metric rows: the page's 'Shank Dia.' (1.3 mm for A1.0) disagrees with the trade size "
                         "(1 mm), so which is the drill diameter is not clear; not written")


# ---- countersinks -----------------------------------------------------------
def countersinks(ctx, page):
    h = page["handle"]
    if h.startswith("countersink-"):
        tbl = page["tables"][0]
        cm = colmap(tbl[0], {"item": r"^item", "D1": r"^d1", "D2": r"^d2", "D3": r"^d3", "L1": r"^l1", "coat": r"^coating",
                             "ang": r"^angle", "z": r"^z"})
        for row in tbl[1:]:
            pn = cell(row, cm["item"])
            D1, D2, D3, L1 = (L(cell(row, cm[k]), "mm") for k in ("D1", "D2", "D3", "L1"))
            ang = frac(cell(row, cm["ang"]).replace("°", ""))
            z = cell(row, cm["z"])
            if None in (D1, D2, D3, L1, ang) or not pn:
                ctx.skip_row(h, row, "shank diameter (D2) or another number not published for this size")
                continue
            if not (0 < D3 < D1):
                ctx.skip_row(h, row, "D3 is not under D1")
                continue
            hh = (D1 - D3) / 2 / math.tan(math.radians(ang / 2))
            if hh > L1:
                ctx.skip_row(h, row, "cone is longer than OAL")
                continue
            n = ["assumed: D1 = the cone's large diameter, D2 = the shank, D3 = the diameter at the cone's small end "
                 "(the page does not define D1-D3); cone length computed from them and the angle"]
            t = tool("taper", D1, hh, D2, L1, int(z) if z.isdigit() else None, tip_angle=ang, tool_mat="hss",
                     center_cutting=True, tip_form="flat", tip_diameter=D3)
            name = f"Accusize {pn} {ang:g}deg countersink {D1:g}mm HSS-XE DIN {'334' if ang == 60 else '335'} OAL {L1:g}mm"
            stamp(t, page, pn, cell(row, cm["coat"]) or None, n + ["HSS-XE written as HSS"])
            finish(ctx, page, "countersink", "metric", name, t, pn, True, n)
    elif h.startswith(("set-of-", "copy-of-set-of")):
        sizes = []
        for l in page["ld_description_lines"]:
            m = re.search(r"countersinks?[^:]*?including:?\s*(.+)$", l, re.I)
            if m:
                sizes = [float(x.replace(",", ".")) for x in re.findall(r"\d+(?:[.,]\d+)?", m.group(1).replace("Ø", " "))]
        ang = frac(re.search(r"(\d+)°", page["title"]).group(1))
        ctx.set_countersinks = getattr(ctx, "set_countersinks", [])
        ctx.set_countersinks.append({"handle": h, "sku": page["page_sku"], "angle": ang, "sizes": sizes})
    else:
        ctx.skip_page(h, "countersink set: only the cone diameter and angle are published, no shank diameter and no length")


# ---- drills -----------------------------------------------------------------
def drill_tool(ctx, page, label, D, fl, oal, sh, tip, mat, coating, pn, own, setno, notes, system="inch", fam="drill"):
    grade = "m35" if any("M35" in x for x in notes) else ""
    t = tool("drill", D, fl, sh, oal, 2, tip_angle=tip, tool_mat=mat, center_cutting=True)
    lab = pn if own else f"set {setno}"
    name = f"Accusize {lab} {label} drill {tip:g}deg {mat_word(mat)}{' ' + coating if coating else ''} LOC {dlabel(fl, system)} OAL {dlabel(oal, system)}"
    stamp(t, page, pn or setno, coating, notes)
    finish(ctx, page, fam, system, name, t, pn or setno, own, notes, extra_sig=(grade,))


def jobber(d_in):
    fl, oal, how = jobber_inch(d_in)
    return fl * 25.4, oal * 25.4, f"assumed: flute and overall length not published; B94.11M jobber series ({how}) as in drills-inch.camtools; shank = diameter"


def sizes_fraction(a, b):
    return [n / 64 for n in range(a, b + 1)]


def drill_sets(ctx, page):
    h = page["handle"]
    sku = page["page_sku"]
    if h.startswith("m35-hss-5-cobalt-metric-drill-set"):
        for k in range(19):
            d = 1.0 + 0.5 * k
            fl, oal = jobber_metric(d)
            n = ["M35 5% cobalt written as HSS", f"assumed: flute {fl} mm and OAL {oal} mm not published; ISO 235 jobber series as in drills-metric.camtools; shank = diameter"]
            drill_tool(ctx, page, f"{d:g}mm", d, fl, oal, d, 135.0, "hss", None, None, False, sku, n, "metric")
        return
    spec = {"0029-0200": (sizes_fraction(4, 32), "m35"), "29-ps-set-135": (sizes_fraction(4, 32), "m35"),
            "21-piece-ansi": (sizes_fraction(4, 24), "m35"), "m35-hss-5-cobalt-premium-115": (None, "m35"),
            "0422-0003": (None, "hss")}
    key = next((k for k in spec if h.startswith(k)), None)
    if key:
        fr, mkind = spec[key]
        tip, coating = (135.0, None) if mkind == "m35" else (118.0, "TiN")
        base = ["M35 5% cobalt written as HSS"] if mkind == "m35" else []
        if mkind != "m35":
            base.append("assumed: point angle not stated on the page; 118 deg")
        items = []
        if fr:
            items = [(f'{fmt_in(x)}"', x) for x in fr]
        else:
            items = [(f'{fmt_in(n / 64)}"', n / 64) for n in range(4, 33)]
            items += [(f"#{n}", NUMBER[n]) for n in range(1, 61)]
            items += [(k2, LETTER[k2]) for k2 in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"]
            base.append("number and letter diameters: ANSI B94.11M series as in drill_sizes.py (the page names only the sizes)")
        for lab, d in items:
            fl, oal, why = jobber(d)
            drill_tool(ctx, page, lab, d * 25.4, fl, oal, d * 25.4, tip, "hss", coating, None, False, sku, base + [why])
        return
    if h.startswith("h516-6506"):
        for k in range(33, 65):
            d = k / 64 * 25.4
            n = ["assumed: 118 deg per the page; 6 in overall, 3 in flute, 1/2 in shank per the page"]
            drill_tool(ctx, page, f'{fmt_in(k / 64)}"', d, 76.2, 152.4, 12.7, 118.0, "hss", None, None, False, "H516-6506", n,
                       fam="silver & deming drill")
        return
    if h.startswith(("h516-6502", "h516-6507")):
        txt = " ".join(page["ld_description_lines"] + page["description_lines"])
        m = re.search(r"Size[: a-z]*?:?\s*((?:\d+(?:/\d+)?\"[, ]*(?:and )?)+)", txt)
        lst = re.findall(r"(\d+(?:/\d+)?)\"", m.group(1)) if m else []
        tip = 135.0 if "6507" in h else None
        n = ["6 in overall, 3 in flute, 1/2 in shank per the page"]
        if tip is None:
            tip = 118.0
            n.append("assumed: point angle not stated for this set; 118 deg")
        else:
            n.append("M35 5% cobalt written as HSS")
        if len(lst) != 8:
            raise SystemExit(f"S&D set {h}: expected 8 sizes, read {lst}")
        for fr in lst:
            d = frac(fr) * 25.4
            drill_tool(ctx, page, f'{fr}"', d, 76.2, 152.4, 12.7, tip, "hss", None, None, False, page["page_sku"], n,
                       fam="silver & deming drill")
        return
    ctx.skip_page(h, "drill set: no size list that gives diameters one by one, or mini drills (not the jobber series): not written")


def sd_drills(ctx, page):
    tbl = page["tables"][0]
    for row in tbl[1:]:
        D = L(cell(row, 0))
        for col, sh_in in ((1, 0.5), (2, 0.75)):
            pn = cell(row, col)
            if D is None or pn in ("", "-", "—"):
                continue
            n = ["M35 5% cobalt written as HSS; 135 deg split point, 6 in overall and 3 in flute for all sizes, per the page"]
            drill_tool(ctx, page, f"{dlabel(D, 'inch')}", D, 76.2, 152.4, mm(sh_in), 135.0, "hss", None, pn, True, None, n,
                       fam="silver & deming drill")


def weldon_drills(ctx, page):
    ls = page["description_lines"]
    i = next(k for k, l in enumerate(ls) if l.startswith("Dia. of Drill"))
    rest = ls[i + 1:]
    for k in range(0, len(rest) - 2, 3):
        pn, sz, depth = rest[k:k + 3]
        if not re.fullmatch(r"0519-\d{4}", pn):
            continue
        D, fl = L(sz), L(depth)
        if None in (D, fl):
            ctx.skip_row(page["handle"], [pn, sz, depth], "size or cutting depth not clean")
            continue
        n = ["assumed: OAL not published; shank length left 0", "point angle not published; 118 deg assumed",
             "shank 3/4 in Weldon per the page title; cutting depth written as flute length"]
        t = tool("drill", D, fl, mm(0.75), None, 2, tip_angle=118.0, tool_mat="hss", center_cutting=True)
        name = f'Accusize {pn} {dlabel(D, "inch")} x {dlabel(fl, "inch")} depth Weldon drill HSS'
        stamp(t, page, pn, None, n)
        finish(ctx, page, "weldon drill", "inch", name, t, pn, True, n)


def weldon_sets(ctx, page):
    ctx.skip_page(page["handle"], "set page: its members are the single items of the 0519 series page (same part numbers)")


# ---- driver -----------------------------------------------------------------
def run(ctx, pages):
    for p in pages:
        h = p["handle"]
        c = find_cfg(MILLS, h)
        if c:
            mill_page(ctx, p, dict(c, cols=c.get("cols", MILL_COLS)))
        elif h == "hss-corner-rounding-end-mills":
            corner_rounding(ctx, p)
        elif h.startswith("1011-"):
            corner_rounding_set(ctx, p)
        elif h in ("h-s-s-concave-radius-cutter-end-mill", "h-s-s-convex-radius-cutter-end-mill"):
            radius_cutters(ctx, p)
        elif h.startswith("3800-1101"):
            woodruff(ctx, p)
        elif h.startswith("4400-6206"):
            dovetail(ctx, p)
        elif h.startswith(("hss-metric-spiral-flute-point", "hss-spiral-point-taps", "hss-spiral-flute-taps-ansi",
                           "hss-spiral-flute-taps-metric")):
            taps(ctx, p)
        elif "reamer" in h and not h.startswith("h-s-s-morse-taper"):
            reamers(ctx, p)
        elif "center-drill" in h:
            center_drills(ctx, p)
        elif "countersink" in h:
            countersinks(ctx, p)
        elif h.startswith("ansi-m35-h-s-s-5-cobalt-1-2-shank-s-d"):
            sd_drills(ctx, p)
        elif h.startswith("hss-fully-ground-drills-with-3-4in"):
            weldon_drills(ctx, p)
        elif h.startswith(("6pcs-set-1-h-s-s-fully-ground", "h-s-s-fully-ground-drills-sets")):
            weldon_sets(ctx, p)
        elif "drill" in h and "set" in h or h.startswith(("h516-", "0029-", "0422-", "m35-hss-5-cobalt")) or "mini-drill" in h:
            drill_sets(ctx, p)
        else:
            ctx.skip_page(h, SKIP_REASONS.get(next((k for k in SKIP_REASONS if h.startswith(k)), ""), "not a tool CamCraft models from this page"))


SKIP_REASONS = {
    "0046-0700": "indexable (carbide inserts): Little Hogger mills",
    "helical-2-cutting": "no length of cut published",
    "h-s-s-taper-pipe-taps": "tapered pipe thread: CamCraft's tap is a cylinder",
    "hss-combined-tap-drill": "combined tap and drill: no CamCraft kind",
    "h-s-s-tap-drill-sets": "sizes only (tap size and drill size); no lengths",
    "h-s-s-morse-taper-finishing-reamer": "tapered-body reamer: CamCraft's reamer is a cylinder",
    "21-piece-high-speed-steel-interchangeable": "interchangeable pilot counterbore set: no cutting length or pilot length",
    "39-ps-set-hss-interchangeable": "interchangeable pilot counterbore set: no cutting length or pilot length",
    "508s-": "capscrew counterbore: no cutting length or pilot length published (CamCraft's counterbore needs both)",
    "509s-": "capscrew counterbore: no cutting length or pilot length published (CamCraft's counterbore needs both)",
    "7ps-set-premium-metric-hss-solid-capscrew": "capscrew counterbore: no cutting length or pilot length published",
    "5pc-0-flute-h-s-s-countersink": "pilotless countersink set: sizes and shanks only, no OAL or cone length",
    "hss-twist-mini": "mini drills: no per-size list or lengths",
}


def resolve(ctx):
    """Dedupe: singles by part number (first wins; dimension conflicts reported),
    set members dropped when a single (or an earlier member) has the same signature."""
    out, by_pn, by_sig, dups = [], {}, {}, []
    for r in sorted(ctx.recs, key=lambda r: 0 if r["own_pn"] else 1):
        if r["own_pn"]:
            q = by_pn.get(r["pn"])
            if q:
                same = q["sig"] == r["sig"]
                dups.append({"part_number": r["pn"], "kept": q["handle"], "dropped": r["handle"],
                             "same_dimensions": same})
                continue
            by_pn[r["pn"]] = r
            by_sig.setdefault(r["sig"], r)
            out.append(r)
        else:
            q = by_sig.get(r["sig"])
            if q:
                dups.append({"part_number": r["pn"], "set_member": r["name"], "kept": q["handle"] + " " + (q["pn"] or ""),
                             "dropped": r["handle"], "same_dimensions": True})
                continue
            by_sig[r["sig"]] = r
            out.append(r)
    return out, dups


def countersink_sets(ctx, out, dups):
    """Karnasch set pages: members are the single items when they match by angle and D1."""
    singles = {(round(r["t"]["tip_angle"]), round(r["t"]["diameter"], 2)): r for r in out if r["family"] == "countersink"}
    left = []
    for s in getattr(ctx, "set_countersinks", []):
        for d in s["sizes"]:
            q = singles.get((round(s["angle"]), round(d, 2)))
            if q:
                dups.append({"part_number": s["sku"], "set_member": f"{d:g}mm {s['angle']:g}deg", "kept": q["pn"],
                             "dropped": s["handle"], "same_dimensions": True})
            else:
                left.append(f"{s['sku']} {d:g}mm {s['angle']:g}deg")
        ctx.skip_page(s["handle"], f"Karnasch countersink set {s['sku']}: sizes and angle only; members without a single-item page "
                      "have no shank or length published and are not written")
    return left


def main():
    data = json.load(open(os.path.join(ROOT, "cache", "accusize-products.json")))
    ctx = Ctx()
    run(ctx, data["products"])
    out, dups = resolve(ctx)
    no_data = countersink_sets(ctx, out, dups)
    bad = [r["name"] for r in out if not sane(r["t"])]
    if bad:
        raise SystemExit("fails sanity: " + "; ".join(bad[:5]))
    systems = {"inch": [], "metric": []}
    for r in out:
        systems[r["system"]].append((r["name"], r["t"]))
    counts = {}
    for sysn, ents in systems.items():
        n = write_library(os.path.join(ROOT, f"accusize-{sysn}.camtools"), ents)
        counts[sysn] = n
    kinds = {}
    for sysn in systems:
        for name, t in systems[sysn]:
            kinds.setdefault(sysn, {})
            kinds[sysn][t["kind"]] = kinds[sysn].get(t["kind"], 0) + 1
    fam = {}
    for r in out:
        fam[r["family"]] = fam.get(r["family"], 0) + 1
    os.makedirs(os.path.join(ROOT, "reports"), exist_ok=True)
    json.dump({"pages_read": len(data["products"]), "sitemap_products": data["sitemap_products"], "written": counts,
               "kinds": kinds, "families": fam, "skipped_pages": ctx.skipped_pages, "unmapped_rows": ctx.unmapped,
               "duplicates_dropped": dups, "set_sizes_without_dimensions": no_data,
               "tools": [{"name": r["name"], "system": r["system"], "page": r["handle"], "notes": r["notes"]} for r in out],
               "fetch_stats": data["stats"]}, open(os.path.join(ROOT, "reports", "accusize.json"), "w"), indent=1)
    print("accusize:", counts, kinds, "|", len(ctx.unmapped), "unmapped rows,", len(ctx.skipped_pages), "skipped pages,",
          len(dups), "duplicates dropped")


if __name__ == "__main__":
    main()
