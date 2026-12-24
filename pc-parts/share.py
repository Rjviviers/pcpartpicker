"""Makes one self-contained page of a build, to send to somebody else."""
from datetime import date
from html import escape

STYLE = """
:root{color-scheme:dark light;--bg:#0c0c0e;--card:#1a1a1d;--ink:#fafafa;--soft:#a3a3ad;--line:#3b3b42;--go:#ffa02e}
@media(prefers-color-scheme:light){:root{--bg:#f2f2f4;--card:#fff;--ink:#18181b;--soft:#5c5c66;--line:#d2d2d8;--go:#a34f00}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.45 "Segoe UI",system-ui,sans-serif}
main{max-width:760px;margin:auto;padding:28px 16px 48px}h1{font-size:26px;letter-spacing:-.02em;margin:0}p{margin:6px 0}
.soft{color:var(--soft);font-size:14px}ul{list-style:none;margin:20px 0;padding:0;background:var(--card);border:1px solid var(--line);border-radius:6px}
li{display:flex;gap:4px 20px;justify-content:space-between;align-items:center;flex-wrap:wrap;padding:14px 16px}li+li{border-top:1px solid var(--line)}
li>div{flex:1 1 280px;min-width:0;overflow-wrap:anywhere}b{font-variant-numeric:tabular-nums;white-space:nowrap;font-size:18px}
a{color:var(--go);font-size:14px;font-weight:600}.total{display:flex;justify-content:space-between;font-size:22px;font-weight:700;padding:0 16px}.total b{font-size:26px}
"""


def rand(n):
    return "R" + f"{n:,}".replace(",", " ")


def page(plan, order):
    """`plan` is the build from app.snapshot(). The budget is left out on purpose."""
    items = []
    for p in sorted(plan["parts"], key=lambda p: order.index(p["type"])):
        price = p["paid"] if p["paid"] is not None else p["now"]
        link = ""
        if p["link"].startswith("https://carbonite.co.za/"):
            link = f'<a href="{escape(p["link"])}" target="_blank" rel="noopener noreferrer" ' \
                   f'aria-label="See the advert for {escape(p["item"])}">See the advert</a>'
        gone = "" if p["listed"] else '<p class="soft">This advert may be gone.</p>'
        items.append(f'<li><div><span class="soft">{escape(p["type"])}</span><br><strong>{escape(p["item"])}</strong>'
                     f'{gone}<p>{link}</p></div><b>{"Ask the seller" if price is None else rand(price)}</b></li>')
    unpriced = plan["unpriced"]
    extra = f'{unpriced} {"part has" if unpriced == 1 else "parts have"} no price yet and {"is" if unpriced == 1 else "are"} not in the total. ' if unpriced else ""
    today = date.today()
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>PC build</title><link rel="icon" href="data:,"><style>{STYLE}</style></head><body><main>
<h1>PC build</h1><p class="soft">Second-hand parts from Carbonite, as of {today.day} {today:%B %Y}</p>
<ul>{"".join(items) or "<li>No parts picked yet.</li>"}</ul>
<div class="total"><span>Total</span><b>{rand(plan["total"])}</b></div>
<p class="soft" style="padding:0 16px">{extra}Delivery is not included. Prices can change and parts can sell at any time.</p>
</main></body></html>
"""
