#!/usr/bin/env python3
"""Add search and AI-answer metadata to every tomich.co page.

For each page (the /bible/ app and redirect pages are skipped) it fills in,
between <!-- seo:start --> and <!-- seo:end --> before </head>, whatever the
page is missing: canonical link, Open Graph and Twitter card tags, favicon,
and JSON-LD (breadcrumbs everywhere; WebSite/Person/Organization on the home
page; Product + review on gear pages, built from the review text already on
the page). It also marks Amazon links rel="sponsored". Safe to re-run:
    python3 _tools/seo_head.py
"""
import html
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = "https://tomich.co"
OG_IMAGE = f"{SITE}/images/og-default.png"
PERSON = {"@type": "Person", "@id": f"{SITE}/#doug", "name": "Doug Tomich", "url": f"{SITE}/",
          "sameAs": ["https://www.instagram.com/dougtomichtx/"]}
ORG = {"@type": "Organization", "@id": f"{SITE}/#org", "name": "Tomich LLC", "url": f"{SITE}/",
       "logo": f"{SITE}/favicon.svg", "founder": {"@id": f"{SITE}/#doug"}}

# url path -> breadcrumb trail of (name, path)
FT = ("Field Tested", "/field-tested/")
TR = ("Training", "/training/")
CRUMBS = {
    "/field-tested/": [FT],
    "/ultrarunning/": [FT, ("Ultrarunning", "/ultrarunning/")],
    "/f3/": [FT, ("F3 / Outdoor Fitness", "/f3/")],
    "/kilimanjaro/": [FT, ("Kilimanjaro", "/kilimanjaro/")],
    "/kilimanjaro/operators/": [FT, ("Kilimanjaro", "/kilimanjaro/"), ("Operators Directory", "/kilimanjaro/operators/")],
    "/kilimanjaro/operators/about/": [FT, ("Kilimanjaro", "/kilimanjaro/"), ("Operators Directory", "/kilimanjaro/operators/"), ("About", "/kilimanjaro/operators/about/")],
    "/lifestyle/": [FT, ("Everyday", "/lifestyle/")],
    "/training/": [TR],
    "/strength/": [TR, ("Strength Routine", "/strength/")],
    "/ultrarunning/races/": [TR, ("Texas Race Directory", "/ultrarunning/races/")],
    "/ultrarunning/races/about/": [TR, ("Texas Race Directory", "/ultrarunning/races/"), ("About", "/ultrarunning/races/about/")],
    "/shop/": [("Shop", "/shop/")],
    "/shop/career-fluent/": [("Shop", "/shop/"), ("Career Fluent", "/shop/career-fluent/")],
    "/shop/small-reps/": [("Shop", "/shop/"), ("Small Reps", "/shop/small-reps/")],
    "/shop/license-ready/": [("Shop", "/shop/"), ("License Ready", "/shop/license-ready/")],
    "/about.html": [("About", "/about.html")],
    "/disclaimer.html": [("Disclaimer", "/disclaimer.html")],
    "/privacy.html": [("Privacy", "/privacy.html")],
}
# License Ready exam guides (built by build_exams.py from _data/exams.json)
_LR = [("Shop", "/shop/"), ("License Ready", "/shop/license-ready/"), ("Exam guides", "/exams/")]
CRUMBS["/exams/"] = _LR
for _x in json.loads((ROOT / "_data" / "exams.json").read_text(encoding="utf-8"))["exams"]:
    CRUMBS[f"/exams/{_x['slug']}/"] = _LR + [(_x["short"], f"/exams/{_x['slug']}/")]
CRUMBS["/bible-quiz/"] = [("Bible Quiz", "/bible-quiz/")]
# Blog (built by build_blog.py from _data/blog/posts.json)
CRUMBS["/blog/"] = [("Blog", "/blog/")]
for _p in json.loads((ROOT / "_data" / "blog" / "posts.json").read_text(encoding="utf-8"))["posts"]:
    CRUMBS[f"/blog/{_p['slug']}/"] = [("Blog", "/blog/"), (_p["title"], f"/blog/{_p['slug']}/")]
GEAR = {"/ultrarunning/", "/f3/", "/kilimanjaro/", "/lifestyle/"}
SKIP = {"small-reps.html", "404.html"}

BLOCK_RE = re.compile(r"\n?\s*<!-- seo:start -->.*?<!-- seo:end -->", re.S)


