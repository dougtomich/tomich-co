#!/usr/bin/env python3
"""Build the tomich.co Shop: a landing page plus one page per brand.

Reads  _data/shop.json
Writes shop/index.html and shop/<brand-id>/index.html
(shop/shop.css is a hand-written static file).

To add a product: add one entry to the right brand's "products" list in
_data/shop.json (key = the code at the end of its payhip.com/b/ link; image may
be "" if the product has none yet), then run:
    python3 _tools/build_shop.py
To add a brand (e.g. the game): add a new entry to "lines".
"""
import json
import pathlib
from html import escape as e
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from site_nav import nav_links  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = json.loads((ROOT / "_data" / "shop.json").read_text(encoding="utf-8"))
META = DATA["meta"]
LINES = DATA["lines"]
SITE = "https://tomich.co"
PREVIEW = 3  # products shown per brand on the landing page

GA = """    <!-- Google tag (gtag.js) -->
    <script async src="https://www.googletagmanager.com/gtag/js?id=G-PMKMS0GTMC"></script>
    <script>
      window.dataLayer = window.dataLayer || [];
      function gtag(){dataLayer.push(arguments);}
      gtag('js', new Date());
      gtag('config', 'G-PMKMS0GTMC');
    </script>"""



def n_label(line):
    n = len(line["products"])
    return f"{n} {'product' if n == 1 else 'products'}"


def card(p, line):
    key = e(p["key"])
    badge = f'<span class="shop-badge">{e(p["badge"])}</span>' if p.get("badge") else ""
    guide = (f'\n            <a class="shop-guide" href="/exams/{e(p["guide"])}/">Exam guide and free practice quiz →</a>'
             if p.get("guide") else "")
    if p.get("image"):
        img = f'<img src="{e(p["image"])}" alt="{e(p["name"])}" loading="lazy" width="750" height="420">'
    else:
        img = f'<span class="shop-card-ph">{e(line["name"])}</span>'
    return f"""        <article class="shop-card">
          <div class="shop-card-img">{img}</div>
          <div class="shop-card-body">
            {badge}<h3>{e(p['name'])}</h3>
            <p>{e(p['blurb'])}</p>{guide}
            <div class="shop-card-foot">
              <span class="shop-price">{e(p['price'])}</span>
              <a href="https://payhip.com/b/{key}" class="payhip-buy-button shop-buy" data-theme="none" data-product="{key}" data-method="overlay" data-line="{e(line['id'])}">{'Get it free' if p['price'].lower() == 'free' else 'Buy now'}</a>
            </div>
          </div>
        </article>"""


def schema(lines, name):
    items, pos = [], 1
    for line in lines:
        for p in line["products"]:
            item = {"@type": "Product", "name": p["name"], "description": p["blurb"],
                    "brand": {"@type": "Brand", "name": line["name"]},
                    "offers": {"@type": "Offer", "price": "0" if p["price"].lower() == "free" else p["price"].lstrip("$"), "priceCurrency": "USD",
                               "availability": "https://schema.org/InStock", "url": f"https://payhip.com/b/{p['key']}"}}
            if p.get("image"):
                item["image"] = p["image"]
            items.append({"@type": "ListItem", "position": pos, "item": item})
            pos += 1
    return json.dumps({"@context": "https://schema.org", "@type": "ItemList", "name": name, "itemListElement": items}, indent=2)


def page(path, title, desc, body, lines, list_name):
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{e(title)}</title>
  <meta name="description" content="{e(desc)}">
  <link rel="canonical" href="{SITE}{path}">
  <meta property="og:title" content="{e(title)}">
  <meta property="og:description" content="{e(desc)}">
  <meta property="og:url" content="{SITE}{path}">
  <meta property="og:type" content="website">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="/css/style.css">
  <link rel="stylesheet" href="/shop/shop.css">
{GA}
  <script type="text/javascript" src="https://payhip.com/payhip.js"></script>
  <script type="application/ld+json">
{schema(lines, list_name)}
  </script>
</head>
<body>

