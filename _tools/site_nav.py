#!/usr/bin/env python3
"""One place for the tomich.co top menu.

Edit NAV (labels or order) or SECTIONS (which pages light up which menu item),
then run:
    python3 _tools/site_nav.py
It rewrites the <nav class="site-nav"> block in every .html page (the Bible
app under /bible/ has its own menu and is skipped). build_shop.py and
build_races.py import nav_links() from here, so rebuilt pages match.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent

NAV = [
    ("/shop/", "Shop"),
    ("/field-tested/", "Field Tested"),
    ("/training/", "Training"),
    ("/bible/", "Bible Study"),
    ("/blog/", "Blog"),
    ("/about.html", "About"),
]

# URL prefix -> menu item it belongs to. Longest match wins.
SECTIONS = {
    "/shop/": "/shop/",
    "/exams/": "/shop/",
    "/field-tested/": "/field-tested/",
    "/ultrarunning/": "/field-tested/",
    "/f3/": "/field-tested/",
    "/kilimanjaro/": "/field-tested/",
    "/lifestyle/": "/field-tested/",
    "/training/": "/training/",
    "/strength/": "/training/",
    "/ultrarunning/races/": "/training/",
    "/bible/": "/bible/",
    "/bible-quiz/": "/bible/",
    "/blog/": "/blog/",
    "/about.html": "/about.html",
}


def active_for(url_path):
    best = ""
    for prefix in SECTIONS:
        if url_path.startswith(prefix) and len(prefix) > len(best):
            best = prefix
    return SECTIONS.get(best)


def nav_links(url_path, indent="      "):
    act = active_for(url_path)
    return "\n".join(f'{indent}<a href="{h}"{" class=\"active\"" if h == act else ""}>{l}</a>' for h, l in NAV)


def url_path_of(file):
    rel = file.relative_to(ROOT).as_posix()
    if rel.endswith("index.html"):
        rel = rel[: -len("index.html")]
    return "/" + rel


NAV_RE = re.compile(r'(<nav class="site-nav"[^>]*>\n)(.*?)(\n\s*</nav>)', re.S)


def main():
    changed = 0
    for f in sorted(ROOT.rglob("*.html")):
        rel = f.relative_to(ROOT).as_posix()
        if rel.startswith(("bible/", "_", ".")):
            continue
        s = f.read_text(encoding="utf-8")
        m = NAV_RE.search(s)
        if not m:
            continue
        new = s[: m.start(2)] + nav_links(url_path_of(f)) + s[m.end(2):]
        if new != s:
            f.write_text(new, encoding="utf-8")
            changed += 1
    print(f"Menu updated on {changed} pages")


if __name__ == "__main__":
    main()
