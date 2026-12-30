#!/usr/bin/env python3
"""Build the Texas ultra and trail race directory pages.

Reads  _data/texas-races.json
Writes ultrarunning/races/index.html and ultrarunning/races/about/index.html
(races.css and app.js in ultrarunning/races/ are hand-written static files).

Usage:  python3 _tools/build_races.py
Refresh the data by editing _data/texas-races.json (or regenerating it), bump
meta.lastChecked / meta.lastCheckedLabel, then run this script.
"""
import json
import pathlib
from collections import Counter
from html import escape as e

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = json.loads((ROOT / "_data" / "texas-races.json").read_text(encoding="utf-8"))
RACES = DATA["races"]
META = DATA["meta"]
N = len(RACES)
SITE = "https://tomich.co"

MONTHS = [("Jan", "January"), ("Feb", "February"), ("Mar", "March"), ("Apr", "April"), ("May", "May"), ("Jun", "June"),
          ("Jul", "July"), ("Aug", "August"), ("Sep", "September"), ("Oct", "October"), ("Nov", "November"), ("Dec", "December")]
MONTH_FULL = dict(MONTHS)
BUCKETS = [("50K", "50K (about 50–58K)"), ("50 mile", "50 mile (about 50–53 mi)"), ("100K", "100K (100–108K)"),
           ("100 mile", "100 mile"), ("Timed", "Timed (6 hours and up)"), ("Backyard", "Backyard / last person standing"),
           ("Other", "Other ultra (30–40 mi, 60K, 96 mi, 135 mi, 200K+)")]
REGION_ORDER = ["Houston & Gulf Coast", "Austin & Central Texas", "Hill Country & San Antonio", "DFW & North Texas",
                "East Texas & Piney Woods", "West Texas & Panhandle", "South Texas & Coast"]

GA = """    <!-- Google tag (gtag.js) -->
    <script async src="https://www.googletagmanager.com/gtag/js?id=G-PMKMS0GTMC"></script>
    <script>
      window.dataLayer = window.dataLayer || [];
      function gtag(){dataLayer.push(arguments);}
      gtag('js', new Date());
      gtag('config', 'G-PMKMS0GTMC');
    </script>"""

import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from site_nav import nav_links  # noqa: E402


def nav(url_path):
    return f"""  <header class="site-header">
    <a href="/" class="site-logo">tomich<em>.co</em></a>
    <nav class="site-nav" aria-label="Site">
{nav_links(url_path)}
    </nav>
  </header>"""

FOOT = """  <section class="free-samples" aria-label="Free samples">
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
      <a href="/about.html">About</a>
      <a href="/disclaimer.html">Disclaimer</a>
      <a href="/privacy.html">Privacy</a>
      <a href="mailto:doug@tomich.co">Contact</a>
    </div>
    <p>&copy; 2026 Tomich LLC. All rights reserved. | Amazon Associate</p>
  </footer>"""


