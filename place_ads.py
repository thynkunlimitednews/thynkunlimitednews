#!/usr/bin/env python3
"""Strategic AdSense placement for Thynk Unlimited (idempotent).

- Adds the official Auto ads script (ca-pub-8499064176902152) to every page.
  Auto ads is ON in the AdSense UI; Google places in-article/anchor/vignette
  units itself once the site is approved (status: Getting ready, Dec 2026).
- Adds reserved, clearly labelled manual slots at strategic positions:
  stories: in-article after 2nd paragraph, end-of-article before Related,
           wide-desktop sticky rail (sidebar, >=1400px only);
  homepage: between Top News / World / Entertainment sections;
  categories: mid-list after the lead story cards;
  about: before footer. Contact/Privacy get Auto ads code only.
Manual slots are placeholders: AdSense manual units need a data-ad-slot ID
created in the AdSense UI (Ads > By ad unit) once approved. Do NOT invent
slot IDs. To activate a slot, replace its placeholder comment with the
unit's <ins class="adsbygoogle" ...> code + push script.
Re-run after adding stories, before pushing (with update_ticker/seo_optimize).
"""
import pathlib, re

ROOT = pathlib.Path(__file__).parent
PUB = "ca-pub-8499064176902152"
AUTO = (f'<script async src="https://pagead2.googlesyndication.com/pagead/js/'
        f'adsbygoogle.js?client={PUB}" crossorigin="anonymous"></script>')
META = f'<meta name="google-adsense-account" content="{PUB}">'

CSS = """<!--thynk-ads-start--><style>
.thynk-ad{margin:30px auto;max-width:970px;padding:0 16px;text-align:center}
.thynk-ad .ad-box{background:#f7f7f7;border:1px solid #e6e6e6;min-height:250px;display:flex;align-items:center;justify-content:center}
.thynk-ad .ad-lbl{font:700 10px/1.4 Inter,system-ui,sans-serif;letter-spacing:.22em;text-transform:uppercase;color:#9a9a9a}
.thynk-ad.in-article{max-width:820px;padding:0}
.thynk-ad.leaderboard .ad-box{min-height:280px}
@media(min-width:900px){.thynk-ad.leaderboard .ad-box{min-height:250px}}
.thynk-ad-rail{display:none}
@media(min-width:1400px){.thynk-ad-rail{display:block;position:fixed;top:180px;right:calc(50% - 760px);width:300px;z-index:40}
.thynk-ad-rail .ad-box{background:#f7f7f7;border:1px solid #e6e6e6;min-height:600px;display:flex;align-items:center;justify-content:center}}
</style><!--thynk-ads-end-->"""

def slot(kind, cls=""):
    return (f'<div class="thynk-ad {cls}" data-thynk-ad="{kind}" aria-label="Advertisement">'
            f'<!-- AdSense manual unit "{kind}": insert <ins class="adsbygoogle" '
            f'style="display:block" data-ad-client="{PUB}" data-ad-slot="SLOT_ID" '
            f'data-ad-format="auto" data-full-width-responsive="true"></ins> here once approved -->'
            f'<div class="ad-box"><span class="ad-lbl">Advertisement</span></div></div>')

def rail():
    return (f'<aside class="thynk-ad-rail" data-thynk-ad="sidebar-rail" aria-label="Advertisement">'
            f'<!-- AdSense manual unit "sidebar-rail" 300x600: insert ins code with real data-ad-slot once approved -->'
            f'<div class="ad-box"><span class="ad-lbl">Advertisement</span></div></aside>')

def process(p: pathlib.Path) -> bool:
    t = p.read_text(errors="ignore")
    orig = t
    if "adsbygoogle.js?client=" not in t:
        t = t.replace(META, META + "\n" + AUTO, 1) if META in t else t.replace("</head>", AUTO + "</head>", 1)
    if "thynk-ads-start" not in t:
        t = t.replace("</style>", "</style>\n" + CSS, 1)
    rel = p.relative_to(ROOT).as_posix()
    if 'data-thynk-ad=' not in t:
        if rel.startswith("stories/"):
            # in-article after 2nd paragraph of body-copy
            m = re.search(r'(<div class="body-copy">(?:<p>.*?</p>){2})', t, re.S)
            if m:
                t = t[:m.end()] + slot("in-article", "in-article") + t[m.end():]
            # end-of-article before Related
            t = t.replace('<div class="wrap"><div class="related">',
                          slot("end-of-article", "leaderboard") + '<div class="wrap"><div class="related">', 1)
            # sidebar rail before footer
            t = t.replace('<footer class="site"', rail() + '<footer class="site"', 1)
        elif rel == "index.html":
            for sec in ["sec-World", "sec-Business", "sec-Opinion"]:
                t = t.replace(f'<section class="block" id="{sec}">',
                              slot(f"home-before-{sec[4:].lower()}", "leaderboard") +
                              f'<section class="block" id="{sec}">', 1)
        elif rel.startswith("categories/"):
            # mid-list: after 4th story card
            cards = [m.end() for m in re.finditer(r'</article>', t)]
            if len(cards) > 4:
                i = cards[3]
                t = t[:i] + slot("category-mid-list", "leaderboard") + t[i:]
            else:
                t = t.replace('<footer class="site"', slot("category-mid-list", "leaderboard") + '<footer class="site"', 1)
        elif rel == "about.html":
            t = t.replace('<footer class="site"', slot("about", "leaderboard") + '<footer class="site"', 1)
    if t != orig:
        p.write_text(t)
        return True
    return False

if __name__ == "__main__":
    files = sorted(ROOT.glob("*.html")) + sorted((ROOT/"stories").glob("*.html")) + sorted((ROOT/"categories").glob("*.html"))
    changed = sum(process(p) for p in files)
    print(f"{changed}/{len(files)} pages updated")
