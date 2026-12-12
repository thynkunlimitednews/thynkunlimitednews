#!/usr/bin/env python3
"""Regenerate the BREAKING ticker on every page from the newest 8 stories.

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
    return rows[:8]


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
        new = re.sub(r'(id="tickerTrack">).*?(</div></div>)',
                     lambda m: m.group(1) + items + items + m.group(2),
                     text, count=1, flags=re.S)
        if new != text:
            stat = os.stat(path)
            with open(path, "w") as fh:
                fh.write(new)
            os.utime(path, (stat.st_atime, stat.st_mtime))
            changed += 1
    print(f"ticker updated on {changed} pages; newest 8:")
    for date, _, slug, title in top:
        print(f"  {date} {slug} — {title}")


if __name__ == "__main__":
    main()