def head(title, desc, path, extra=""):
    url = SITE + path
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{e(title)}</title>
  <meta name="description" content="{e(desc)}">
  <meta name="robots" content="index, follow">
  <link rel="canonical" href="{url}">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="Tomich.co">
  <meta property="og:title" content="{e(title)}">
  <meta property="og:description" content="{e(desc)}">
  <meta property="og:url" content="{url}">
  <meta name="twitter:card" content="summary">
  <meta name="twitter:title" content="{e(title)}">
  <meta name="twitter:description" content="{e(desc)}">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="/css/style.css">
  <link rel="stylesheet" href="/ultrarunning/races/races.css">
{extra}{GA}
</head>"""


def card(r):
    buckets = "|".join(r["buckets"])
    search = " ".join([r["name"], r["city"], r["region"], MONTH_FULL[r["month"]], " ".join(r["distances"]), r["terrain"], r["terrainNote"]])
    ran = bool(r["ran"])
    cls = "race-card is-ran" if ran else "race-card"
    name_html = e(r["name"])
    link = r["official"] or r["signup"]
    h3 = f'<a href="{e(link)}" target="_blank" rel="noopener noreferrer">{name_html}<span class="sr-only"> (race website opens in a new tab)</span></a>' if link else name_html
    badge = ""
    if ran:
        badge = f'<span class="doug-ran" title="{e(r["ran"])}"><span aria-hidden="true">★</span> {e(r.get("badgeLabel") or "Doug ran this")}<span class="sr-only">. {e(r["ran"])}</span></span>'
    chips = "".join(f"<li>{e(d)}</li>" for d in r["distances"])
    terrain = e(r["terrain"]) + (": " + e(r["terrainNote"]) if r["terrainNote"] else "")
    notes = ""
    if ran:
        notes += f'<p class="card-note"><strong>Doug ran this:</strong> {e(r["ran"])}</p>'
    if r["note"]:
        notes += f'<p class="card-note">{e(r["note"])}</p>'
    if r["signupNote"]:
        notes += f'<p class="card-note">{e(r["signupNote"])}</p>'
    btns = []
    if r["official"] and r["signup"] and r["official"] != r["signup"]:
        btns.append(f'<a class="button secondary" href="{e(r["official"])}" target="_blank" rel="noopener noreferrer">Official site<span class="sr-only"> for {name_html} (opens in a new tab)</span> <span aria-hidden="true">↗</span></a>')
        btns.append(f'<a class="button" href="{e(r["signup"])}" target="_blank" rel="noopener noreferrer">Sign up<span class="sr-only"> for {name_html} (opens in a new tab)</span> <span aria-hidden="true">↗</span></a>')
    elif r["official"] and r["signup"]:
        btns.append(f'<a class="button" href="{e(r["signup"])}" target="_blank" rel="noopener noreferrer">Race page &amp; sign-up<span class="sr-only"> for {name_html} (opens in a new tab)</span> <span aria-hidden="true">↗</span></a>')
    elif r["official"]:
        btns.append(f'<a class="button secondary" href="{e(r["official"])}" target="_blank" rel="noopener noreferrer">Official site &amp; registration<span class="sr-only"> for {name_html} (opens in a new tab)</span> <span aria-hidden="true">↗</span></a>')
    else:
        btns.append(f'<a class="button" href="{e(r["signup"])}" target="_blank" rel="noopener noreferrer">Sign up<span class="sr-only"> for {name_html} (opens in a new tab)</span> <span aria-hidden="true">↗</span></a>')
    return f"""        <article class="{cls}" id="{e(r["id"])}" data-name="{e(r["name"])}" data-month="{e(r["month"])}" data-region="{e(r["region"])}" data-buckets="{e(buckets)}" data-ran="{1 if ran else 0}" data-search="{e(search)}">
          <div class="card-top"><p class="location">{e(r["city"])} · {e(r["region"])}</p><span class="month-tag" title="Usual month; check the sign-up page for this year’s date">{MONTH_FULL[r["month"]]}</span></div>
          <h3>{h3}{badge}</h3>
          <ul class="chips" aria-label="Distances">{chips}</ul>
          <dl><div><dt>Terrain</dt><dd>{terrain}</dd></div></dl>
          {notes}
          <div class="card-bottom">{"".join(btns)}</div>
        </article>"""


def build_index():
    bc = Counter(b for r in RACES for b in r["buckets"])
    title = "Texas Ultramarathon & Trail Race Directory | Tomich.co"
    desc = (f"Browse {N} Texas ultramarathons and trail races: 50K, 50 mile, 100K, 100 mile, timed and backyard formats. "
            "Filter by distance, month and region, with links to each race website and sign-up page.")
    dist_opts = "".join(f'<option value="{e(k)}">{e(v)}</option>' for k, v in BUCKETS)
    month_opts = "".join(f'<option value="{k}">{v}</option>' for k, v in MONTHS)
    region_opts = "".join(f'<option value="{e(x)}">{e(x)}</option>' for x in REGION_ORDER)
    cards = "\n".join(card(r) for r in RACES)
    ld = {
        "@context": "https://schema.org", "@type": "CollectionPage", "name": title, "url": SITE + "/ultrarunning/races/",
        "description": desc, "isPartOf": {"@type": "WebSite", "name": "Tomich.co", "url": SITE + "/"},
        "about": "Texas ultramarathon and trail races", "dateModified": META["lastChecked"],
    }
    body = f"""
<body>
<div class="rdir"><a class="skip-link" href="#directory">Skip to races</a></div>

<div class="page-wrapper">

