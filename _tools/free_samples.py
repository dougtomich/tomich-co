#!/usr/bin/env python3
"""One place for the free-samples box at the bottom of every tomich.co page.

It replaced the old "Stay in the Loop" newsletter box (Dec 2026). Each card is a
$0 Payhip product: the visitor clicks, enters an email in Payhip's pop-up and
gets the download; the email lands in the Small Reps customer list on Payhip.

Edit BLOCK, then run:
    python3 _tools/free_samples.py
It rewrites the box on every page (the /bible/ app is skipped) and adds
payhip.js to pages that don't load it yet, so the pop-up works. Run it after
any build_*.py script, since those write the box from their own templates.
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
PAYHIP_JS = '<script type="text/javascript" src="https://payhip.com/payhip.js"></script>'

BLOCK = """  <section class="free-samples" aria-label="Free samples">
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
  </section>"""

BOX_RE = re.compile(r'  <!-- ========== NEWSLETTER SIGNUP ========== -->\n|  <section class="(?:newsletter-signup|free-samples)" aria-label="(?:Newsletter|Free samples)">.*?\n  </section>', re.S)


def apply(s):
    s = re.sub(r'  <!-- ========== NEWSLETTER SIGNUP ========== -->\n', '', s)
    s, n = re.subn(r'  <section class="(?:newsletter-signup|free-samples)" aria-label="(?:Newsletter|Free samples)">.*?\n  </section>',
                   lambda m: BLOCK, s, flags=re.S)
    if n and "payhip.com/payhip.js" not in s:
        s = s.replace("</body>", PAYHIP_JS + "\n</body>", 1)
    return s, n


def main():
    changed = 0
    for f in sorted(ROOT.rglob("*.html")):
        rel = f.relative_to(ROOT).as_posix()
        if rel.startswith(("bible/", "_", ".")):
            continue
        s = f.read_text(encoding="utf-8")
        new, n = apply(s)
        if new != s:
            f.write_text(new, encoding="utf-8")
            changed += 1
    print(f"Free samples box updated on {changed} pages")


if __name__ == "__main__":
    main()
