#!/usr/bin/env python3
"""Build the License Ready exam guides: /exams/ plus one page per exam.

Reads  _data/exams.json (exam facts, FAQ, sample quiz, sources)
       _data/shop.json  (course name and price, matched by Payhip key)
Writes exams/index.html and exams/<slug>/index.html
(exams/exams.css is a hand-written static file).

Every fact on a page must come from the agency pages listed in that exam's
"sources", and "checked" says when they were last read. Quiz questions are
original. To add an exam, add an entry to _data/exams.json, set "guide" on its
product in _data/shop.json, then run:
    python3 _tools/build_exams.py && python3 _tools/build_shop.py
"""
import json
import pathlib
import sys
from html import escape as e

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from site_nav import nav_links  # noqa: E402
import seo_head  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = json.loads((ROOT / "_data" / "exams.json").read_text(encoding="utf-8"))
SHOP = json.loads((ROOT / "_data" / "shop.json").read_text(encoding="utf-8"))
LR = next(l for l in SHOP["lines"] if l["id"] == "license-ready")
PRODUCTS = {p["key"]: p for p in LR["products"]}
SITE = "https://tomich.co"
CHECKED = DATA["checked"]

GA = """    <!-- Google tag (gtag.js) -->
    <script async src="https://www.googletagmanager.com/gtag/js?id=G-PMKMS0GTMC"></script>
    <script>
      window.dataLayer = window.dataLayer || [];
      function gtag(){dataLayer.push(arguments);}
      gtag('js', new Date());
      gtag('config', 'G-PMKMS0GTMC');
    </script>"""

QUIZ_JS = """<script>
  // Sample quiz: reveal the answer and explanation when an option is picked.
  document.querySelectorAll('.quiz').forEach(function (quiz) {
    var total = quiz.querySelectorAll('.quiz-q').length, done = 0, right = 0;
    var score = quiz.parentNode.querySelector('.quiz-score');
    quiz.querySelectorAll('.quiz-q').forEach(function (q) {
      var ans = q.dataset.a;
      q.querySelectorAll('button').forEach(function (b) {
        b.addEventListener('click', function () {
          if (q.classList.contains('answered')) return;
          q.classList.add('answered');
          q.querySelectorAll('button').forEach(function (x) {
            x.disabled = true;
            if (x.dataset.i === ans) x.classList.add('correct');
          });
          if (b.dataset.i === ans) { right++; } else { b.classList.add('wrong'); }
          q.querySelector('.quiz-why').hidden = false;
          done++;
          if (done === total) {
            score.hidden = false;
            score.querySelector('strong').textContent = right + ' of ' + total;
            if (window.gtag) gtag('event', 'quiz_complete', { quiz: quiz.dataset.exam, score: right });
          }
        });
      });
    });
  });
  document.querySelectorAll('.shop-buy').forEach(function (b) {
    b.addEventListener('click', function () {
      if (window.gtag) gtag('event', 'begin_checkout', { item_id: b.dataset.product, item_list_id: 'exam-guide' });
    });
  });
</script>"""


def page(path, title, desc, body, ld, payhip=False):
    pay = '\n  <script type="text/javascript" src="https://payhip.com/payhip.js"></script>' if payhip else ""
    lds = "\n".join(f'  <script type="application/ld+json">\n{json.dumps(x, indent=2, ensure_ascii=False)}\n  </script>' for x in ld)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{e(title)}</title>
  <meta name="description" content="{e(desc)}">
  <link rel="canonical" href="{SITE}{path}">
  <meta property="og:type" content="article">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="/css/style.css">
  <link rel="stylesheet" href="/shop/shop.css">
  <link rel="stylesheet" href="/exams/exams.css">
{GA}{pay}
{lds}
</head>
<body>

<div class="page-wrapper">

  <header class="site-header">
    <a href="/" class="site-logo">tomich<em>.co</em></a>
    <nav class="site-nav">
{nav_links(path)}
    </nav>
  </header>

  <main class="main-content shop exam" style="--line: {e(LR['color'])};">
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

{QUIZ_JS}

