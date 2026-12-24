"""Reads PC part listings from Carbonite's public section pages and feeds."""
import calendar
import html
import re
import time
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date

BASE = "https://carbonite.co.za/index.php?forums/"
DELAY = 2.0  # seconds between page loads, to go easy on the site
MAX_PAGE = 5_000_000
MAX_MONTHS = 5  # older posts are left out

# part type -> Carbonite sections that hold it
SECTIONS = {
    "CPU": ["amd_cpu", "intel_cpu"],
    "GPU": ["nvidia_gpu", "amd_gpu", "intel.315"],
    "Motherboard": ["amd_mobo", "intel_mobo", "motherboards.81"],
    "Memory": ["memory-ram.82"],
    "Storage": ["storage-drives.16"],
    "Power supply": ["power-supplies.15"],
    "Case": ["cases.86"],
    "Cooling": ["cooling.19", "air-cooling.21", "liquid-cooling.20"],
    "Combo / full PC": ["combo-multi-item-sales-full-systems.13"],
}
SELLING = {"For Sale", "Sale/Trade", "Reseller"}
SEVERAL = re.compile(
    r"\b(various|multiple|assorted|clearance|bundles?|parts|cpus|cpu's|gpus|cards|"
    r"sticks|drives|ssds|hdds|psus|fans|coolers|boards|motherboards|cases|kits)\b", re.I)
AMOUNT = r"(\d{1,3}(?:[ ,.\u00a0]\d{3})+(?!\d)|\d+)(?:[.,](\d{1,2})(?!\d))?\s*(k\b)?"


def recent(posted, today=None):
    """Was the advert first posted less than MAX_MONTHS ago? An unknown date counts as old."""
    today = today or date.today()
    year, month = divmod(today.year * 12 + today.month - 1 - MAX_MONTHS, 12)
    day = min(today.day, calendar.monthrange(year, month + 1)[1])
    return posted[:10] > date(year, month + 1, day).isoformat()