<div class="page-wrapper">

  <header class="site-header">
    <a href="/" class="site-logo">tomich<em>.co</em></a>
    <nav class="site-nav">
{nav_links(path)}
    </nav>
  </header>

  <main class="main-content shop">
{body}
  </main>

  <section class="free-samples" aria-label="Free samples">
    <h2>Two free samples</h2>
    <p>Pick one and enter your email. You'll get the download right away, plus a copy by email.</p>
    <div class="free-samples-grid">
      <a href="https://payhip.com/b/84Y1r" class="payhip-buy-button free-sample" data-theme="none" data-product="84Y1r" data-method="overlay">
        <img src="/images/scripture-before-phone-sampler.jpg" alt="Scripture Before Phone 7-Day Sampler cover" width="500" height="647" loading="lazy">
        <span class="free-sample-text">
          <strong>Scripture Before Phone: 7-Day Sampler</strong>
          <span>The first week of the 40-day phone fast journal. Open God's word before you open your phone.</span>
          <span class="free-sample-btn">Get it free →</span>
        </span>
      </a>
      <a href="https://payhip.com/b/SVs4D" class="payhip-buy-button free-sample" data-theme="none" data-product="SVs4D" data-method="overlay">
        <img src="/images/before-the-crisis-starter.jpg" alt="The First Conversation starter kit cover" width="500" height="647" loading="lazy">
        <span class="free-sample-text">
          <strong>The First Conversation: Aging Parents Starter Kit</strong>
          <span>How to start the talk with your aging parents, what to say if they shut it down, and what care costs.</span>
          <span class="free-sample-btn">Get it free →</span>
        </span>
      </a>
    </div>
  </section>

  <footer class="site-footer">
    <div class="footer-links">
      <a href="/bible/">Bible Study</a>
      <a href="/about.html">About</a>
      <a href="/disclaimer.html">Disclaimer</a>
      <a href="mailto:doug@tomich.co">Contact</a>
    </div>
    <p>&copy; 2026 Tomich LLC. All rights reserved. | Amazon Associate</p>
  </footer>

</div>

<script>
  // Count buy clicks per brand in Google Analytics.
  document.querySelectorAll('.shop-buy').forEach(function (b) {{
    b.addEventListener('click', function () {{
      if (window.gtag) gtag('event', 'begin_checkout', {{ item_id: b.dataset.product, item_list_id: b.dataset.line }});
    }});
  }});
</script>

</body>
</html>
"""


def brand_tiles(current=None):
    tiles = []
    for l in LINES:
        cur = ' aria-current="page"' if l["id"] == current else ""
        tiles.append(f"""      <a class="shop-brand" href="/shop/{e(l['id'])}/" style="--line: {e(l['color'])};"{cur}>
        <span class="shop-brand-for">{e(l.get('for', ''))}</span>
        <strong>{e(l['name'])}</strong>
        <span class="shop-brand-n">{n_label(l)} →</span>
      </a>""")
    return '    <nav class="shop-brands" aria-label="Brands">\n' + "\n".join(tiles) + "\n    </nav>"


def line_head(l, h="h2", link=False):
    name = f'<a href="/shop/{e(l["id"])}/">{e(l["name"])}</a>' if link else e(l["name"])
    return f"""      <div class="shop-line-head">
        <{h}>{name}</{h}>
        <p>{e(l['tagline'])}</p>
      </div>"""


# ---------- Landing ----------
sections = []
for l in LINES:
    shown = l["products"][:PREVIEW]
    more = len(l["products"]) - len(shown)
    more_link = (f'\n      <p class="shop-more"><a href="/shop/{e(l["id"])}/">See all {len(l["products"])} {e(l["name"])} products →</a></p>'
                 if more > 0 else "")
    sections.append(f"""    <section class="shop-line" id="{e(l['id'])}" style="--line: {e(l['color'])};">
{line_head(l, link=True)}
      <div class="shop-grid">
{chr(10).join(card(p, l) for p in shown)}
      </div>{more_link}
    </section>""")

landing = f"""
    <div class="page-header">
      <h1>{e(META['title'])}</h1>
      <p>{e(META['intro'])}</p>
    </div>

{brand_tiles()}

{chr(10).join(sections)}
"""
total = sum(len(l["products"]) for l in LINES)
names = ", ".join(l["name"] for l in LINES)
(ROOT / "shop" / "index.html").write_text(page(
    "/shop/", "Shop | tomich.co",
    f"Courses, challenges and exam prep from {names}. Secure checkout through Payhip with instant download.",
    landing, LINES, "tomich.co Shop"), encoding="utf-8")

# ---------- Brand pages ----------
for l in LINES:
    note = f'\n      <p class="shop-note">{e(l["note"])}</p>' if l.get("note") else ""
    body = f"""
    <p class="shop-crumbs"><a href="/shop/">Shop</a> / {e(l['name'])}</p>

    <section class="shop-line shop-line-page" style="--line: {e(l['color'])};">
{line_head(l, h="h1")}
      <div class="shop-grid">
{chr(10).join(card(p, l) for p in l['products'])}
      </div>{note}
    </section>

    <h2 class="shop-other-h">More from the shop</h2>
{brand_tiles(current=l['id'])}
"""
    out = ROOT / "shop" / l["id"] / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page(f"/shop/{l['id']}/", f"{l['name']} | tomich.co Shop", l["tagline"], body, [l],
                        f"{l['name']} on tomich.co"), encoding="utf-8")

print(f"Wrote shop/index.html and {len(LINES)} brand pages: {total} products")

# Re-add search/AI metadata (canonical, Open Graph, JSON-LD) to the rebuilt pages.
import seo_head  # noqa: E402
seo_head.main()