</body>
</html>
"""


def course_box(x, p):
    key = e(x["key"])
    return f"""    <aside class="exam-course">
      <div>
        <span class="exam-course-label">License Ready course</span>
        <strong>{e(p['name'])}</strong>
        <p>{e(p['blurb'])}</p>
      </div>
      <div class="exam-course-buy">
        <span class="shop-price">{e(p['price'])}</span>
        <a href="https://payhip.com/b/{key}" class="payhip-buy-button shop-buy" data-theme="none" data-product="{key}" data-method="overlay">Get the course</a>
      </div>
    </aside>"""


def exam_page(x):
    p = PRODUCTS[x["key"]]
    path = f"/exams/{x['slug']}/"
    facts = "\n".join(f"        <dt>{e(k)}</dt><dd>{e(v)}</dd>" for k, v in x["facts"])
    topics = "\n".join(f"        <li>{e(t)}</li>" for t in x["topics"])
    faq = "\n".join(f"""      <details>
        <summary>{e(q)}</summary>
        <p>{e(a)}</p>
      </details>""" for q, a in x["faq"])
    quiz = []
    for i, q in enumerate(x["quiz"], 1):
        opts = "\n".join(f'            <li><button type="button" data-i="{j}">{e(o)}</button></li>' for j, o in enumerate(q["o"]))
        quiz.append(f"""      <li class="quiz-q" data-a="{q['a']}">
        <p class="quiz-stem">{e(q['q'])}</p>
        <ol class="quiz-opts" type="A">
{opts}
        </ol>
        <p class="quiz-why" hidden><strong>Answer: {e(q['o'][q['a']])}.</strong> {e(q['why'])}</p>
      </li>""")
    sources = "\n".join(f'        <li><a href="{e(u)}" rel="noopener" target="_blank">{e(n)}</a></li>' for n, u in x["sources"])
    body = f"""
    <p class="shop-crumbs"><a href="/shop/">Shop</a> / <a href="/shop/license-ready/">License Ready</a> / <a href="/exams/">Exam guides</a> / {e(x['short'])}</p>

    <article class="exam-guide">
      <h1>{e(x['h1'])}</h1>
      <p class="exam-answer">{e(x['intro'])}</p>

      <dl class="exam-facts">
{facts}
      </dl>
      <p class="exam-checked">Checked against the official sources below on {e(CHECKED)}. Fees and rules change, so confirm with the agency before you apply.</p>

{course_box(x, p)}

      <h2>What the exam covers</h2>
      <p>{e(x['topics_intro'])}</p>
      <ul class="exam-topics">
{topics}
      </ul>

      <h2 id="practice">Free 10-question practice quiz</h2>
      <p>Pick an answer to see whether you got it right and why. These are original practice questions, not questions from the real exam.</p>
      <ol class="quiz" data-exam="{e(x['slug'])}">
{chr(10).join(quiz)}
      </ol>
      <p class="quiz-score" hidden>You got <strong></strong> right. The full course has hundreds more questions with explanations: <a href="https://payhip.com/b/{e(x['key'])}" class="payhip-buy-button shop-buy" data-theme="none" data-product="{e(x['key'])}" data-method="overlay">get {e(p['name'])} for {e(p['price'])}</a>.</p>

      <section class="faq" aria-label="Quick answers">
        <h2>Quick answers</h2>
{faq}
      </section>

      <h2>Official sources</h2>
      <ul class="exam-sources">
{sources}
      </ul>
      <p class="exam-note">License Ready is an independent study course. Not affiliated with or endorsed by {e(x['not_affiliated'])}.</p>
    </article>
"""
    ld = [
        {"@context": "https://schema.org", "@type": "Course", "name": p["name"], "description": p["blurb"],
         "url": SITE + path,
         "provider": {"@type": "Organization", "name": "License Ready", "sameAs": LR["store"]},
         "offers": {"@type": "Offer", "category": "Paid", "price": p["price"].lstrip("$"), "priceCurrency": "USD",
                    "url": f"https://payhip.com/b/{x['key']}"},
         "hasCourseInstance": {"@type": "CourseInstance", "courseMode": "Online", "courseWorkload": "Self-paced"},
         **({"image": p["image"]} if p.get("image") else {})},
        {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in x["faq"]]},
    ]
    out = ROOT / "exams" / x["slug"] / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page(path, x["title"] + " | tomich.co", x["description"], body, ld, payhip=True), encoding="utf-8")


def index_page():
    cards = []
    for x in DATA["exams"]:
        p = PRODUCTS[x["key"]]
        cards.append(f"""      <a class="exam-card" href="/exams/{e(x['slug'])}/">
        <strong>{e(x['h1'])}</strong>
        <span>{e(x['intro'].split('. ')[0])}.</span>
        <span class="exam-card-more">Requirements, FAQ and a free 10-question quiz →</span>
      </a>""")
    body = f"""
    <p class="shop-crumbs"><a href="/shop/">Shop</a> / <a href="/shop/license-ready/">License Ready</a> / Exam guides</p>
    <div class="page-header">
      <h1>License and certification exam guides</h1>
      <p>Plain answers on how each exam works, what it takes to qualify, and a free practice quiz, checked against the agency's own pages. Each guide links to the full License Ready course.</p>
    </div>
    <div class="exam-cards">
{chr(10).join(cards)}
    </div>
    <p class="shop-more"><a href="/shop/license-ready/">See every License Ready course →</a></p>
"""
    ld = [{"@context": "https://schema.org", "@type": "ItemList", "name": "License Ready exam guides",
           "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": f"{SITE}/exams/{x['slug']}/", "name": x["h1"]}
                               for i, x in enumerate(DATA["exams"])]}]
    (ROOT / "exams" / "index.html").write_text(page(
        "/exams/", "Exam Guides: Texas Licenses and National Certifications | tomich.co",
        "Free guides to the Texas Class D water and wastewater, Texas structural pest control, FAA Part 107 and BCSP ASP exams, each with a 10-question practice quiz.",
        body, ld), encoding="utf-8")


for x in DATA["exams"]:
    exam_page(x)
index_page()
print(f"Wrote exams/index.html and {len(DATA['exams'])} exam guides")
seo_head.main()
