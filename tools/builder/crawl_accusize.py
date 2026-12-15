"""Crawl Accusize Industrial Tools' public HTML product pages for the three
tool sets in the library: the 1011-0008 HSS corner rounding end mill set,
the 3800-1101 HSS Woodruff key cutter set and the 4400-6245 HSS 45-degree
dovetail angular cutter set (a variant of the 4400-6206 page).

Only HTML pages: the public sitemap (to confirm each URL is listed) and the
product pages themselves. robots.txt is obeyed and requests are throttled to
<= 1/s by fetch.py. No JSON/AJAX endpoint, no price or cart page is read.

Writes ../cache/accusize-products.json: per page, the url, title, sku, the
spec tables (rows of cell text) and the description lines between the
"Overview" and "Compatible machine parts" headings. The parsing of those
into tools is in map_accusize.py. Run: python3 -I crawl_accusize.py
"""
import html
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch  # noqa: E402

SITEMAP = "https://accusizetools.com/sitemap.xml"
# Set SKU -> product page. The 45-degree dovetail set (4400-6245) is the
# default variant of the page whose slug names 4400-6206 (the 60-degree set);
# both tables are in the one HTML page.
PAGES = {
    "1011-0008": "https://accusizetools.com/products/1011-0008-8-ps-set-hss-corner-rounding-end-mills-size-from-1-16-to-3-8",
    "3800-1101": "https://accusizetools.com/products/3800-1101-10-pcs-woodruff-key-cutter-set",
    "4400-6245": "https://accusizetools.com/products/4400-6206-60-deg-hss-dovetail-angular-cutters-right-hand-weldon-shank-4ps-set",
}


def clean(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def listed_urls():
    """Every product URL in the public sitemaps (root locale only)."""
    sm = fetch.fetch(SITEMAP)
    subs = [html.unescape(u) for u in re.findall(r"<loc>([^<]+)</loc>", sm)
            if "sitemap_products_" in u and not re.search(r"accusizetools\.com/[a-z]{2}(-[a-z]+)?/", u)]
    out = set()
    for s in subs:
        out.update(html.unescape(u) for u in re.findall(r"<loc>([^<]+)</loc>", fetch.fetch(s)))
    return out


def lines_of(h):
    h = re.sub(r"(?is)<(script|style|noscript|svg)[^>]*>.*?</\1>", " ", h)
    h = re.sub(r"(?i)</(tr|p|div|li|h\d|br|table)>|<br\s*/?>", "\n", h)
    t = html.unescape(re.sub(r"<[^>]+>", " ", h))
    return [l for l in (re.sub(r"[ \t ]+", " ", x).strip() for x in t.splitlines()) if l]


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
    return {"set_sku": sku, "page_sku": page_sku, "url": url, "title": title,
            "tables": tables, "description_lines": desc}


def main():
    listed = listed_urls()
    out = []
    for sku, url in PAGES.items():
        if url not in listed:
            print("NOT IN SITEMAP", sku, url, file=sys.stderr)
        out.append(parse(sku, url, fetch.fetch(url)))
    p = os.path.join(fetch.CACHE, "accusize-products.json")
    with open(p, "w") as f:
        json.dump({"products": out, "stats": fetch.STATS}, f, indent=1)
    print(len(out), "pages", fetch.STATS)


if __name__ == "__main__":
    main()