def url_path(f):
    rel = f.relative_to(ROOT).as_posix()
    return "/" + (rel[: -len("index.html")] if rel.endswith("index.html") else rel)


def meta(head, attr, key):
    m = re.search(rf'<meta\s+{attr}="{re.escape(key)}"\s+content="([^"]*)"', head)
    return html.unescape(m.group(1)) if m else None


def text(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s)).strip()


def breadcrumbs(path):
    trail = [("Home", "/")] + CRUMBS.get(path, [])
    return {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": SITE + p} for i, (n, p) in enumerate(trail)]}


def gear_items(body, path):
    items = []
    for card in re.findall(r'<div class="product-card">(.*?)\n\s*</div>\s*\n\s*</div>', body, re.S):
        name = re.search(r"<h3>(.*?)</h3>", card, re.S)
        review = re.search(r'<p class="review">(.*?)</p>', card, re.S)
        if not name:
            continue
        item = {"@type": "Product", "name": text(name.group(1))}
        img = re.search(r'<img[^>]*src="(/images/[^"]+)"', card)
        if img:
            item["image"] = SITE + img.group(1)
        if review and text(review.group(1)):
            item["review"] = {"@type": "Review", "author": {"@id": f"{SITE}/#doug"},
                              "reviewBody": re.sub(r"\s+", " ", text(review.group(1)))}
        items.append(item)
    if not items:
        return None
    return {"@type": "ItemList", "name": "Gear Doug Tomich uses", "url": SITE + path,
            "itemListElement": [{"@type": "ListItem", "position": i + 1, "item": it} for i, it in enumerate(items)]}


def process(f):
    s = f.read_text(encoding="utf-8")
    s = BLOCK_RE.sub("", s)
    path = url_path(f)
    head = s[: s.index("</head>")]
    title = text(re.search(r"<title>(.*?)</title>", head, re.S).group(1))
    desc = meta(head, "name", "description") or ""
    tags = []
    if 'rel="canonical"' not in head:
        tags.append(f'<link rel="canonical" href="{SITE}{path}">')
    if 'rel="icon"' not in head:
        tags.append('<link rel="icon" href="/favicon.svg" type="image/svg+xml">')
    og = {"og:title": title, "og:description": desc, "og:url": SITE + path,
          "og:type": "website", "og:site_name": "tomich.co", "og:image": OG_IMAGE}
    for k, v in og.items():
        if f'property="{k}"' not in head and v:
            tags.append(f'<meta property="{k}" content="{html.escape(v, quote=True)}">')
    if 'name="twitter:card"' not in head:
        tags.append('<meta name="twitter:card" content="summary_large_image">')
    graph = []
    if path == "/":
        graph += [{"@type": "WebSite", "@id": f"{SITE}/#site", "name": "tomich.co", "url": f"{SITE}/",
                   "publisher": {"@id": f"{SITE}/#org"}}, PERSON, ORG]
    else:
        graph.append(breadcrumbs(path))
    if path in GEAR:
        gi = gear_items(s, path)
        if gi:
            graph.append(gi)
    if graph:
        ld = json.dumps({"@context": "https://schema.org", "@graph": graph}, indent=2, ensure_ascii=False)
        tags.append(f'<script type="application/ld+json">\n{ld}\n  </script>')
    block = "\n  <!-- seo:start -->\n  " + "\n  ".join(tags) + "\n  <!-- seo:end -->\n"
    s = s.replace("</head>", block + "</head>", 1)
    # Amazon affiliate links: rel="nofollow sponsored noopener"
    def fix(m):
        a = m.group(0)
        if "rel=" in a:
            return re.sub(r'rel="([^"]*)"', lambda r: 'rel="' + " ".join(dict.fromkeys(r.group(1).split() + ["nofollow", "sponsored", "noopener"])) + '"', a)
        return a[:-1] + ' rel="nofollow sponsored noopener">'
    s = re.sub(r'<a [^>]*href="https://(?:www\.)?(?:amazon\.com|amzn\.to)[^"]*"[^>]*>', fix, s)
    f.write_text(s, encoding="utf-8")
    return path


def main():
    done = []
    for f in sorted(ROOT.rglob("*.html")):
        rel = f.relative_to(ROOT).as_posix()
        if rel.startswith(("bible/", "_", ".")) or rel in SKIP:
            continue
        done.append(process(f))
    print(f"SEO tags checked on {len(done)} pages")


if __name__ == "__main__":
    main()
