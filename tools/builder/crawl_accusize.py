"""Crawl Accusize Industrial Tools' public HTML product pages for every
cutting-tool family CamCraft can model (end/ball/bull/radius mills, drills,
center drills, countersinks, corner rounding, taps, reamers, Woodruff,
dovetail ...). The page list is the public sitemap filtered by URL handle.

Only HTML pages: the public sitemap (to confirm each URL is listed) and the
product pages themselves. robots.txt is obeyed and requests are throttled to
<= 1/s by fetch.py. No JSON/AJAX endpoint, no price or cart page is read.

Writes ../cache/accusize-products.json (the cache is kept out of git): per
page, the url, handle, title, sku, the spec tables (rows of cell text) and
the description lines between the "Overview" and "Compatible machine parts"
headings, plus every product handle in the sitemap (for the skipped-category
count). The parsing of those into tools is in map_accusize.py.
Run: python3 -I crawl_accusize.py
"""
import html
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch  # noqa: E402

SITEMAP = "https://accusizetools.com/sitemap.xml"
BASE = "https://accusizetools.com/products/"

# Which sitemap product pages are cutting tools CamCraft can model. Chosen by
# the page's URL handle only (no page is read to decide), then reviewed by
# hand: INCLUDE picks tool words; EXCLUDE drops holders, collets, arbors,
# inserts, indexable bodies, boring heads, vises, chucks, grinders, gages,
# annular cutters, hole saws and the like; MANUAL_EXCLUDE drops what still
# slipped through.
INCLUDE = re.compile(
    r"end-?mill|drill|tap(s|-|$)|taps|ream|countersink|center|chamfer|keyseat|key-seat|woodruff|dovetail|"
    r"slitting|slotting|saw|cutter|thread-?mill|router|corner|radius|spot|deburr|t-slot|slot|ball|bull|"
    r"flute|form|engrav|fly|hss|carbide|cobalt|step|counterbore|spade|hogger|mills")
EXCLUDE = re.compile(
    r"huot|collet|chuck|holder|arbor|vise|vice|indexable|insert|tester|gage|gauge|wera|hardness|wheel|grind|"
    r"sharpen|tradesman|cuttermaster|broach|annular|hole-saw|bandsaw|hacksaw|adaptor|adapter|ruler|belt|"
    r"probe|demagnet|vertex|clarkson|palbit|pilot-pin|locking-pin|3d-tester|spacer|rockwell|reducing|"
    r"tapping-(head|machine)|air-tapping|pull-stud|set-screw|boring|live-center|micrometer|dro-|lathe-tool|"
    r"tool-bit|tool-post|clamp|shim|sine|dresser|level|grooving|cut-off|knife|file")
MANUAL_EXCLUDE = {
    # storage boxes and stands for drills/reamers (HUOT): not tools

    "morse-taper-medium-duty-live-center-set", "diamond-coated-engraving-deburring-set",
    "1-2-13-t-slots-nut-5-ps-set", "end-mill-neck-flat-and-cut-off-package", "toycen-radius-air-bearing",
    "chamfering-deburring-unit-vcf-500", "chamfering-deburring-unit-vcf-500w", "chamfering-deburring-unit-vcf-500f",
    "bull-nose-live-center", "combination-square-center-head-head-only",
    "corner-radius-corner-prep-dual-profiled-radius-diamond", "6-tool-wizard-cbn-or-diamond-025-x-160-corner-rads",
    "cm-ps3-easy-ends-kit-for-end-mill-ends-support-package",
    "precision-medium-duty-live-center-for-general-purpose-on-manual-engine-lathe",
    "58-pcs-deluxe-steel-clamping-kits-table-slot-5-8-stud-size-1-2-13-4230-2626",
    "m35-h-s-s-5-cobalt-round-tool-bit-ground",
    "rotary-burrs-kit-o-12-mm-shank-6-mm-hp-3-cut-blue-tec-coated-karnasch-germany",
    "brand-new-empty-metal-boxes-for-drills-drill-size-from-o1mm-to-o10mm",
    "h-s-s-countersink-for-rota-cutter-3-4-weldon-shank-90-deg-and-82-deg",
    "2301-1007-5-my30a-end-mills-grinding-accessories", "2301-1007-7-my30a-drills-grinding-accessories",
    "carbide-shim-seat-t16b-10-pcs-set", "carbide-shim-w08b-for-2316-0008-2316-1008",
}