{nav("/ultrarunning/races/")}

  <main class="main-content rd-wide">
    <div class="rdir">
      <nav class="rd-crumbs" aria-label="Breadcrumb"><a href="/training/">Training</a> <span aria-hidden="true">›</span> Texas race directory</nav>

    <section class="rd-hero" aria-labelledby="page-title">
      <div><p class="eyebrow">Texas ultra &amp; trail race directory</p><h1 id="page-title">Find your next Texas ultra.</h1>
      <p class="hero-copy">{N} Texas ultramarathons and trail races, from 50Ks to 100-milers, plus timed events and backyard ultras. Filter by distance, month and region, then jump to the race site or its sign-up page.</p>
      <div class="hero-links"><a class="button" href="#directory">Explore the races <span aria-hidden="true">↓</span></a><a href="/ultrarunning/races/about/">How this list was built</a></div></div>
      <aside class="snapshot" aria-label="Directory snapshot"><strong>{N}</strong><span>Texas races in this snapshot</span><p>Last checked: <time datetime="{META["lastChecked"]}">{e(META["lastCheckedLabel"])}</time></p><p class="small">A starting point, not a ranking or an endorsement.</p></aside>
    </section>
    <div class="reading-note"><strong>Months, not dates. No prices.</strong> Each race shows the month it usually happens. Dates, prices and distances change from year to year, so check the race site or sign-up page for the current edition before you plan around anything. Sign-up links go to the newest registration page we could find; a few still show last year’s edition.</div>
    <div class="reading-note"><strong>Not paid, not affiliated.</strong> No race paid to be listed here or has any say in what is written. The only badge is <span class="doug-ran"><span aria-hidden="true">★</span> Doug ran this</span>, which marks a race Doug Tomich’s own pages say he has run.</div>

    <section id="directory" class="directory-section" aria-labelledby="directory-title" tabindex="-1">
      <div class="section-heading"><div><p class="eyebrow">Explore the calendar</p><h2 id="directory-title">Find a race</h2></div><p id="result-count" class="result-count" role="status" aria-live="polite" aria-atomic="true">{N} of {N} races shown</p></div>
      <form id="filters" class="filters" aria-label="Filter races" hidden>
        <div class="field"><label for="text-filter">Search</label><input id="text-filter" name="q" type="search" placeholder="Race, town or terrain" autocomplete="off"></div>
        <div class="field"><label for="distance-filter">Distance</label><select id="distance-filter" name="distance"><option value="">All distances</option>{dist_opts}</select></div>
        <div class="field"><label for="month-filter">Usual month</label><select id="month-filter" name="month"><option value="">All months</option>{month_opts}</select></div>
        <div class="field"><label for="region-filter">Region</label><select id="region-filter" name="region"><option value="">All regions</option>{region_opts}</select></div>
        <div class="field"><label for="sort-filter">Sort by</label><select id="sort-filter" name="sort"><option value="month">Usual month (Jan–Dec)</option><option value="name">Name (A–Z)</option></select></div>
        <div class="filter-actions"><label class="checkbox-label"><input id="ran-filter" name="ran" type="checkbox"> Races Doug ran</label><button id="reset-filters" class="button secondary" type="button">Reset filters</button></div>
      </form>
      <noscript><p class="notice">All {N} races are listed below in calendar order. Filtering needs JavaScript.</p></noscript>
      <p id="empty-results" class="notice" hidden>No races match these filters. Try a different month or region, or reset the filters.</p>
      <div id="race-grid" class="race-grid">
{cards}
      </div>

      <div class="rd-footnote"><p>Race listings were checked against each race’s own website or registration page and cross-checked with public Texas race calendars on {e(META["lastCheckedLabel"])}. Distances, months and courses can change. Confirm everything with the organizer. Race and sign-up links open in a new tab.</p><p><a href="/ultrarunning/races/about/">About, sources &amp; methods</a> · <a href="/ultrarunning/">Back to ultrarunning gear</a></p></div>
    </section>
    </div>
  </main>

{FOOT}

</div>
  <script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
  <script src="/ultrarunning/races/app.js" defer></script>
