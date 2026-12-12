#!/usr/bin/env python3
"""Regenerate the BREAKING ticker on every page from the newest 8 stories.

Cinematic scroller (2026-12-12): injected CSS/JS gives a fade/slide/glow
transition when the headline changes. Client JS cycles the important-stories pool, one linked
headline at a time, changing every 5 seconds with a cinematic
fade/slide/glow transition (paused on hover/focus);
links are preserved. Re-running this script re-injects idempotently.

Run after adding/editing any story, before pushing:
    python3 update_ticker.py
Stories are sorted by datePublished (JSON-LD) descending, tie-broken by
file mtime descending (most recently added first). The 8 items are written
twice in the track for the seamless scroll loop. File mtimes are preserved
so re-running does not scramble the order.
"""
import glob
import html
import os
import re

ROOT = os.path.dirname(os.path.abspath(__file__))


CINE_CSS = """/*ticker-cinematic-start*/
.ticker{position:relative;box-shadow:inset 0 1px 0 rgba(255,255,255,.14),inset 0 -1px 0 rgba(217,4,41,.55),0 6px 22px rgba(0,0,0,.22)}
.ticker::after{content:"";position:absolute;inset:0;pointer-events:none;background:linear-gradient(105deg,transparent 35%,rgba(255,255,255,.20) 50%,transparent 65%);transform:translateX(-120%);opacity:0;z-index:3}
.ticker.cine-in::after{animation:cineSweep 1.1s ease both}
@keyframes cineSweep{0%{transform:translateX(-120%);opacity:0}25%{opacity:1}100%{transform:translateX(120%);opacity:0}}
.ticker-label{box-shadow:0 0 18px rgba(217,4,41,.75)}
.ticker-label .dot{box-shadow:0 0 10px #fff,0 0 18px rgba(255,77,109,.9)}
.ticker-viewport{-webkit-mask-image:linear-gradient(90deg,transparent,#000 24px,#000 calc(100% - 24px),transparent);mask-image:linear-gradient(90deg,transparent,#000 24px,#000 calc(100% - 24px),transparent)}
.ticker.cine-mode .ticker-track{animation:none;width:100%;min-width:0}
.ticker.cine-mode .tick-item{display:none;max-width:100%;overflow:hidden;text-overflow:ellipsis}
.ticker.cine-mode .tick-item.cine-current{display:flex;animation:cineItem .85s cubic-bezier(.16,1,.3,1) both}
.ticker.cine-mode .tick-item.cine-leaving{display:flex;animation:cineLeave .45s ease both}
@keyframes cineItem{0%{opacity:0;transform:translateX(46px) translateY(10px) scale(.97);filter:blur(6px) brightness(1.8);text-shadow:0 0 18px rgba(245,197,24,.95),0 0 34px rgba(217,4,41,.85)}55%{opacity:1;filter:blur(0) brightness(1.15);text-shadow:0 0 14px rgba(245,197,24,.65)}100%{opacity:1;transform:translateX(0) translateY(0) scale(1);filter:none;text-shadow:none}}
@keyframes cineLeave{0%{opacity:1;transform:translateX(0);filter:none}100%{opacity:0;transform:translateX(-46px) translateY(-8px) scale(.98);filter:blur(6px) brightness(1.6);text-shadow:0 0 16px rgba(217,4,41,.8)}}
.ticker-track .tick-item{transition:text-shadow .3s ease}
.ticker-track .tick-item:hover{text-shadow:0 0 12px rgba(245,197,24,.85)}
@media(prefers-reduced-motion:reduce){.ticker.cine-mode .tick-item.cine-current,.ticker.cine-mode .tick-item.cine-leaving,.ticker.cine-in::after{animation:none}}
/*ticker-cinematic-end*/"""

