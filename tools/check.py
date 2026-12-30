#!/usr/bin/env python3
"""Checks to run before every push (after tools/build_seo.py).

Errors (exit code 1): broken structure that would show wrong info on the site.
Warnings: things to look at, e.g. a card whose link goes to a site's home page
instead of the activity's own page.

Usage: python3 tools/check.py
"""
import re, json, html, os, sys, glob, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
errors, warnings = [], []

# sources that really have no page per event (details only in an image, or temporary links)
NO_EVENT_PAGE = ('canada-akko.agronplus.org/events',)


def text(s):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', s))).strip()


idx = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()

# ---- activity cards ----
seen = {}
for m in re.finditer(r'<section class="day[^"]*" id="(d[\d-]+)" data-date="(\d{4}-\d{2}-\d{2})".*?</section>', idx, re.S):
    sid, d = m.group(1), m.group(2)
    try:
        dt = datetime.date.fromisoformat(d)
    except ValueError:
        errors.append(f'{sid}: bad date {d}')
        continue
    if sid != f'd{dt.month}-{dt.day}':
        errors.append(f'{d}: section id {sid} does not match the date')
    for attrs, inner in re.findall(r'<article class="act"([^>]*)>(.*?)</article>', m.group(0), re.S):
        nm = re.search(r'<span class="name">(.*?)</span>', inner)
        name = text(nm.group(1)) if nm else ''
        where = f'{d} "{name[:50]}"'
        if not name:
            errors.append(f'{d}: card without a name')
            continue
        tm = re.search(r'שעה: <span dir="ltr">([^<]*)</span>', inner)
        if not tm or not re.match(r'\d{1,2}:\d{2}', tm.group(1)):
            errors.append(f'{where}: missing or bad time')
        if 'מיקום:' not in inner:
            warnings.append(f'{where}: no "מיקום:" line')
        if not re.search(r'data-time="[ma]"', attrs):
            errors.append(f'{where}: data-time must be m or a')
        if 'data-place=""' in attrs or 'data-place=' not in attrs:
            warnings.append(f'{where}: empty data-place (will not show in the place filter)')
        key = (d, name, tm.group(1) if tm else '')
        if key in seen:
            errors.append(f'{where}: duplicate card (same date, name and time)')
        seen[key] = 1
        if inner.count('<') != inner.count('>'):
            errors.append(f'{where}: broken HTML tag')
        for a in re.findall(r'<a\b[^>]*>', inner):
            if 'class="tel"' in a:
                continue
            h = re.search(r'href="([^"]*)"', a)
            if not h or not h.group(1).strip() or h.group(1) == '#':
                errors.append(f'{where}: empty link')
                continue
            u = html.unescape(h.group(1))
            if u.startswith('http://'):
                warnings.append(f'{where}: http link (not https): {u}')
            if not re.match(r'(https?://|mailto:|tel:|/)', u):
                errors.append(f'{where}: bad link {u}')
                continue
            if any(x in u for x in NO_EVENT_PAGE):
                continue
            bare = re.match(r'https?://[^/?#]+/?$', u)
            listing = re.search(r'type=events\b|/events/?(\?[^#]*)?$|smarticket\.co\.il/?$', u)
            if bare or listing:
                warnings.append(f'{where}: link goes to a home page or events list, not the activity: {u}')

# ---- JSON-LD on every page parses ----
for f in sorted(glob.glob(os.path.join(ROOT, '*.html'))):
    s = open(f, encoding='utf-8').read()
    for i, block in enumerate(re.findall(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', s, re.S)):
        try:
            json.loads(block)
        except Exception as e:
            errors.append(f'{os.path.basename(f)}: structured data block {i + 1} is not valid JSON ({e})')
    for font in re.findall(r'url\((/fonts/[^)]+)\)', s):
        if not os.path.exists(os.path.join(ROOT, font.lstrip('/'))):
            errors.append(f'{os.path.basename(f)}: font file missing {font}')

# ---- every day: cards inside .acts and in time order ----
for m in re.finditer(r'<section class="day[^>]*data-date="([\d-]+)"[^>]*>(.*?)</section>', idx, re.S):
    d, s = m.groups()
    times, depth, box = [], 0, None
    for t in re.finditer(r'<div\b[^>]*>|</div>|<article class="act.*?</article>', s, re.S):
        g = t.group(0)
        if g.startswith('<article'):
            if box is None:
                errors.append(f'{d}: card outside the .acts box')
            k = re.search(r'<span dir="ltr">[^<]*?(\d{1,2}):(\d\d)', g)
            times.append(int(k[1]) * 60 + int(k[2]) if k else 9999)
        elif g == '</div>':
            depth -= 1
            if box is not None and depth < box:
                box = None
        else:
            depth += 1
            if 'class="acts"' in g:
                box = depth
    if times != sorted(times):
        errors.append(f'{d}: cards not in time order')

# ---- sitemap points at real pages ----
sm = open(os.path.join(ROOT, 'sitemap.xml'), encoding='utf-8').read()
for loc in re.findall(r'<loc>https://tzarichkfar\.com/([^<]*)</loc>', sm):
    fn = 'index.html' if loc == '' else loc + '.html'
    if not os.path.exists(os.path.join(ROOT, fn)):
        errors.append(f'sitemap: /{loc} has no file {fn}')

for w in warnings:
    print('WARN ', w)
for e in errors:
    print('ERROR', e)
print(f'{len(seen)} cards checked: {len(errors)} errors, {len(warnings)} warnings')
sys.exit(1 if errors else 0)
