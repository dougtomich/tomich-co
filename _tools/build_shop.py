#!/usr/bin/env python3
"""Build the tomich.co Shop page.

Reads  _data/shop.json
Writes shop/index.html  (shop/shop.css is a hand-written static file).

To add a product: add one entry to the right line's "products" list in
_data/shop.json (key = the code at the end of its payhip.com/b/ link), then run:
    python3 _tools/build_shop.py
To add a product line (e.g. the game): add a new entry to "lines".
"""
import json
import pathlib
from html import escape as e

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = json.loads((ROOT / "_data" / "shop.json").read_text(encoding="utf-8"))
META = DATA["meta"]
LINES = DATA["lines"]
SITE = "https://tomich.co"

GA = """    <!-- Google tag (gtag.js) -->
    <script async src="https://www.googletagmanager.com/gtag/js?id=G-PMKMS0GTMC"></script>
    <script>
      window.dataLayer = window.dataLayer || [];
      function gtag(){dataLayer.push(arguments);}
      gtag('js', new Date());
      gtag('config', 'G-PMKMS0GTMC');
    </script>"""

NAV = [("/ultrarunning/", "Ultrarunning"), ("/f3/", "F3 Fitness"), ("/strength/", "Strength"),
       ("/kilimanjaro/", "Kilimanjaro"), ("/kilimanjaro/operators/", "Kili Directory"),
       ("/lifestyle/", "Lifestyle"), ("/shop/", "Shop"), ("/bible/", "Bible Study"), ("/about.html", "About")]


def nav():
    out = []
    for href, label in NAV:
        cls = ' class="active"' if href == "/shop/" else ""
        out.append(f'      <a href="{href}"{cls}>{label}</a>')
    return "\n".join(out)


def card(p, line):
    key = e(p["key"])
    badge = f'<span class="shop-badge">{e(p["badge"])}</span>' if p.get("badge") else ""
    return f"""        <article class="shop-card">
          <div class="shop-card-img"><img src="{e(p['image'])}" alt="{e(p['name'])}" loading="lazy" width="750" height="420"></div>
          <div class="shop-card-body">
            {badge}<h3>{e(p['name'])}</h3>
            <p>{e(p['blurb'])}</p>
            <div class="shop-card-foot">
              <span class="shop-price">{e(p['price'])}</span>
              <a href="https://payhip.com/b/{key}" class="payhip-buy-button shop-buy" data-theme="none" data-product="{key}" data-method="overlay" data-line="{e(line['id'])}">Buy now</a>
            </div>
          </div>
        </article>"""


def section(line):
    cards = "\n".join(card(p, line) for p in line["products"])
    note = f'\n      <p class="shop-note">{e(line["note"])}</p>' if line.get("note") else ""
    return f"""    <section class="shop-line" id="{e(line['id'])}" style="--line: {e(line['color'])};">
      <div class="shop-line-head">
        <h2>{e(line['name'])}</h2>
        <p>{e(line['tagline'])}</p>
      </div>
      <div class="shop-grid">
{cards}
      </div>{note}
    </section>"""


def jump():
    chips = "\n".join(
        f'      <a href="#{e(l["id"])}" style="--line: {e(l["color"])};">{e(l["name"])} <span>{len(l["products"])}</span></a>'
        for l in LINES)
    return f'    <nav class="shop-jump" aria-label="Product lines">\n{chips}\n    </nav>'


def schema():
    items = []
    pos = 1
    for line in LINES:
        for p in line["products"]:
            items.append({
                "@type": "ListItem", "position": pos,
                "item": {
                    "@type": "Product", "name": p["name"], "description": p["blurb"], "image": p["image"],
                    "brand": {"@type": "Brand", "name": line["name"]},
                    "offers": {"@type": "Offer", "price": p["price"].lstrip("$"), "priceCurrency": "USD",
                               "availability": "https://schema.org/InStock",
                               "url": f"https://payhip.com/b/{p['key']}"},
                },
            })
            pos += 1
    return json.dumps({"@context": "https://schema.org", "@type": "ItemList", "name": "tomich.co Shop",
                       "itemListElement": items}, indent=2)


html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Shop — Small Reps challenges and License Ready exam prep | tomich.co</title>
  <meta name="description" content="Small Reps 21-day challenges and License Ready Texas licensing exam prep courses. Secure checkout through Payhip with instant download.">
  <link rel="canonical" href="{SITE}/shop/">
  <meta property="og:title" content="Shop | tomich.co">
  <meta property="og:description" content="Small Reps 21-day challenges and License Ready Texas exam prep.">
  <meta property="og:url" content="{SITE}/shop/">
  <meta property="og:type" content="website">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="../css/style.css">
  <link rel="stylesheet" href="shop.css">
{GA}
  <script type="text/javascript" src="https://payhip.com/payhip.js"></script>
  <script type="application/ld+json">
{schema()}
  </script>
</head>
<body>

<div class="page-wrapper">

  <header class="site-header">
    <a href="/" class="site-logo">tomich<em>.co</em></a>
    <nav class="site-nav">
{nav()}
    </nav>
  </header>

  <main class="main-content shop">

    <div class="page-header">
      <h1>{e(META['title'])}</h1>
      <p>{e(META['intro'])}</p>
    </div>

{jump()}

{chr(10).join(section(l) for l in LINES)}

  </main>

  <!-- ========== NEWSLETTER SIGNUP ========== -->
  <section class="newsletter-signup" aria-label="Newsletter">
    <h2>Stay in the Loop</h2>
    <p>Get new gear reviews, trail reports, and honest recommendations — no spam, unsubscribe anytime.</p>
    <a href="https://dougtomich.beehiiv.com/subscribe" class="newsletter-btn" target="_blank" rel="noopener">Subscribe Free →</a>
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
  // Count buy clicks per product line in Google Analytics.
  document.querySelectorAll('.shop-buy').forEach(function (b) {{
    b.addEventListener('click', function () {{
      if (window.gtag) gtag('event', 'begin_checkout', {{ item_id: b.dataset.product, item_list_id: b.dataset.line }});
    }});
  }});
</script>

</body>
</html>
"""

(ROOT / "shop" / "index.html").write_text(html, encoding="utf-8")
print(f"Wrote shop/index.html: {sum(len(l['products']) for l in LINES)} products in {len(LINES)} lines")