CINE_JS = """<!--ticker-cinematic-js-start--><script>
(function(){
  var ticker=document.getElementById('ticker'),track=document.getElementById('tickerTrack');
  if(!ticker||!track)return;
  var items=[].slice.call(track.querySelectorAll('.tick-item'));
  if(!items.length)return;
  var half=items.length/2,pool=items;
  if(items.length%2===0&&items.slice(0,half).every(function(a,i){
    return a.getAttribute('href')===items[i+half].getAttribute('href')&&a.textContent===items[i+half].textContent;})){
    pool=items.slice(0,half);
  }
  track.innerHTML='';pool.forEach(function(a){track.appendChild(a.cloneNode(true));});
  pool=[].slice.call(track.querySelectorAll('.tick-item'));
  ticker.classList.add('cine-mode');
  var idx=0,timer=null,paused=false;
  function show(i){
    pool.forEach(function(a){a.classList.remove('cine-current','cine-leaving');});
    idx=((i%pool.length)+pool.length)%pool.length;
    pool[idx].classList.add('cine-current');
    ticker.classList.remove('cine-in');void ticker.offsetWidth;ticker.classList.add('cine-in');
    setTimeout(function(){ticker.classList.remove('cine-in');},1200);
  }
  function schedule(){
    clearTimeout(timer);
    if(paused||pool.length<2)return;
    timer=setTimeout(function(){
      pool[idx].classList.remove('cine-current');pool[idx].classList.add('cine-leaving');
      timer=setTimeout(function(){show(idx+1);schedule();},450);
    },4550);
  }
  ticker.addEventListener('mouseenter',function(){paused=true;clearTimeout(timer);});
  ticker.addEventListener('mouseleave',function(){paused=false;show(idx);schedule();});
  ticker.addEventListener('focusin',function(){paused=true;clearTimeout(timer);});
  ticker.addEventListener('focusout',function(){paused=false;schedule();});
  show(Math.floor(Date.now()/3600000)%pool.length);schedule();
})();
</script><!--ticker-cinematic-js-end-->"""


def inject_cinematic(text):
    text = re.sub(r"/\*ticker-cinematic-start\*/.*?/\*ticker-cinematic-end\*/\n?",
                  "", text, flags=re.S)
    text = re.sub(r"<!--ticker-cinematic-js-start-->.*?<!--ticker-cinematic-js-end-->\n?",
                  "", text, flags=re.S)
    if "</style>" in text:
        text = text.replace("</style>", CINE_CSS + "\n</style>", 1)
    if "</body>" in text:
        text = text.replace("</body>", CINE_JS + "\n</body>", 1)
    return text


def stories():
    rows = []
    for path in glob.glob(os.path.join(ROOT, "stories", "*.html")):
        text = open(path, errors="ignore").read()
        date = re.search(r'"datePublished"\s*:\s*"([^"]+)"', text)
        head = re.search(r"<h1[^>]*>(.*?)</h1>", text, re.S)
        if not date or not head:
            continue
        title = html.unescape(re.sub("<[^>]+>", "", head.group(1))).strip()
        rows.append((date.group(1), os.path.getmtime(path),
                     os.path.basename(path), title))
    rows.sort(key=lambda r: (r[0], r[1]), reverse=True)
    # Important-stories set (2026-12-12): these lead the scroller; the
    # client JS rotates the starting story hourly and cycles every 5s.
    priority = ["serbia-blast.html", "barrack-baghdad-erbil.html",
                "uae-eisenkot.html", "milwaukee-mosque.html",
                "beirut-protests.html", "cuba-pressure.html",
                "sisi-peace.html", "punch-flowers.html"]
    by_slug = {r[2]: r for r in rows}
    picked = [by_slug[slug] for slug in priority if slug in by_slug]
    for r in rows:  # top up with newest if a priority story is missing
        if len(picked) >= 8:
            break
        if r not in picked:
            picked.append(r)
    return picked[:8]


def main():
    top = stories()
    changed = 0
    for path in glob.glob(os.path.join(ROOT, "**", "*.html"), recursive=True):
        text = open(path, errors="ignore").read()
        if 'id="tickerTrack"' not in text:
            continue
        prefix = "../" if os.path.dirname(path) != ROOT else ""
        items = "".join(
            f'<a class="tick-item" href="{prefix}stories/{slug}">'
            f"{html.escape(title)}</a>"
            for _, _, slug, title in top)
        original = text
        text = inject_cinematic(text)
        new = re.sub(r'(id="tickerTrack">).*?(</div></div>)',
                     lambda m: m.group(1) + items + items + m.group(2),
                     text, count=1, flags=re.S)
        if new != original:
            stat = os.stat(path)
            with open(path, "w") as fh:
                fh.write(new)
            os.utime(path, (stat.st_atime, stat.st_mtime))
            changed += 1
    print(f"ticker updated on {changed} pages; important-stories pool:")
    for date, _, slug, title in top:
        print(f"  {date} {slug} — {title}")


if __name__ == "__main__":
    main()