</body>
</html>
"""
    (ROOT / "ultrarunning" / "races").mkdir(parents=True, exist_ok=True)
    (ROOT / "ultrarunning" / "races" / "index.html").write_text(head(title, desc, "/ultrarunning/races/") + body, encoding="utf-8")


def build_about():
    bc = Counter(b for r in RACES for b in r["buckets"])
    rc = Counter(r["region"] for r in RACES)
    title = "About the Texas Ultramarathon & Trail Race Directory | Tomich.co"
    desc = ("How Doug Tomich built the Texas ultra and trail race directory: sources, what is included, "
            "why there are no prices or exact dates, and the limits of the data.")
    dist_rows = "".join(f"<tr><td>{e(v)}</td><td>{bc.get(k, 0)}</td></tr>" for k, v in BUCKETS)
    region_rows = "".join(f"<tr><td>{e(x)}</td><td>{rc.get(x, 0)}</td></tr>" for x in REGION_ORDER)
    ran = [r for r in RACES if r["ran"]]
    ran_html = "".join(f'<li><a href="/ultrarunning/races/#{e(r["id"])}">{e(r["name"])}</a>: {e(r["ran"])}</li>' for r in ran)
    body = f"""
<body>
<div class="rdir"><a class="skip-link" href="#about-main">Skip to about this directory</a></div>

<div class="page-wrapper">