def fetch(url):
    req = urllib.request.Request(
        url, headers={"User-Agent": "Mozilla/5.0 (compatible; personal-parts-list/1.0)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read(MAX_PAGE).decode("utf-8", "replace")


def _value(m):
    n = int(re.sub(r"\D", "", m[1]))
    if m[3]:  # "4.4k"
        return round(float(f"{n}.{m[2] or 0}") * 1000)
    return n


def parse_price(text):
    """Return (rand or None, needs_check). needs_check: several amounts were given."""
    rand = list(re.finditer(r"(?<![A-Za-z])(?:ZAR|R)\s*" + AMOUNT, text, re.I))
    if rand:
        return _value(rand[0]), len({_value(m) for m in rand}) > 1
    m = re.match(r"[\s~±+-]*" + AMOUNT, text, re.I)
    return (_value(m), False) if m else (None, False)


def _lines(fragment):
    fragment = re.sub(r"(?is)<(script|style|s|del|strike)\b[^>]*>.*?</\1>", " ", fragment)
    fragment = re.sub(r'(?is)<span[^>]*line-through[^>]*>.*?</span>', " ", fragment)
    fragment = re.sub(r"(?i)<br\s*/?>|</(div|p|li|tr|h\d)>", "\n", fragment)
    text = html.unescape(re.sub(r"<[^>]+>", "", fragment)).replace("\u200b", "")
    return [" ".join(x.split()) for x in text.split("\n") if x.strip()]


FIELDS = ("item", "age", "price", "payment method accepted", "warranty", "warranty holder",
          "packaging", "condition", "location", "reason", "shipping", "collection", "link")
FIELD = re.compile(r"^[^\w]*(" + "|".join(FIELDS) + r")\s*:\s*(.*)$", re.I)
STOP = re.compile(r"^(#?\s*Wanted Template|Item Wanted\s*:|FYI$)", re.I)


def parse_template(fragment):
    """Read the 'Item: / Price: / Condition:' advert. One dict per item with a price."""
    records, cur, waiting = [], {}, None
    for line in _lines(fragment):
        if STOP.match(line):
            break
        m = FIELD.match(line)
        if m:
            key, val = m[1].lower(), m[2].strip()
            if key in cur and key in ("item", "price"):
                records.append(cur)
                # details given once usually cover every item in the post
                cur = {k: v for k, v in cur.items() if k not in ("item", "price", "condition", "age")}
            cur.setdefault(key, val)
            waiting = key if not val else None
        elif waiting:
            cur[waiting], waiting = line, None
    records.append(cur)
    return [r for r in records if r.get("price")]


def parse_tables(fragment):
    """Some resellers list many items in a table with Item and Price columns."""
    out = []
    for table in re.findall(r"(?is)<table.*?</table>", fragment):
        rows = [[" ".join(_lines(c)) for c in re.findall(r"(?is)<t[hd][^>]*>(.*?)</t[hd]>", tr)]
                for tr in re.findall(r"(?is)<tr.*?</tr>", table)]
        if not rows:
            continue
        head = [h.lower().strip(" :") for h in rows[0]]
        if "price" not in head or "item" not in head:
            continue
        for row in rows[1:]:
            r = dict(zip(head, row))
            if r.get("item") and r.get("price") and r.get("quantity", "").strip() != "0":
                out.append(r)
    return out


def parse_index(page):
    """Threads on a section page: id, title, link, tag, dates, closed."""
    out = []
    parts = re.split(r'(?=<div class="structItem structItem--thread)', page)[1:]
    for x in parts:
        m = re.search(r'href="(/index\.php\?threads/[^"]*?\.(\d+)/)"[^>]*data-tp-primary[^>]*>([^<]+)<', x)
        if not m:
            continue
        tag = re.search(r'class="label [^>]*>\s*\[?([^\]<]*)', x)
        dates = re.findall(r'datetime="([^"]+)"', x)
        out.append({
            "id": m[2], "title": " ".join(html.unescape(m[3]).split()),
            "link": "https://carbonite.co.za" + html.unescape(m[1]),
            "tag": tag[1].strip() if tag else "",
            "posted": dates[0] if dates else "", "active": dates[1] if len(dates) > 1 else "",
            "closed": "structItem-status--locked" in x,
        })
    return out


def parse_feed(xml):
    """Thread id -> advert text, from the section's public feed."""
    out = {}
    for item in ET.fromstring(xml).iter("item"):
        body = item.findtext("{http://purl.org/rss/1.0/modules/content/}encoded") or ""
        # the feed cuts long adverts short and adds this link
        cut = re.search(r"\.\.\.\s*(<br\s*/?>\s*)*<a [^>]*>Read more</a>", body)
        out[item.findtext("guid")] = (re.sub(r"<a [^>]*>Read more</a>", "", body), bool(cut))
    return out


def first_post(page):
    i = page.find('<div class="bbWrapper">')
    return page[i:page.find("js-selectToQuoteEnd", i)] if i >= 0 else ""


def listings_for(thread, kind, records):
    rows = []
    if len(records) > 1 and all(parse_price(r["price"])[0] is None for r in records):
        records = [{**records[0], "item": thread["title"]}]  # a bundle with one overall price
    for r in records or [{}]:
        text = r.get("price") or ""
        price, check = parse_price(text)
        if price is None and not text and len(records) <= 1:
            text = thread["title"]
            price, check = parse_price(text) if re.search(r"\bR\s*\d", text) else (None, False)
        # Zero means "make an offer" or a placeholder, not a free part
        price = price or None
        rows.append({
            "type": kind, "id": thread["id"], "title": thread["title"],
            "item": r.get("item") or thread["title"], "price": price,
            "price_text": r.get("price", ""), "check": check,
            "condition": r.get("condition", ""), "age": r.get("age", ""),
            "warranty": r.get("warranty", ""), "reason": r.get("reason", ""), "location": r.get("location", ""),
            "tag": thread["tag"], "posted": thread["posted"], "active": thread["active"],
            "link": thread["link"],
        })
    return rows


def read_section(kind, slug, get, cache):
    """Read one section. `cache` keeps opened adverts until the seller changes them."""
    threads = parse_index(get(f"{BASE}{slug}/"))
    if not threads:
        return []
    feed = parse_feed(get(f"{BASE}{slug}/index.rss"))
    rows = []
    for t in threads:
        if t["closed"] or t["tag"] not in SELLING or not recent(t["posted"]):
            continue
        body, cut = feed.get(t["id"], ("", True))
        records = parse_template(body)
        if not records or (cut and SEVERAL.search(t["title"])):
            hit = cache.get(t["id"])
            if hit and hit["active"] == t["active"]:
                records = hit["records"]
            else:
                post = first_post(get(t["link"]))
                records = parse_tables(post) or parse_template(post)
                cache[t["id"]] = {"active": t["active"], "records": records}
        rows += listings_for(t, kind, records)
    return rows


class SlowGetter:
    def __init__(self, on_load=lambda: None):
        self.last, self.on_load = 0.0, on_load

    def __call__(self, url):
        time.sleep(max(0, self.last + DELAY - time.monotonic()))
        try:
            return fetch(url)
        finally:
            self.last = time.monotonic()
            self.on_load()