def candidate_handles(listed):
    out = []
    for u in sorted(listed):
        h = u.split("/products/", 1)[1]
        if h in MANUAL_EXCLUDE or EXCLUDE.search(h) or not INCLUDE.search(h):
            continue
        out.append(h)
    return out


def clean(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def listed_urls():
    """Every product URL in the public sitemaps (root locale only)."""
    sm = fetch.fetch(SITEMAP)
    subs = [html.unescape(u) for u in re.findall(r"<loc>([^<]+)</loc>", sm)
            if "sitemap_products_" in u and not re.search(r"accusizetools\.com/[a-z]{2}(-[a-z]+)?/", u)]
    out = set()
    for s in subs:
        out.update(html.unescape(u) for u in re.findall(r"<loc>([^<]+)</loc>", fetch.fetch(s)) if "/products/" in u)
    return out


def lines_of(h):
    h = re.sub(r"(?is)<(script|style|noscript|svg)[^>]*>.*?</\1>", " ", h)
    h = re.sub(r"(?i)</(tr|p|div|li|h\d|br|table)>|<br\s*/?>", "\n", h)
    t = html.unescape(re.sub(r"<[^>]+>", " ", h))
    return [l for l in (re.sub(r"[ \t ]+", " ", x).strip() for x in t.splitlines()) if l]


def parse(sku, url, h):
    tables = []
    for tb in re.findall(r"(?is)<table\b.*?</table>", h):
        rows = []
        for tr in re.findall(r"(?is)<tr\b.*?</tr>", tb):
            cells = [clean(c) for c in re.findall(r"(?is)<t[dh]\b[^>]*>(.*?)</t[dh]>", tr)]
            if any(cells):
                rows.append(cells)
        if rows:
            tables.append(rows)
    ls = lines_of(h)
    start = next((i for i, l in enumerate(ls) if l.startswith("Overview +")), None)
    end = next((i for i, l in enumerate(ls) if l.startswith("Compatible machine parts +")), None)
    desc = ls[start + 1:end] if start is not None and end is not None else []
    title = ""
    tm = re.search(r"(?is)<h1[^>]*>(.*?)</h1>", h)
    if tm:
        title = clean(tm.group(1))
    m = re.search(r"SKU:\s*([0-9A-Za-z-]+)", " ".join(ls))
    page_sku = m.group(1) if m else ""
    # The product description inside the page's own schema.org block (the same
    # page, no other request): used where the page has no "Overview" section.
    ld = []
    for blk in re.findall(r"(?is)application/ld\+json[^>]*>(.*?)</script>", h):
        try:
            j = json.loads(blk)
        except ValueError:
            continue
        if isinstance(j, dict) and j.get("description"):
            ld = [re.sub(r"\s+", " ", html.unescape(x)).strip() for x in str(j["description"]).split("\n")]
            ld = [x for x in ld if x]
            break
    return {"set_sku": sku, "page_sku": page_sku, "url": url, "title": title,
            "tables": tables, "description_lines": desc, "ld_description_lines": ld}


def main():
    listed = listed_urls()
    out = []
    for h in candidate_handles(listed):
        url = BASE + h
        p = parse(h, url, fetch.fetch(url))
        p["handle"] = h
        out.append(p)
    path = os.path.join(fetch.CACHE, "accusize-products.json")
    with open(path, "w") as f:
        json.dump({"products": out, "stats": fetch.STATS, "sitemap_products": len(listed),
                   "all_handles": sorted(u.split("/products/", 1)[1] for u in listed)}, f, indent=1)
    print(len(out), "pages of", len(listed), "in the sitemap", fetch.STATS)


if __name__ == "__main__":
    main()