{nav("/ultrarunning/races/about/")}

  <main class="main-content rd-wide">
    <div class="rdir">
      <nav class="rd-crumbs" aria-label="Breadcrumb"><a href="/training/">Training</a> <span aria-hidden="true">›</span> <a href="/ultrarunning/races/">Texas race directory</a> <span aria-hidden="true">›</span> About &amp; methods</nav>
      <div id="about-main" class="about-content" tabindex="-1">
    <p class="eyebrow">The project &amp; the research</p>
    <h1>About the Texas Race Directory</h1>
    <p class="intro">A starting point for runners looking for a Texas ultramarathon or trail race.</p>

    <section aria-labelledby="what-heading">
      <h2 id="what-heading">What the directory is</h2>
      <p>The <a href="/ultrarunning/races/">directory</a> lists {N} Texas races that offer at least one ultra distance (50K and up), a timed event of six hours or more, or a backyard (last-person-standing) format. For each race it shows the town and region, the distances, the month it usually happens, the terrain, a link to the race’s own website and a link to its sign-up page.</p>
      <p>It is a calendar to browse, not a booking service, a ranking or a list of recommendations. Road marathons and shorter trail races are left out unless the same event also has an ultra distance.</p>
    </section>

    <section aria-labelledby="doug-heading">
      <h2 id="doug-heading">Run by Doug Tomich</h2>
      <p>Doug Tomich is an ultrarunner who lives in the Heights area of Houston. The directory sits next to his <a href="/ultrarunning/">ultrarunning gear page</a> on tomich.co.</p>
      <p>The <span class="doug-ran"><span aria-hidden="true">★</span> Doug ran this</span> badge appears only where Doug’s own pages on this site say he ran the race. Right now that is:</p>
      <ul>{ran_html}</ul>
      <p>It is a personal note, not a rating, and no other race is scored or ranked.</p>
    </section>

    <section aria-labelledby="data-heading">
      <h2 id="data-heading">How to read the information</h2>
      <p>The data was last checked on <time datetime="{META["lastChecked"]}">{e(META["lastCheckedLabel"])}</time>. It is a snapshot. Races change their courses, add or drop distances, move venues and sometimes stop.</p>
      <ul>
        <li><strong>Months, not exact dates.</strong> Each race shows the month it usually happens. Exact dates change every year, and many organizers have not posted the next edition yet. Check the race site or sign-up page for the current date.</li>
        <li><strong>No prices.</strong> Entry fees rise as race day gets closer and change every year, so none are shown here. The sign-up page has the current fee.</li>
        <li><strong>Sign-up links.</strong> Each link goes to the newest registration page we found. Some organizers post a new page for each year, so a few cards say the page found still shows an earlier edition. In that case use the race website to find the next one. Several race sites could not be opened by our automated check because they block bots (a 403 or a bot check). Those links are kept because the pages were found through the organizer’s own listings.</li>
        <li><strong>Distances</strong> are grouped for the filter: 50K covers roughly 50 to 58 kilometers, 50 mile covers about 50 to 53 miles, and 100K covers 100 to 108 kilometers. Timed means six hours or longer. A race can appear in more than one group.</li>
        <li><strong>Terrain</strong> is paraphrased from the race’s own pages. “Not confirmed” means the pages we read did not say clearly.</li>
        <li><strong>Regions</strong> are our own grouping by town, not an official definition. Border towns can fit more than one.</li>
      </ul>
    </section>

    <section aria-labelledby="sources-heading">
      <h2 id="sources-heading">Where the information comes from</h2>
      <p>The list was built in December 2026 in three steps. First, race names, towns, usual months and distances were gathered from public calendars. Second, each race was looked up to find its official website or registration page. Third, each page was opened and checked: that it describes the named race, that it is in Texas, and that it matches the listed month and distances. Races we could not verify were dropped.</p>
      <ul>
        <li>Race organizers’ own sites and calendars, including <a href="https://www.tejastrails.com/" target="_blank" rel="noopener noreferrer">Tejas Trails</a> and <a href="https://www.trailracingovertexas.com/" target="_blank" rel="noopener noreferrer">Trail Racing Over Texas</a>.</li>
        <li>Registration platforms: <a href="https://ultrasignup.com/" target="_blank" rel="noopener noreferrer">UltraSignup</a> and <a href="https://runsignup.com/" target="_blank" rel="noopener noreferrer">RunSignup</a>.</li>
        <li>Public calendars used to find races and cross-check months and distances: <a href="https://findmyultrarace.com/ultras/texas.html" target="_blank" rel="noopener noreferrer">Find My Ultra</a>, <a href="https://ultimatrail.run/country/united-states/texas" target="_blank" rel="noopener noreferrer">Ultima Trail</a>, <a href="https://www.endurancegrid.com/races/ultramarathon/texas" target="_blank" rel="noopener noreferrer">Endurance Grid</a>, <a href="https://crewable.run/races/texas/100-mile" target="_blank" rel="noopener noreferrer">Crewable</a> and <a href="https://www.lonestarstrides.com/blog/texas-ultra-season-2026-27" target="_blank" rel="noopener noreferrer">Lone Star Strides</a>.</li>
      </ul>
      <p>Not every Texas race is here. Small or brand-new events, races that have not posted a new edition, and races whose pages could not be confirmed may be missing. If you know of one, email <a href="mailto:doug@tomich.co">doug@tomich.co</a>.</p>
    </section>

    <section aria-labelledby="counts-heading">
      <h2 id="counts-heading">What is in the snapshot</h2>
      <table>
        <caption class="sr-only">Races by distance group</caption>
        <thead><tr><th scope="col">Distance group</th><th scope="col">Races</th></tr></thead>
        <tbody>{dist_rows}</tbody>
      </table>
      <table>
        <caption class="sr-only">Races by region</caption>
        <thead><tr><th scope="col">Region</th><th scope="col">Races</th></tr></thead>
        <tbody>{region_rows}</tbody>
      </table>
      <p>A race with several distances is counted in each group it offers, so the distance counts add up to more than {N}.</p>
    </section>

    <section aria-labelledby="independence-heading">
      <h2 id="independence-heading">Independence</h2>
      <p>This directory is not affiliated with, sponsored by or paid for by any race, race director, timing company or registration platform. No race pays to be included, and links here are plain links: there are no affiliate links or referral codes on these two pages. Inclusion is not an endorsement, and a race’s absence says nothing about its quality. The rest of tomich.co does use Amazon affiliate links, which are labeled where they appear.</p>
      <p>Racing is risky. Read each race’s rules, cutoffs, aid and safety information, and check current conditions before you sign up. This is not safety advice. See the <a href="/disclaimer.html">disclaimer</a> and the <a href="/privacy.html">privacy policy</a>.</p>
    </section>

    <p><a href="/ultrarunning/races/">← Back to the directory</a></p>
      </div>
    </div>
  </main>

{FOOT}

</div>
</body>
</html>
"""
    out = ROOT / "ultrarunning" / "races" / "about"
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(head(title, desc, "/ultrarunning/races/about/") + body, encoding="utf-8")


if __name__ == "__main__":
    build_index()
    build_about()
    print(f"Built {N} races -> ultrarunning/races/index.html and about/index.html")

# Re-add search/AI metadata (canonical, Open Graph, JSON-LD) to the rebuilt pages.
import seo_head  # noqa: E402
seo_head.main()
