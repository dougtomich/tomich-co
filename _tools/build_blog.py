#!/usr/bin/env python3
"""Build the tomich.co blog: /blog/ plus one page per post.

Reads  _data/blog/posts.json (titles, dates, product links) and
       _data/blog/<slug>.html (the post body, plain HTML)
Writes blog/index.html and blog/<slug>/index.html, and keeps the blog
entries in sitemap.xml and llms.txt current.

To add a post: write _data/blog/<slug>.html, add an entry to posts.json
(newest first), then run:
    python3 _tools/build_blog.py && python3 _tools/seo_head.py
"""
import datetime
import json
import pathlib
import re
import sys
from html import escape as e

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from site_nav import nav_links  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "_data" / "blog"
DATA = json.loads((SRC / "posts.json").read_text(encoding="utf-8"))
SITE = "https://tomich.co"

GA = """    <!-- Google tag (gtag.js) -->
    <script async src="https://www.googletagmanager.com/gtag/js?id=G-PMKMS0GTMC"></script>
    <script>
      window.dataLayer = window.dataLayer || [];
      function gtag(){dataLayer.push(arguments);}
      gtag('js', new Date());
      gtag('config', 'G-PMKMS0GTMC');
    </script>"""


def nice_date(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d.strftime('%B')} {d.day}, {d.year}"


def page(title, desc, path, body, extra_head=""):
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{e(title)}</title>
  <meta name="description" content="{e(desc)}">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="/css/style.css">
{GA}
{extra_head}</head>
<body>

<div class="page-wrapper">

  <header class="site-header">
    <a href="/" class="site-logo">tomich<em>.co</em></a>
    <nav class="site-nav">
{nav_links(path)}
    </nav>
  </header>

  <main class="main-content blog">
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
      <a href="/blog/">Blog</a>
      <a href="/bible/">Bible Study</a>
      <a href="/about.html">About</a>
      <a href="/disclaimer.html">Disclaimer</a>
      <a href="/privacy.html">Privacy</a>
      <a href="mailto:doug@tomich.co">Contact</a>
    </div>
    <p>&copy; 2026 Tomich LLC. All rights reserved. | Amazon Associate</p>
  </footer>

</div>

<script type="text/javascript" src="https://payhip.com/payhip.js"></script>
</body>
</html>
"""


def cta(c):
    links = "\n".join(
        f'        <a href="{e(l["url"])}" class="payhip-buy-button blog-cta-btn{" blog-cta-btn-2" if i else ""}" '
        f'data-theme="none" data-product="{e(l["key"])}" data-method="overlay">{e(l["label"])}</a>'
        for i, l in enumerate(c["links"]))
    return f"""    <aside class="blog-cta" aria-label="Related product">
      <h2>{e(c['heading'])}</h2>
      <p>{e(c['text'])}</p>
      <div class="blog-cta-links">
{links}
      </div>
      <p class="blog-cta-note">Checkout runs through Payhip, which emails your download. See everything in the <a href="/shop/small-reps/">Small Reps shop</a>.</p>
    </aside>"""


def post_page(p, others):
    path = f"/blog/{p['slug']}/"
    body_html = (SRC / f"{p['slug']}.html").read_text(encoding="utf-8").strip()
    body_html = "\n".join("      " + ln if ln else "" for ln in body_html.splitlines())
    more = "\n".join(f'        <li><a href="/blog/{e(o["slug"])}/">{e(o["title"])}</a></li>' for o in others)
    ld = {"@context": "https://schema.org", "@type": "BlogPosting", "headline": p["title"],
          "description": p["description"], "datePublished": p["date"], "dateModified": p.get("updated", p["date"]),
          "author": {"@id": f"{SITE}/#doug", "@type": "Person", "name": "Doug Tomich", "url": f"{SITE}/about.html"},
          "publisher": {"@id": f"{SITE}/#org", "@type": "Organization", "name": "Tomich LLC"},
          "mainEntityOfPage": SITE + path}
    head = f'  <script type="application/ld+json">\n{json.dumps(ld, indent=2, ensure_ascii=False)}\n  </script>\n'
    body = f"""
    <article class="blog-post">
      <p class="shop-crumbs"><a href="/blog/">Blog</a> / {e(p['topic'])}</p>
      <header class="page-header">
        <h1>{e(p['title'])}</h1>
        <p class="byline">By Doug Tomich · {nice_date(p['date'])} · {p['minutes']} min read</p>
      </header>
      <div class="blog-body">
{body_html}
      </div>
{cta(p['cta'])}
    </article>

    <section class="blog-more" aria-label="More posts">
      <h2>More from the blog</h2>
      <ul>
{more}
      </ul>
    </section>
"""
    return page(f"{p['title']} — tomich.co", p["description"], path, body, head)


def index_page(posts):
    cards = "\n".join(f"""      <a class="blog-card" href="/blog/{e(p['slug'])}/">
        <span class="blog-card-topic">{e(p['topic'])}</span>
        <h2>{e(p['title'])}</h2>
        <p>{e(p['description'])}</p>
        <span class="blog-card-meta">{nice_date(p['date'])} · {p['minutes']} min read</span>
      </a>""" for p in posts)
    meta = DATA["meta"]
    body = f"""
    <div class="page-header">
      <h1>{e(meta['title'])}</h1>
      <p>{e(meta['intro'])}</p>
    </div>

    <section class="blog-list">
{cards}
    </section>
"""
    return page("Blog — tomich.co", meta["intro"], "/blog/", body)


def update_sitemap(posts):
    f = ROOT / "sitemap.xml"
    s = f.read_text(encoding="utf-8")
    s = re.sub(r"  <url>\n    <loc>https://tomich\.co/blog/[^<]*</loc>\n    <lastmod>[^<]*</lastmod>\n  </url>\n", "", s)
    urls = [("/blog/", max(p.get("updated", p["date"]) for p in posts))] + \
           [(f"/blog/{p['slug']}/", p.get("updated", p["date"])) for p in posts]
    block = "".join(f"  <url>\n    <loc>{SITE}{u}</loc>\n    <lastmod>{d}</lastmod>\n  </url>\n" for u, d in urls)
    f.write_text(s.replace("</urlset>", block + "</urlset>"), encoding="utf-8")


def update_llms(posts):
    f = ROOT / "llms.txt"
    s = f.read_text(encoding="utf-8")
    s = re.sub(r"## Blog\n.*?\n\n", "", s, flags=re.S)
    lines = [f"- [Blog]({SITE}/blog/): practical guides on faith habits, family, training and gear"] + \
            [f"- [{p['title']}]({SITE}/blog/{p['slug']}/): {p['description']}" for p in posts]
    block = "## Blog\n" + "\n".join(lines) + "\n\n"
    s = s.replace("## Other\n", block + "## Other\n", 1)
    f.write_text(s, encoding="utf-8")


def main():
    posts = DATA["posts"]
    out = ROOT / "blog"
    out.mkdir(exist_ok=True)
    (out / "index.html").write_text(index_page(posts), encoding="utf-8")
    for p in posts:
        d = out / p["slug"]
        d.mkdir(exist_ok=True)
        others = [o for o in posts if o["slug"] != p["slug"]][:3]
        (d / "index.html").write_text(post_page(p, others), encoding="utf-8")
    update_sitemap(posts)
    update_llms(posts)
    print(f"Blog built: {len(posts)} posts")


if __name__ == "__main__":
    main()
