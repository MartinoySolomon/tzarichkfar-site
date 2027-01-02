#!/usr/bin/env python3
"""Builds the SEO topic pages from index.html.
Run from the repo root:  python3 tools/build_seo.py
Re-run after editing the gimboree tab, so the page stays in sync."""
import re, urllib.parse, json, html

ROOT = '.'
SITE = 'https://tzarichkfar.com'

# ---------- move fully past months out of the main page ----------
# A month view whose month is over is cut from index.html and kept in
# archive/<yyyy-mm>.html (not served), so the main page carries only the
# current and future months. The page's JS reads the months from data-ym.
import os, datetime as _dt
def _archive_past_months():
    p = f'{ROOT}/index.html'
    s = open(p, encoding='utf-8').read()
    cur = _dt.date.today().strftime('%Y-%m')
    moved = []
    for m in list(re.finditer(r'<div class="view" id="v-([a-z]+)" data-ym="(\d{4}-\d{2})">', s)):
        if m.group(2) >= cur:
            continue
        i = s.find(m.group(0))
        depth = 0
        for t in re.finditer(r'<(/?)div\b[^>]*>', s[i:]):
            depth += -1 if t.group(1) else 1
            if depth == 0:
                end = i + t.end()
                break
        block = s[i:end]
        os.makedirs(f'{ROOT}/archive', exist_ok=True)
        open(f'{ROOT}/archive/{m.group(2)}.html', 'w', encoding='utf-8').write(block + '\n')
        s = s[:i] + s[end:].lstrip('\n')
        moved.append(m.group(2))
    if moved:
        open(p, 'w', encoding='utf-8').write(s)
        print('archived months', moved)
_archive_past_months()


# ---------- "חדש" tag: when each activity name first appeared ----------
# tools/first_seen.json maps an activity name to the day it first showed up
# in index.html. A name not in the file yet gets today's date. Each card
# carries it as data-added; the page shows "חדש" for a week after that.
import subprocess
def _stamp_added():
    p = f'{ROOT}/index.html'
    fp = f'{ROOT}/tools/first_seen.json'
    s = open(p, encoding='utf-8').read()
    names_now = set(re.findall(r'<span class="name">([^<]*)</span>', s))
    seen = json.load(open(fp, encoding='utf-8')) if os.path.exists(fp) else None
    if seen is None:  # one-time backfill from git history
        seen = {}
        try:
            log = subprocess.run(['git', 'log', '--reverse', '--format=%H %as', '--', 'index.html'], cwd=ROOT, capture_output=True, text=True).stdout.split('\n')
            for ln in log:
                if not ln.strip():
                    continue
                sha, day = ln.split()
                body = subprocess.run(['git', 'show', f'{sha}:index.html'], cwd=ROOT, capture_output=True, text=True).stdout
                for n in set(re.findall(r'<span class="name">([^<]*)</span>', body)):
                    seen.setdefault(n, day)
        except Exception as e:
            print('first_seen backfill failed', e)
    today = _dt.date.today().isoformat()
    for n in names_now:
        seen.setdefault(n, today)
    json.dump(dict(sorted(seen.items())), open(fp, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)

    def fix(m):
        tag, name = m.group(1), m.group(2)
        day = seen.get(name, today)
        tag = re.sub(r' data-added="[^"]*"', '', tag)
        return tag[:-1] + f' data-added="{day}">' + f'<span class="name">{name}</span>'
    s2 = re.sub(r'(<article class="act[^"]*"[^>]*>)<span class="name">([^<]*)</span>', fix, s)
    if s2 != s:
        open(p, 'w', encoding='utf-8').write(s2)
_stamp_added()

idx = open(f'{ROOT}/index.html', encoding='utf-8').read()
about = open(f'{ROOT}/about.html', encoding='utf-8').read()

# shared pieces from about.html
style = about[about.index('<style>'):about.index('</style>') + 8]
theme = about[about.index("<script>try{var t=localStorage"):]
theme = theme[:theme.index('</script>') + 9]
bnav = about[about.index('<nav class="bnav"'):about.index('</nav>') + 6]

CARD_CSS = ('.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:12px;margin-block:16px}'
            '.card{background:#fff;border:1px solid var(--line);border-radius:14px;padding:14px 16px;font-size:.92rem;min-width:0;overflow-wrap:anywhere}'
            ':root[data-theme="dark"] .card{background:#261f2a}'
            '.card h3{font-family:var(--f-display);font-size:1.2rem;color:var(--ink);margin:0;font-weight:700}'
            '.c-kind{display:inline-block;background:var(--accent);color:var(--accent-fg);border-radius:999px;padding:1px 10px;font-size:.78rem;margin:4px 0 8px}'
            '.c-row{margin-bottom:6px}.card a{color:var(--link);font-weight:600}'
            '.card table{border-collapse:collapse;width:100%}.card td{padding:2px 4px;border-bottom:1px dotted var(--line);font-size:.88rem}'
            '.tel{white-space:nowrap;text-decoration:none}.where{font-size:.75rem;color:var(--muted)}'
            'main a,.card a{color:var(--ink)}.card a{text-decoration:none}.toc{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0}.toc a{background:var(--accent);color:var(--accent-fg);border-radius:999px;padding:4px 12px;text-decoration:none;font-size:.9rem;font-weight:600}')
style = style.replace('</style>', CARD_CSS + '</style>')


# ---------- new card design (same look as the main site) ----------
ICONS = ':root{' + ';'.join(re.findall(r'--i-(?:pin|kid|coin|rep|down|kind):url\("[^"]*"\)', idx)) + '}'
PC_CSS = (ICONS +
 ':root{--surface:#fff;--surface2:#fdeef3;--title:#3d2430;--icon:#8a838f;--rec:#2f6b5f;--rec-bg:#e9f4f0;--tm:#eaf4fd;--tmd:#8cc4ee;--tm-fg:#1f4f7a;--ta:#fff0e3;--tad:#f5b98a;--ta-fg:#8a4a1c;--div:#f1ebee;--prim-fg:#fff;--pst-c:#6b6570;--pst-bg:#f3eef1;--pst-b:#d9cfd5}'
 ':root[data-theme="dark"]{--surface:#272029;--surface2:#33283a;--title:#f5e9ef;--icon:#a99aa3;--rec:#8fd3bf;--rec-bg:#1f3530;--tm:#22303d;--tmd:#5a97c4;--tm-fg:#9cc9ef;--ta:#3a2d29;--tad:#c98a5f;--ta-fg:#f0b98a;--div:#3a2f3f;--prim-fg:#3a1626;--pst-c:#b9a5b0;--pst-bg:#2c2530;--pst-b:#4a3f4f}'
 '.pcs{display:flex;flex-direction:column;gap:8px;margin-block:12px 16px}'
 '.pc{background:var(--surface);border:1px solid var(--line);border-radius:12px;overflow:hidden;font-size:.95rem;line-height:1.5}'
 '.pc[hidden]{display:none}'
 '.pc>summary{display:grid;grid-template-columns:76px 1fr;cursor:pointer;list-style:none}.pc>summary::-webkit-details-marker{display:none}'
 '.pc>summary:focus-visible{outline:3px solid var(--ink);outline-offset:-3px;border-radius:12px}'
 '.pc.ev>summary{grid-template-columns:56px 1fr}'
 '.pc .ctm{display:flex;flex-direction:column;align-items:center;padding:11px 3px;text-align:center;line-height:1.2;background:var(--tm);border-inline-end:3px solid var(--tmd);color:var(--tm-fg);font-variant-numeric:tabular-nums}'
 '.pc.pm .ctm{background:var(--ta);border-color:var(--tad);color:var(--ta-fg)}'
 '.pc .ctm b{font-size:.92rem;font-weight:800}.pc.ev .ctm b{font-size:1.04rem}'
 '.pc .ctm small{font-size:.78rem;font-weight:700;margin-top:3px;unicode-bidi:plaintext}.pc.ev .ctm small{font-weight:600;color:var(--muted)}'
 '.pc.st-open .ctm{background:var(--rec-bg);border-color:#9fd3c7;color:var(--rec)}'
 '.pc.st-closed .ctm,.pc.st-unk .ctm{background:var(--pst-bg);border-color:var(--pst-b);color:var(--pst-c)}.pc.st-unk .ctm b{font-size:.8rem}'
 '.pc .cbd{position:relative;padding:9px 10px 10px;min-width:0}'
 '.pc .cbd::before{content:"";position:absolute;top:6px;left:8px;width:28px;height:28px;border-radius:999px;background:var(--surface2)}'
 '.pc .cbd::after{content:"";position:absolute;top:6px;left:8px;width:28px;height:28px;background:var(--ink);-webkit-mask:var(--i-down) center/17px 17px no-repeat;mask:var(--i-down) center/17px 17px no-repeat;transition:transform .15s}'
 '.pc[open] .cbd::after{transform:rotate(180deg)}'
 '.pc h3{margin:0;padding-inline-end:32px;font-family:var(--f-body);font-size:1rem;font-weight:700;line-height:1.3;color:var(--title)}'
 '.pc .cmeta{display:flex;flex-wrap:wrap;gap:0 10px;margin:3px 0 0;font-size:.86rem;line-height:1.45}'
 '.pc .cmeta span{display:inline-flex;align-items:center;gap:4px}'
 '.pc .cmeta span::before{content:"";width:15px;height:15px;flex:none;background:var(--icon);-webkit-mask:var(--ic) center/contain no-repeat;mask:var(--ic) center/contain no-repeat}'
 '.pc .ip{--ic:var(--i-pin)}.pc .ia{--ic:var(--i-kid)}.pc .ic{--ic:var(--i-coin)}.pc .ik{--ic:var(--i-kind)}'
 '.pc .cmeta .fr{color:var(--rec);font-weight:700}'
 '.pc .cflags{display:flex;flex-wrap:wrap;gap:4px 6px;margin:6px 0 0}'
 '.pc .cf{display:inline-flex;align-items:center;gap:4px;font-size:.78rem;font-weight:700;padding:2px 9px;border-radius:999px;background:var(--rec-bg);color:var(--rec)}'
 '.pc .cf::before{content:"";width:14px;height:14px;flex:none;background:currentColor;-webkit-mask:var(--i-rep) center/contain no-repeat;mask:var(--i-rep) center/contain no-repeat}'
 '.pc .cmore{margin:0 12px;padding:10px 0 4px;border-top:1px dashed var(--line)}'
 '.pc .cmore>p{margin:0 0 6px}.pc .lbl{color:var(--muted);font-weight:600}'
 '.pc .cmore>p a{color:var(--ink);font-weight:600}'
 '.pc table{border-collapse:collapse;width:100%;margin:2px 0 8px}.pc td{padding:4px 2px;border-bottom:1px dotted var(--line);font-size:.9rem}'
 '.pc tr.now td{font-weight:700;color:var(--title);background:var(--surface2)}'
 '.pc .creg{display:flex;flex-wrap:wrap;align-items:center;gap:8px 14px;margin:10px 0 4px;padding-bottom:12px;border-bottom:1px solid var(--div)}'
 '.pc a.cprim{display:inline-flex;align-items:center;justify-content:center;min-height:44px;padding:0 18px;border-radius:999px;background:var(--ink);color:var(--prim-fg);font-weight:700;text-decoration:none}'
 '.pc a.ctel{color:var(--title);font-weight:700;text-decoration:none}'
 '.pc .ctools{display:flex;flex-wrap:wrap;justify-content:center;gap:8px 56px;margin-top:12px;padding:8px 0 4px;border-top:1px solid var(--div)}.pc .ctools>a,.pc .nvb{border:0;background:none;font:inherit;display:flex;align-items:center;justify-content:center;width:48px;height:44px;border-radius:12px;color:var(--fg);cursor:pointer;list-style:none}.pc .nvb[aria-expanded=true]{background:var(--surface2)}.pc .ctools svg{width:22px;height:22px}.pc .nvb svg{fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}.pc .ctools a.wa{color:#1a7f4b}.pc .ctools a.wa svg{fill:currentColor}:root[data-theme="dark"] .pc .ctools a.wa{color:#6fd39b}.pc .nvo[hidden]{display:none}.pc .nvo{flex-basis:100%;display:flex;justify-content:center;gap:16px;padding:4px 0 8px}.pc .nvo a{min-height:40px;display:inline-flex;align-items:center;padding:0 16px;border-radius:999px;border:1.5px solid var(--ink);color:var(--ink);font-weight:700;font-size:.88rem;text-decoration:none}'
)
style = style.replace('</style>', PC_CSS + '</style>')

PC_JS = r"""<script>(function(){var DL={'א':0,'ב':1,'ג':2,'ד':3,'ה':4,'ו':5,'ש':6},DN=['ראשון','שני','שלישי','רביעי','חמישי','שישי','שבת'];
function days(s){var o=[];s=s.replace(/שבת/g,'ש׳').replace(/ו?ערבי חג/g,'');s.split(/[,،]|\sו(?=[א-ת]׳)/).forEach(function(p){var m=/([א-ת])׳\s*[–-]\s*([א-ת])׳/.exec(p);if(m){for(var d=DL[m[1]];d<=DL[m[2]];d++)o.push(d);return;}(p.match(/([א-ת])׳/g)||[]).forEach(function(x){var d=DL[x[0]];if(d!=null)o.push(d);});});return o;}
function ivs(t){if(/סגור/.test(t))return [];var r=[],re=/(\d{1,2}):(\d{2})\s*[–-]\s*(\d{1,2}):(\d{2})/g,m;while((m=re.exec(t))){var x=+m[1]*60+ +m[2],y=+m[3]*60+ +m[4];if(y<=x)y+=1440;r.push([x,y]);}return r;}
function hm(x){x%=1440;return Math.floor(x/60)+':'+('0'+x%60).slice(-2);}
function st(rows){var n=new Date(),wd=n.getDay(),mn=n.getHours()*60+n.getMinutes(),by={},any=false,srt=function(a,b){return a[0]-b[0];};
rows.forEach(function(r){var ds=days(r[0]),iv=ivs(r[1]);if(ds.length)any=true;ds.forEach(function(d){by[d]=(by[d]||[]).concat(iv);});});
if(!any)return ['unk','השעות בפרטים',''];var y=by[(wd+6)%7]||[];for(var k=0;k<y.length;k++)if(y[k][1]>1440&&mn<y[k][1]-1440)return ['open','פתוח','עד '+hm(y[k][1])];
var t=(by[wd]||[]).slice().sort(srt);for(var i=0;i<t.length;i++){if(mn>=t[i][0]&&mn<t[i][1])return ['open','פתוח','עד '+hm(t[i][1])];if(mn<t[i][0])return ['later','נפתח','ב-'+hm(t[i][0])];}
for(var d=1;d<=7;d++){var x=(by[(wd+d)%7]||[]).slice().sort(srt);if(x.length)return ['closed','סגור עכשיו',(d===1?'מחר ':'ב'+DN[(wd+d)%7]+' ')+hm(x[0][0])];}return ['closed','סגור',''];}
function run(){var wd=new Date().getDay();document.querySelectorAll('.pc.pl').forEach(function(a){var rows=[].map.call(a.querySelectorAll('table tr'),function(tr){var td=tr.querySelectorAll('td');return [td[0].textContent,(td[1]||{}).textContent||''];});
var s=st(rows);a.classList.remove('st-open','st-later','st-closed','st-unk');a.classList.add('st-'+s[0]);var c=a.querySelector('.ctm');c.innerHTML='';var b=document.createElement('b');b.textContent=s[1];c.appendChild(b);if(s[2]){var m=document.createElement('small');m.textContent=s[2];c.appendChild(m);}
[].forEach.call(a.querySelectorAll('table tr'),function(tr,i){tr.classList.toggle('now',days(rows[i][0]).indexOf(wd)>-1);});});}
run();setInterval(run,60000);document.addEventListener('click',function(e){var b=e.target.closest('.nvb');if(!b)return;var o=b.parentNode.querySelector('.nvo'),on=o.hidden;o.hidden=!on;b.setAttribute('aria-expanded',on?'true':'false');});})();</script>"""


def esc(v):
    return html.escape(v or '', quote=True)


def price_sum(s):
    s = s or ''
    if re.match(r'\s*(ללא עלות|חינם|כניסה חופשית)', s):
        return 'חינם'
    n = [int(a or b) for a, b in re.findall(r'(\d+)\s*₪|₪\s*(\d+)', s)]
    if not n:
        return s if len(s) <= 22 else s[:20] + '…'
    return ('מ-' if len(set(n)) > 1 else '') + f'{min(n)} ₪'


PAGE_URL = SITE + '/'


NAV_SVG = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21s-7-6.2-7-11.5a7 7 0 0 1 14 0C19 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/></svg>'
WA_SVG = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2a10 10 0 0 0-8.6 15.1L2 22l5-1.3A10 10 0 1 0 12 2zm0 18.2a8.2 8.2 0 0 1-4.2-1.2l-.3-.2-3 .8.8-2.9-.2-.3A8.2 8.2 0 1 1 12 20.2zm4.5-6.1c-.2-.1-1.5-.7-1.7-.8s-.4-.1-.6.1-.6.8-.8 1-.3.2-.5.1a6.7 6.7 0 0 1-3.3-2.9c-.3-.4.3-.4.7-1.3.1-.2 0-.3 0-.4l-.8-1.8c-.2-.5-.4-.4-.6-.4h-.5a1 1 0 0 0-.7.3 3 3 0 0 0-.9 2.2 5.2 5.2 0 0 0 1.1 2.7 11.9 11.9 0 0 0 4.6 4c1.7.7 2.4.8 3.2.7a2.8 2.8 0 0 0 1.8-1.3 2.3 2.3 0 0 0 .2-1.3c-.1-.1-.3-.2-.5-.3z"/></svg>'


def nav_tools(addr, share=''):
    out = ''
    if addr:
        q = urllib.parse.quote(addr)
        nvo = (f'<div class="nvo" hidden><a href="https://waze.com/ul?q={q}&navigate=yes" rel="noopener">Waze</a>'
               f'<a href="https://www.google.com/maps/search/?api=1&query={q}" rel="noopener">Google Maps</a></div>')
        out += f'<button type="button" class="nvb" aria-expanded="false" aria-label="ניווט" title="ניווט">{NAV_SVG}</button>'
    else:
        nvo = ''
    if share:
        out += f'<a class="wa" aria-label="שיתוף בוואטסאפ" title="שיתוף בוואטסאפ" href="https://wa.me/?text={urllib.parse.quote(share + chr(10) + chr(10) + PAGE_URL)}" rel="noopener">{WA_SVG}</a>'
    return f'<div class="ctools">{out}{nvo}</div>' if out else ''


def place_card(raw, kind_override=None):
    name = text(re.search(r'<div class="c-name">(.*?)</div>', raw, re.S).group(1))
    km = re.search(r'<div class="c-kind">(.*?)</div>', raw)
    kind = kind_override or (text(km.group(1)) if km else '')
    wm = re.search(r'<span class="where">(.*?)</span>', raw)
    where = text(wm.group(1)) if wm else ''
    rows = re.findall(r'<div class="c-row"><b>([^<:]*):?</b>(.*?)</div>', raw, re.S)
    hrs = re.findall(r'<tr><td>(.*?)</td><td[^>]*>(.*?)</td></tr>', raw)
    links = re.findall(r'<a [^>]*href="([^"]+)"[^>]*>(.*?)</a>', raw)
    web = next((h for h, _ in links if h.startswith('http') and 'wa.me/' not in h), '')
    tel = next(((h, text(t)) for h, t in links if h.startswith('tel:')), None)
    get = lambda l: next((text(v) for k, v in rows if k.strip() == l), '')
    entry = get('כניסה') or get('מחיר')
    addr = get('כתובת') or where
    det = ''
    for k, v in rows:
        k = k.strip()
        if (k.startswith('שעות') and hrs) or k in ('טלפון', 'קישור', 'קישורים', 'אתר'):
            continue
        v = re.sub(r'(<a )', r'\1rel="noopener" ', v) if 'rel=' not in v else v
        det += f'<p><span class="lbl">{esc(k)}:</span> {v.strip()}</p>'
    if hrs:
        det += '<p><span class="lbl">שעות:</span></p><table>' + ''.join(f'<tr><td>{d}</td><td dir="ltr" style="text-align:right">{h}</td></tr>' for d, h in hrs) + '</table>'
    reg = ''
    if web:
        lab = 'לאינסטגרם' if 'instagram.' in web else 'לפייסבוק' if re.search(r'facebook\.|fb\.', web) else 'לאתר המקום'
        reg += f'<a class="cprim" href="{esc(html.unescape(web))}" rel="noopener">{lab}</a>'
    elif tel:
        reg += f'<a class="cprim" href="{esc(tel[0])}">התקשרות</a>'
    if web and tel:
        reg += f'<a class="ctel" href="{esc(tel[0])}">📞 <bdi dir="ltr">{esc(tel[1])}</bdi></a>'
    if reg:
        det += f'<div class="creg">{reg}</div>'
    free = price_sum(entry) == 'חינם'
    meta = (f'<span class="ip">{esc(where)}</span>' if where else '') + (f'<span class="ik">{esc(kind)}</span>' if kind else '') \
        + (f'<span class="ic{" fr" if free else ""}">{esc(price_sum(entry))}</span>' if entry else '')
    sh = [f'*{name}*'] + ([f'📍 {addr}'] if addr else []) + ([f'💰 כניסה: {entry}'] if entry else [])
    hl = [f'{text(d)} {text(h)}' for d, h in hrs]
    sh += ([f'🕘 {hl[0]}'] if len(hl) == 1 else ['🕘 שעות פתיחה:'] + ['   ' + x for x in hl] if hl else [])
    return (f'<details class="pc pl st-unk"><summary><div class="ctm"><b>שעות</b></div><div class="cbd"><h3>{esc(name)}</h3>'
            f'<p class="cmeta">{meta}</p></div></summary><div class="cmore">{det}{nav_tools(addr, chr(10).join(sh))}</div></details>')


def act_card(name, time, age='', place='', price='', link='', flag='', city='', when=''):
    tp = re.split(r'\s*[–-]\s*', time.strip()) if time else []
    pm = re.match(r'(\d{1,2}):', time or '')
    pm = ' pm' if pm and int(pm.group(1)) >= 12 else ''
    tcol = (f'<b dir="ltr">{esc(tp[0])}</b>' + (f'<small>עד {esc(tp[1])}</small>' if len(tp) > 1 and tp[1] else '')) if tp and tp[0] else '<b>כל היום</b>'
    free = price_sum(price) == 'חינם'
    meta = (f'<span class="ip">{esc(place)}</span>' if place else '') + (f'<span class="ia">{esc(age)}</span>' if age else '') \
        + (f'<span class="ic{" fr" if free else ""}">{esc(price_sum(price))}</span>' if price else '')
    det = ''.join(f'<p><span class="lbl">{k}:</span> ' + (f'<bdi dir="ltr">{esc(v)}</bdi>' if k == 'שעה' else esc(v)) + '</p>' for k, v in [('שעה', time), ('גילאים', age), ('מקום', place), ('מחיר', price)] if v)
    if link:
        det += f'<div class="creg"><a class="cprim" href="{esc(link)}" rel="noopener">לפרטים והרשמה</a></div>'
    sh = [f'*{name}*', '🗓 ' + ' '.join(x for x in [when or flag, time] if x)] + [f'{e} {v}' for e, v in [('📍', place), ('👶', age), ('💰', price)] if v] + ([f'לפרטים והרשמה: {link}'] if link else [])
    det += nav_tools(place, chr(10).join(sh))
    cattr = f' data-city="{esc(city)}"' if city else ''
    return (f'<details class="pc ev{pm}"{cattr}><summary><div class="ctm">{tcol}</div><div class="cbd"><h3>{esc(name)}</h3>'
            f'<p class="cmeta">{meta}</p>' + (f'<p class="cflags"><span class="cf">{esc(flag)}</span></p>' if flag else '')
            + f'</div></summary><div class="cmore">{det}</div></details>')


def cards_from(view_id, next_id):
    seg = idx[idx.index(f'id="{view_id}"'):idx.index(f'id="{next_id}"')]
    return re.findall(r'<article class="card">.*?</article>', seg, re.S)


def text(s):
    return re.sub(r'\s+', ' ', html.unescape(re.sub('<[^>]+>', ' ', s))).strip()


def parse(card):
    name = text(re.search(r'<div class="c-name">(.*?)</div>', card).group(1))
    city = text(re.search(r'<span class="where">(.*?)</span>', card).group(1))
    m = re.search(r'<b>כתובת:</b>(.*?)</div>', card)
    addr = text(m.group(1)) if m else city
    m = re.search(r'<b>כניסה:</b>(.*?)</div>', card)
    entry = text(m.group(1)) if m else ''
    hrs = [(text(a), text(b)) for a, b in re.findall(r'<tr><td>(.*?)</td><td[^>]*>(.*?)</td></tr>', card)]
    return dict(name=name, city=city, addr=addr, entry=entry, hrs=hrs)


# Emergency notice: shown on every page while tools/emergency.html exists.
EMG = open(f'{ROOT}/tools/emergency.html', encoding='utf-8').read().strip() if os.path.exists(f'{ROOT}/tools/emergency.html') else ''
# Keep the main page's copy in step with the file.
_ix = open(f'{ROOT}/index.html', encoding='utf-8').read()
_nx = re.sub(r'<!--emg-->.*?<!--/emg-->', lambda m: EMG, _ix, count=1, flags=re.S)
if _nx != _ix:
    open(f'{ROOT}/index.html', 'w', encoding='utf-8').write(_nx)
def page(slug, title, desc, h1, intro_html, body_html, faq, items, extra_ld=None):
    url = f'{SITE}/{slug}'
    ld = [
        {"@context": "https://schema.org", "@type": "CollectionPage", "url": url, "name": h1, "inLanguage": "he",
         "description": desc, "isPartOf": {"@id": f"{SITE}/#site"}},
        {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "צריך כפר שלם", "item": f"{SITE}/"},
            {"@type": "ListItem", "position": 2, "name": h1, "item": url}]},
        {"@context": "https://schema.org", "@type": "ItemList", "name": h1, "numberOfItems": len(items),
         "itemListElement": [{"@type": "ListItem", "position": i + 1, "item": it} for i, it in enumerate(items)]},
        {"@context": "https://schema.org", "@type": "FAQPage", "inLanguage": "he", "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]},
    ] + (extra_ld or [])
    lds = ''.join('<script type="application/ld+json">' + json.dumps(x, ensure_ascii=False) + '</script>' for x in ld)
    faq_html = ''.join(f'<details><summary>{html.escape(q)}</summary><p>{html.escape(a)}</p></details>' for q, a in faq)
    return f'''<!doctype html>
<html lang="he" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website"><meta property="og:locale" content="he_IL"><meta property="og:title" content="{html.escape(h1)}"><meta property="og:description" content="{html.escape(desc)}"><meta property="og:url" content="{url}"><meta property="og:image" content="{SITE}/og-image.png">
<link rel="icon" type="image/png" sizes="32x32" href="/icon-32.png"><link rel="apple-touch-icon" href="/icon-180.png">
<link rel="preload" href="/fonts/assistant-var.woff2" as="font" type="font/woff2" crossorigin><link rel="preload" href="/fonts/playpen-hebrew-var.woff2" as="font" type="font/woff2" crossorigin>
{lds}
{style}
{theme}
</head><body><main>{EMG}
<div class="top"><img src="/icon-192.png" alt=""><a class="home" href="/">צריך כפר שלם</a></div>
<h1>{h1}</h1>
{intro_html}
{body_html}
<h2>שאלות ותשובות</h2>
{faq_html}
<p style="margin-top:24px">המידע נאסף ממקורות ציבוריים וממארגני הפעילויות, ועשוי להשתנות. לפני שמגיעים כדאי לוודא שעות ומחירים מול המקום. משהו לא מדויק? <a href="/#join">כתבי לנו</a>.</p>
<a class="cta" href="/">ללוח הפעילויות היומי</a>
<p style="margin-top:20px"><b>עוד באתר:</b> <a href="/kids-activities-nahariya">פעילויות לילדים בנהריה</a> · <a href="/gimboree-nahariya">ג׳ימבורי</a> · <a href="/cafes-nahariya">בתי קפה עם מדשאה</a> · <a href="/baby-activities-nahariya">פעילויות לתינוקות לפי ימים</a> · <a href="/kids-shows-nahariya">הצגות ילדים</a> · <a href="/rainy-day-nahariya">יום גשום</a> · <a href="/weekend-nahariya">מה עושים בסופ״ש</a></p>
<footer><a href="/">לעמוד הראשי</a> · <a href="/about">אודות</a> · <a href="/legal">כללי הקהילה, מדיניות פרטיות ותנאי שימוש</a></footer>
</main>
{bnav}
{PC_JS}
<script>(function(){{try{{var t=new Intl.DateTimeFormat('en-CA',{{timeZone:'Asia/Jerusalem'}}).format(new Date());}}catch(e){{var n=new Date();t=n.getFullYear()+'-'+('0'+(n.getMonth()+1)).slice(-2)+'-'+('0'+n.getDate()).slice(-2);}}document.querySelectorAll('.hday[data-date]').forEach(function(s){{if(s.getAttribute('data-date')<t){{s.remove();}}}});}})();</script></body></html>
'''


# ---------- gimboree page ----------
PAGE_URL = f'{SITE}/gimboree-nahariya'
gyms = [parse(c) for c in cards_from('v-play', 'v-cafes')]


def card_html(g):
    return place_card(next(c for c in cards_from('v-play', 'v-cafes') if g['name'] == text(re.search(r'<div class="c-name">(.*?)</div>', c).group(1))))


free_nah = [g['name'].replace("ג'ימבורי ", '') for g in gyms if g['city'] == 'נהריה' and g['entry'] == 'חינם']
morning = [g for g in gyms if any(re.match(r'\s*(8|9|10|11):', h) for _, h in g['hrs'])]
by_city = {}
for g in gyms:
    by_city.setdefault(g['city'], []).append(g)
order = ['נהריה', 'עכו', 'שלומי'] + [c for c in by_city if c not in ('נהריה', 'עכו', 'שלומי')]
cities = [c for c in order if c in by_city]

body = '<nav class="toc" aria-label="לפי עיר">' + ''.join(f'<a href="#city-{i}">{c} ({len(by_city[c])})</a>' for i, c in enumerate(cities)) + '</nav>'
for i, c in enumerate(cities):
    body += f'<h2 id="city-{i}">ג׳ימבורי ב{c}</h2><div class="pcs">' + ''.join(card_html(g) for g in by_city[c]) + '</div>'

def hrs_txt(g):
    return '; '.join(f'{d} {h}' for d, h in g['hrs'])

faq = [
    ("איפה יש ג׳ימבורי בנהריה?", f"בנהריה יש {len(by_city.get('נהריה', []))} ג׳ימבוריים: " + ', '.join(g['name'].replace("ג'ימבורי ", '') for g in by_city.get('נהריה', [])) + ". בעמוד הזה יש כתובת, שעות ומחיר לכל אחד מהם."),
    ("איפה יש ג׳ימבורי בחינם בנהריה?", "בכל הג׳ימבוריים של המתנ״סים בנהריה הכניסה חופשית: " + ', '.join(free_nah) + "."),
    ("באילו שעות פתוחים הג׳ימבוריים של המתנ״סים בנהריה?", "הג׳ימבוריים של המתנ״סים בנהריה פתוחים אחר הצהריים, בין 16:00 ל־20:00, והכניסה חופשית. מומלץ להגיע עד 18:30. אם מגיעים במיוחד, כדאי להתקשר לפני, כי לפעמים סוגרים מוקדם."),
    ("איפה יש ג׳ימבורי בבוקר?", ' '.join(f"{g['name'].replace(chr(39),'׳')}: " + '; '.join(f"{d} {h.split(' · ')[0]}" for d, h in g['hrs'] if re.match(r'\s*(8|9|10|11):', h)) + '.' for g in morning) + " שאר הג׳ימבוריים פתוחים אחר הצהריים."),
    ("איפה יש ג׳ימבורי בעכו ובשלומי?", ' '.join(f"ב{c}: " + ', '.join(f"{g['name'].replace(chr(39),'׳')} ({g['addr']})" for g in by_city[c]) + '.' for c in cities if c != 'נהריה')),
    ("מאיזה גיל אפשר להגיע לג׳ימבורי?", "הג׳ימבוריים מתאימים לתינוקות ולפעוטות עד גיל 6. במקומות שיש בהם שעות לגילאים מסוימים, טווח הגילים מופיע ליד השעות."),
    ("האם צריך להירשם מראש?", "בדרך כלל לא. מגיעים בשעות הפתיחה. כדאי לוודא שעות מול המקום, כי לפעמים יש שינויים בחגים או אירועים."),
]

items = []
for g in gyms:
    items.append({"@type": "Place", "name": g['name'].replace("'", '׳'),
                  "address": {"@type": "PostalAddress", "streetAddress": g['addr'], "addressLocality": g['city'], "addressCountry": "IL"},
                  "description": f"ג׳ימבורי לתינוקות ופעוטות. כניסה: {g['entry'] or 'לבירור'}. שעות: {hrs_txt(g)}"})

intro = (f'<p>כל הג׳ימבוריים ומרחבי המשחק המקורים לתינוקות ולפעוטות בנהריה, בעכו ובשלומי, במקום אחד, עם כתובות, שעות פתיחה ומחירים. '
         f'בג׳ימבוריים של המתנ״סים בנהריה הכניסה חופשית.</p>'
         f'<p>מחפשת פעילות מסודרת עם מנחה? <a href="/">בלוח הפעילויות</a> יש מפגשים לאמהות ותינוקות כל יום.</p>')

out = page('gimboree-nahariya',
           'ג׳ימבורי בנהריה, עכו ושלומי – שעות, כתובות ומחירים | צריך כפר שלם',
           'כל הג׳ימבוריים לתינוקות ופעוטות בנהריה, עכו ושלומי: שעות פתיחה, כתובות ומחירים. ג׳ימבורי בחינם במתנ״סים, ג׳ימבורי בבוקר ואחר הצהריים.',
           'ג׳ימבורי בנהריה והגליל המערבי', intro, body, faq, items)
open(f'{ROOT}/gimboree-nahariya.html', 'w', encoding='utf-8').write(out)
print('gimboree-nahariya.html', len(gyms), 'places')


# ---------- cafes page ----------
def raw_card(c):
    c = re.sub(r'<div class="c-name">(.*?)</div>', r'<h3>\1</h3>', c, count=1)
    return c.replace('class="hrs"', '')

PAGE_URL = f'{SITE}/cafes-nahariya'
cafes_raw = cards_from('v-cafes', 'v-kfar')
cafes = []
for c in cafes_raw:
    p = parse(c)
    kind = text(re.search(r'<div class="c-kind">(.*?)</div>', c).group(1))
    m = re.search(r'<b>לילדים:</b>(.*?)</div>', c)
    kids = text(m.group(1)) if m else ''
    cafes.append(dict(p, kind=kind, kids=kids, raw=place_card(c)))
groups = [('נהריה', [c for c in cafes if c['city'] == 'נהריה']),
          ('הגליל המערבי', [c for c in cafes if c['city'] != 'נהריה'])]
body = '<nav class="toc" aria-label="לפי אזור">' + ''.join(f'<a href="#area-{i}">{n} ({len(l)})</a>' for i, (n, l) in enumerate(groups)) + '</nav>'
for i, (n, l) in enumerate(groups):
    title = 'בתי קפה עם מדשאה בנהריה' if n == 'נהריה' else 'בתי קפה עם מדשאה בגליל המערבי'
    body += f'<h2 id="area-{i}">{title}</h2><div class="pcs">' + ''.join(c['raw'] for c in l) + '</div>'

def fri(c):
    for d, h in c['hrs']:
        if 'ו׳' in d and 'סגור' not in h:
            return h
    return None

fri_open = [f"{c['name']} ({c['city']}, {fri(c)})" for c in cafes if fri(c)]
cfaq = [
    ("איפה יש בית קפה עם מדשאה בנהריה?", "בנהריה: " + ', '.join(f"{c['name']} ({c['addr']})" for c in groups[0][1]) + ". בכולם יש מדשאה או מקום נוח לשבת עם תינוקות ופעוטות."),
    ("אילו בתי קפה בגליל המערבי מתאימים לילדים?", ', '.join(f"{c['name']} ב{c['city']}" for c in groups[1][1]) + ". לכל מקום מצוין בעמוד למה הוא מתאים לילדים."),
    ("איזה בית קפה עם מדשאה פתוח ביום שישי?", "ביום שישי פתוחים: " + ', '.join(fri_open) + ". כדאי לוודא שעות לפני שמגיעים."),
    ("מה הופך בית קפה למתאים לתינוקות?", "בעמוד הזה מופיעים רק מקומות עם מדשאה, צל או פינה נוחה לפרוש שמיכה, שבהם נעים לשבת עם תינוק או פעוט. לא מסעדות ערב ולא מקומות צפופים בלבד."),
]
citems = [{"@type": "CafeOrCoffeeShop" if 'קפה' in c['kind'] or 'מאפייה' in c['kind'] else "FoodEstablishment",
           "name": c['name'], "address": {"@type": "PostalAddress", "streetAddress": c['addr'], "addressLocality": c['city'], "addressCountry": "IL"},
           "description": (c['kind'] + '. ' + c['kids'])[:300]} for c in cafes]
cintro = ('<p>בתי קפה, מאפיות ועגלות קפה בנהריה ובגליל המערבי שבהם יש מדשאה, צל או מקום נוח לשבת עם תינוקות ופעוטות. '
          'לכל מקום מצוינים כתובת, שעות פתיחה, טלפון ולמה הוא מתאים לילדים.</p>'
          '<p>גם <a href="/gimboree-nahariya">ג׳ימבורי בנהריה</a> ו<a href="/baby-activities-nahariya">פעילויות לתינוקות</a> מרוכזים אצלנו.</p>')
open(f'{ROOT}/cafes-nahariya.html', 'w', encoding='utf-8').write(page(
    'cafes-nahariya',
    'בתי קפה עם מדשאה לתינוקות ופעוטות בנהריה והגליל המערבי | צריך כפר שלם',
    'בתי קפה ומאפיות עם מדשאה בנהריה ובגליל המערבי שמתאימים לתינוקות ופעוטות: כתובות, שעות פתיחה, טלפונים ומה יש שם לילדים.',
    'בתי קפה עם מדשאה לתינוקות ופעוטות', cintro, body, cfaq, citems))
print('cafes-nahariya.html', len(cafes), 'places')


# ---------- baby activities page ----------
DAYS = ['ראשון', 'שני', 'שלישי', 'רביעי', 'חמישי', 'שישי', 'שבת']
import datetime
acts = []
for m in re.finditer(r'data-date="(\d{4}-\d{2}-\d{2})"', idx):
    d = m.group(1)
    end = idx.find('</section>', m.end())
    for attrs, inner in re.findall(r'<article class="act"([^>]*)>(.*?)</article>', idx[m.end():end], re.S):
        if 'data-off' in attrs:
            continue
        amin = int((re.search(r'data-amin="(\d+)"', attrs) or [0, 0])[1] or 0)
        name = text(re.search(r'<span class="name">(.*?)</span>', inner).group(1))
        t = re.search(r'<span dir="ltr">(.*?)</span>', inner)
        def grab(pat):
            m2 = re.search(pat, inner, re.S)
            return text(m2.group(1)) if m2 else ''
        age = grab(r'גילאים: (.*?)(?:<br|$)')
        place = grab(r'מיקום: (.*?)(?: · מחיר|<br)')
        price = grab(r'מחיר: (.*?)(?:<br|$)').split(' · ')[0][:60]
        _dp = re.search(r'data-place="([^"]*)"', attrs)
        _mx = re.search(r'data-amax="(\d+)"', attrs)
        acts.append(dict(amax=int(_mx.group(1)) if _mx else 72, dp=html.unescape(_dp.group(1)) if _dp else '', date=d, wd=(datetime.date.fromisoformat(d).weekday() + 1) % 7, amin=amin, name=name,
                         time=text(t.group(1)) if t else '', age=age, place=place, price=price))
PAGE_URL = f'{SITE}/baby-activities-nahariya'
today = datetime.date.today().isoformat()
window = [a for a in acts if a['date'] >= today]
count = {}
for a in window:
    count[(a['wd'], a['name'])] = count.get((a['wd'], a['name']), 0) + 1
weekly = {}
for a in window:
    if count[(a['wd'], a['name'])] >= 2 and a['amin'] <= 12 and not re.search(r'סדנה להורים|לאבות', a['name']):
        weekly.setdefault(a['wd'], {}).setdefault(a['name'], a)

def tkey(a):
    m = re.match(r'(\d{1,2}):(\d{2})', a['time'])
    return int(m.group(1)) * 60 + int(m.group(2)) if m else 9999

body = '<nav class="toc" aria-label="לפי אזור"><a href="#nahariya">נהריה</a><a href="#area">עכו, מעלות, הקריות והסביבה</a></nav>'
aitems = []
def _flag(w, a):
    # "every week" only when it really runs weekly from its first upcoming date; otherwise point to the dates
    ds = sorted({datetime.date.fromisoformat(x['date']) for x in window if x['wd'] == w and x['name'] == a['name']})
    steady = len(ds) >= 4 and all((y - x).days == 7 for x, y in zip(ds, ds[1:])) and not re.search(r'מפגשים|מתוך', a['age'])
    return f'כל יום {DAYS[w]}' if steady else 'בתאריכים: ' + ', '.join(f'{d.day}.{d.month}' for d in ds[:4]) + (' ועוד' if len(ds) > 4 else '')
def _weekly_block(pred, where):
    out = ''
    for w in sorted(weekly):
        day = [a for a in sorted(weekly[w].values(), key=tkey) if pred(a)]
        if not day:
            continue
        out += f'<h3 class="hd">יום {DAYS[w]}</h3><div class="pcs">'
        for a in day:
            out += act_card(a['name'], a['time'], a['age'], a['place'], a['price'], flag=_flag(w, a))
            aitems.append({"@type": "Thing", "name": a['name'], "description": f"ימי {DAYS[w]} {a['time']}, {a['place']}. {a['age']}".strip()})
        out += '</div>'
    return out
body += '<h2 id="nahariya">פעילויות לתינוקות בנהריה לפי ימים</h2>' + _weekly_block(lambda a: 'נהריה' in a['dp'], 'נהריה')
body += '<h2 id="area">פעילויות לתינוקות בעכו, במעלות, בקריות ובסביבה</h2>' + _weekly_block(lambda a: 'נהריה' not in a['dp'], '')
free = sorted({re.split(r' – | \(', a['name'])[0] for w in weekly for a in weekly[w].values() if re.search(r'ללא עלות|חינם|כניסה חופשית', a['price'])})
nurse = sorted({re.split(r' – | \(', a['name'])[0] for w in weekly for a in weekly[w].values() if 'הנקה' in a['name']})
def _be(place):
    if place.startswith('ה'):
        return 'ב' + place[1:]
    return ('ב־' if place.startswith('ב') else 'ב') + place
def _where(pred, empty):
    seen, out = set(), []
    for a in sorted(window, key=lambda a: (a['dp'].split(',')[-1].strip() != 'נהריה', a['date'])):
        if not pred(a):
            continue
        base = re.sub(r'\s*\([^)]*\)', '', a['name']).strip()
        if a['dp'] in seen or not a['dp']:
            continue
        seen.add(a['dp'])
        out.append(f"{base} {_be(a['dp'])}")
        if len(out) == 5:
            break
    return ('למשל: ' + '; '.join(out) + '. התאריכים והשעות המדויקים נמצאים בלוח הפעילויות באתר.') if out else empty
afaq = [
    ("אילו פעילויות יש לתינוקות בנהריה?", "כל שבוע יש בנהריה ובגליל המערבי מפגשים קבועים לאמהות ותינוקות: גן עם אמא, מפגשי תנועה ומוזיקה, יוגה ועיסוי תינוקות, מפגשי הנקה ומפגשי שיח לאמהות. בעמוד הזה הם מסודרים לפי ימי השבוע, ובלוח הפעילויות באתר יש גם פעילויות חד־פעמיות."),
    ("יש פעילויות חינמיות לאמהות בחופשת לידה?", ("כן, למשל: " + ', '.join(free) + ".") if free else "כן, בלוח הפעילויות אפשר לסנן לפי עלות ולראות רק פעילויות ללא עלות."),
    ("איפה יש מפגשי הנקה בנהריה?", ("מפגשי הנקה קבועים: " + ', '.join(nurse) + ".") if nurse else "בלוח הפעילויות באתר מופיעים מפגשי הנקה כשהם מתקיימים."),
    ("איפה יש יוגה לתינוקות בנהריה והסביבה?", _where(lambda a: 'יוגה' in a['name'], 'בלוח הפעילויות באתר מופיעים מפגשי יוגה לתינוקות כשהם מתקיימים.')),
    ("איפה יש עיסוי תינוקות בנהריה והסביבה?", _where(lambda a: 'עיסוי' in a['name'], 'בלוח הפעילויות באתר מופיעים מפגשי עיסוי תינוקות כשהם מתקיימים.')),
    ("איך יודעים על פעילויות חדשות לתינוקות?", "הלוח באתר מתעדכן כמה פעמים בשבוע. אפשר גם להירשם לעדכון השבועי במייל, שיוצא בימי חמישי, או להצטרף לערוץ הווטסאפ של צריך כפר שלם."),
    ("מאיזה גיל אפשר להגיע?", "בעמוד הזה מופיעות פעילויות שמתאימות כבר לתינוקות בשנה הראשונה. ליד כל פעילות מצוין טווח הגילים."),
]
aintro = ('<p>כל הפעילויות הקבועות לתינוקות בנהריה, מסודרות לפי ימי השבוע, ואחריהן הפעילויות בעכו, במעלות, בקריות ובסביבה: גן עם אמא, מוזיקה ותנועה, יוגה ועיסוי תינוקות, מפגשי הנקה ומפגשי שיח לאמהות בחופשת לידה.</p>'
          '<p>חלק מהמפגשים הם סדרות עם מספר מפגשים מוגבל, והתאריכים המדויקים מופיעים בלוח.</p><p>הלוח המלא, כולל פעילויות חד־פעמיות וסינון לפי גיל, שעה ומחיר, נמצא <a href="/">בעמוד הראשי</a>. יש גם <a href="/gimboree-nahariya">ג׳ימבורי</a> ו<a href="/cafes-nahariya">בתי קפה עם מדשאה</a>.</p>')
open(f'{ROOT}/baby-activities-nahariya.html', 'w', encoding='utf-8').write(page(
    'baby-activities-nahariya',
    'פעילויות לתינוקות בנהריה והגליל המערבי – לפי ימים | צריך כפר שלם',
    'פעילויות לתינוקות בנהריה ובגליל המערבי לפי ימי השבוע, לאמהות ולאבות בחופשת לידה: גן עם אמא, יוגה ועיסוי תינוקות, מוזיקה ותנועה ומפגשי הנקה, עם שעות, מקומות ומחירים.',
    'פעילויות לתינוקות בנהריה', aintro, body, afaq, aitems))
print('baby-activities-nahariya.html', sum(len(v) for v in weekly.values()), 'weekly activities')


# ---------- hanukkah page ----------
PAGE_URL = f'{SITE}/hanukkah-nahariya'
HSTART, HEND = '2026-12-01', '2026-12-13'
CITIES = ['נהריה', 'עכו', 'שלומי', 'מעלות-תרשיחא', 'כפר ורדים', 'מעלות', 'מעלה יוסף']
shows = []
for m in re.finditer(r'data-date="(\d{4}-\d{2}-\d{2})"', idx):
    d = m.group(1)
    if not (HSTART <= d <= HEND):
        continue
    end = idx.find('</section>', m.end())
    for attrs, inner in re.findall(r'<article class="act"([^>]*)>(.*?)</article>', idx[m.end():end], re.S):
        name = text(re.search(r'<span class="name">(.*?)</span>', inner).group(1))
        if 'חנוכה' not in name:
            continue
        def grab(pat):
            m2 = re.search(pat, inner, re.S)
            return text(m2.group(1)) if m2 else ''
        t = grab(r'<span dir="ltr">(.*?)</span>')
        first = re.search(r'שעה: <span dir="ltr">[^<]*</span> · (.*?)<br', inner, re.S)
        age = text(first.group(1)).replace('גילאים: ', '') if first else ''
        place = grab(r'מיקום: (.*?)(?: · מחיר|<br)')
        price = grab(r'מחיר: (.*?)(?:<br|$)').split(' · ')[0]
        link = re.search(r'הרשמה:.*?<a href="([^"]+)"', inner, re.S)
        dp = re.search(r'data-place="([^"]*)"', attrs)
        dp = html.unescape(dp.group(1)) if dp else place
        city = next((c for c in CITIES if c in dp or c in place), dp.split(',')[-1].strip())
        shows.append(dict(city=city, date=d, name=name.replace('חנוכה: ', ''), time=t, age=age, place=place, price=price,
                          link=html.unescape(link.group(1)) if link else ''))
DAYNAME = ['שני', 'שלישי', 'רביעי', 'חמישי', 'שישי', 'שבת', 'ראשון']
def hdate(d):
    dt = datetime.date.fromisoformat(d)
    return f'יום {DAYNAME[dt.weekday()]}, {dt.day}.{dt.month}'
def _tm(t):
    m = re.match(r'(\d{1,2}):(\d{2})', t)
    return int(m.group(1)) * 60 + int(m.group(2)) if m else 9999
shows.sort(key=lambda x: (x['date'], _tm(x['time'])))
cities = sorted({sh['city'] for sh in shows}, key=lambda c: (c != 'נהריה', -sum(1 for x in shows if x['city'] == c), c))
body = '<h2>הצגות ומופעי חנוכה לפעוטות וילדים</h2>'
body += ('<div class="hf" role="group" aria-label="סינון לפי עיר"><button type="button" class="on" data-c="">כל הערים</button>'
         + ''.join(f'<button type="button" data-c="{html.escape(c)}">{html.escape(c)}</button>' for c in cities) + '</div>')
eitems = []
cur = None
for sh in shows:
    if sh['date'] != cur:
        if cur:
            body += '</div></section>'
        cur = sh['date']
        body += f'<section class="hday" data-date="{cur}"><h3 class="hd">{hdate(cur)}</h3><div class="pcs">'
    body += act_card(sh['name'], sh['time'], sh['age'], sh['place'], sh['price'], sh['link'], city=sh['city'], when=hdate(sh['date']))
    st = re.match(r'(\d{1,2}):(\d{2})', sh['time'])
    ev = {"@type": "Event", "name": sh['name'], "startDate": sh['date'] + (f"T{int(st.group(1)):02d}:{st.group(2)}:00+02:00" if st else ''),
          "eventStatus": "https://schema.org/EventScheduled", "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode",
          "location": {"@type": "Place", "name": sh['place'], "address": {"@type": "PostalAddress", "addressLocality": sh['city'], "addressCountry": "IL"}},
          "description": f"{sh['name']} – {sh['age']}. {sh['price']}".strip(), "isAccessibleForFree": False}
    pm = re.search(r'(\d+)\s*₪', sh['price'])
    isfree = bool(re.search(r'ללא עלות|חינם|כניסה חופשית', sh['price']))
    ev["isAccessibleForFree"] = isfree
    ev["offers"] = {"@type": "Offer", "priceCurrency": "ILS", "url": sh['link'] or f'{SITE}/hanukkah-nahariya', "availability": "https://schema.org/InStock"}
    if isfree:
        ev["offers"]["price"] = "0"
    elif pm:
        ev["offers"]["price"] = pm.group(1)
    else:
        del ev["offers"]  # price unknown: Google flags an Offer without price
    eitems.append(ev)
if cur:
    body += '</div></section>'
body += ('<style>.hf{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0 4px}.hf button{font:inherit;font-size:.9rem;font-weight:600;border:1px solid var(--line);background:transparent;color:var(--ink);border-radius:999px;padding:5px 14px;cursor:pointer}'
         '.hf button.on{background:var(--accent);color:var(--accent-fg);border-color:transparent}.hf button:focus-visible{outline:2px solid var(--ink);outline-offset:2px}'
         '.hd{font-family:var(--f-display);font-size:1.15rem;margin:22px 0 0;color:var(--ink)}.hday[hidden],.pc[hidden]{display:none}</style>'
         '<script>(function(){var bs=document.querySelectorAll(".hf button");bs.forEach(function(b){b.addEventListener("click",function(){var c=b.getAttribute("data-c");'
         'bs.forEach(function(x){x.classList.toggle("on",x===b);x.setAttribute("aria-pressed",x===b?"true":"false");});'
         'document.querySelectorAll(".hday").forEach(function(s){var any=false;s.querySelectorAll(".pc").forEach(function(k){var ok=!c||k.getAttribute("data-city")===c;k.hidden=!ok;if(ok)any=true;});s.hidden=!any;});});});})();</script>')
body += ('<h2>פעילויות לתינוקות בחנוכה</h2><p>רוב המפגשים הקבועים לאמהות ותינוקות ממשיכים בחנוכה כרגיל, כמו גן עם אמא, מפגשי תנועה ומוזיקה ומפגשי הנקה. '
         'כל המפגשים לפי ימים נמצאים ב<a href="/baby-activities-nahariya">עמוד הפעילויות לתינוקות</a>, וכדאי לוודא מול המארגנת שהמפגש מתקיים בחג.</p>'
         '<h2>עוד רעיונות לימי החג</h2><p><a href="/gimboree-nahariya">ג׳ימבורי בנהריה</a>, ברוב המתנ״סים בכניסה חופשית, ו<a href="/cafes-nahariya">בתי קפה עם מדשאה</a> לבוקר יפה בחוץ.</p>')
hfaq = [
    ("מתי חנוכה 2026?", "חנוכה תשפ״ז מתחיל ביום שישי, 4 בדצמבר 2026, עם הדלקת הנר הראשון, ונמשך עד מוצאי שבת, 12 בדצמבר 2026."),
    ("אילו הצגות חנוכה יש לפעוטות בנהריה?", ' '.join(f"{sh['name']} ({hdate(sh['date'])}, {sh['place']}, {sh['age']})." for sh in shows if sh['age'] and re.search(r'[2-3]', sh['age']))),
    ("כמה עולה הצגת חנוכה בנהריה?", "רוב מופעי החנוכה של העירייה עולים 20 ₪ לכרטיס, וכל משתתף צריך כרטיס. המחיר של כל מופע מצוין ליד הפרטים שלו."),
    ("יש פעילויות לתינוקות בחנוכה?", "כן. רוב המפגשים הקבועים לאמהות ותינוקות ממשיכים כרגיל בחנוכה. הרשימה המלאה לפי ימים נמצאת בעמוד הפעילויות לתינוקות באתר."),
]
hintro = ('<p>חנוכה תשפ״ז מתחיל ביום שישי, 4 בדצמבר 2026, ונמשך עד מוצאי שבת, 12 בדצמבר. כאן ריכזנו לפי תאריכים את הצגות ומופעי החנוכה לפעוטות ולילדים בנהריה ובגליל המערבי (אפשר לסנן לפי עיר), '
          'יחד עם רעיונות לבילוי עם תינוקות בימי החג.</p><p>כדאי להזמין כרטיסים מראש, כי למופעים רבים המקומות מוגבלים.</p>')
open(f'{ROOT}/hanukkah-nahariya.html', 'w', encoding='utf-8').write(page(
    'hanukkah-nahariya',
    'חנוכה 2026 בנהריה: הצגות ופעילויות לפעוטות ותינוקות | צריך כפר שלם',
    'הצגות ומופעי חנוכה 2026 לפעוטות וילדים בנהריה, עם תאריכים, שעות, גילאים ומחירים, ורעיונות לפעילויות עם תינוקות בימי החג.',
    'חנוכה 2026 בנהריה: הצגות ופעילויות לפעוטות ותינוקות', hintro, body, hfaq, eitems))
print('hanukkah-nahariya.html', len(shows), 'shows')

# ---------- generic upcoming-events helper ----------
CITIES2 = ['נהריה', 'עכו', 'שלומי', 'מעלות-תרשיחא', 'כפר ורדים', 'מעלה יוסף', 'קרית ים', 'קרית ביאליק', 'קרית מוצקין', 'קרית אתא', 'מוצקין']
KRAYOT = ['קרית ים', 'קרית ביאליק', 'קרית מוצקין', 'קרית אתא']
def upcoming(pred, start, end):
    out = []
    for m in re.finditer(r'<section class="day[^"]*" id="d[\d-]+" data-date="(\d{4}-\d{2}-\d{2})".*?</section>', idx, re.S):
        d = m.group(1)
        if not (start <= d <= end):
            continue
        for cls, attrs, inner in re.findall(r'<article class="act([^"]*)"([^>]*)>(.*?)</article>', m.group(0), re.S):
            if 'cxl' in cls:
                continue
            name = text(re.search(r'<span class="name">(.*?)</span>', inner).group(1))
            dp = re.search(r'data-place="([^"]*)"', attrs)
            dp = html.unescape(dp.group(1)) if dp else ''
            if not pred(name, dp):
                continue
            def grab(pat):
                m2 = re.search(pat, inner, re.S)
                return text(m2.group(1)) if m2 else ''
            first = re.search(r'שעה: <span dir="ltr">[^<]*</span>(?:[^·<]*)· (.*?)<br', inner, re.S)
            age = text(first.group(1)).replace('גילאים: ', '').replace('גילאי ', '') if first else ''
            place = grab(r'מיקום: (.*?)(?: · מחיר|<br)')
            price = grab(r'מחיר: (.*?)(?:<br|$)').split(' · ')[0]
            link = re.search(r'<a href="(https?://[^"]+)"', inner)
            city = next((c for c in CITIES2 if c in dp or c in place), dp.split(',')[-1].strip())
            if city == 'מוצקין':
                city = 'קרית מוצקין'
            _mx = re.search(r'data-amax="(\d+)"', attrs)
            out.append(dict(amax=int(_mx.group(1)) if _mx else 72, dp=dp, city=city, date=d, name=name, time=grab(r'<span dir="ltr">(.*?)</span>'), age=age, place=place or dp,
                            price=price, link=html.unescape(link.group(1)) if link else ''))
    out.sort(key=lambda x: (x['date'], _tm(x['time'])))
    return out

def event_cards(evs, fallback_url):
    body, items, cur = '', [], None
    for sh in evs:
        if sh['date'] != cur:
            if cur:
                body += '</div></section>'
            cur = sh['date']
            body += f'<section class="hday" data-date="{cur}"><h3 class="hd">{hdate(cur)}</h3><div class="pcs">'
        body += act_card(sh['name'], sh['time'], sh['age'], sh['place'], sh['price'], sh['link'], city=sh['city'], when=hdate(sh['date']))
        st = re.match(r'(\d{1,2}):(\d{2})', sh['time'])
        ev = {"@type": "Event", "name": sh['name'], "startDate": sh['date'] + (f"T{int(st.group(1)):02d}:{st.group(2)}:00+02:00" if st else ''),
              "eventStatus": "https://schema.org/EventScheduled", "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode",
              "location": {"@type": "Place", "name": sh['place'], "address": {"@type": "PostalAddress", "addressLocality": sh['city'], "addressCountry": "IL"}},
              "description": f"{sh['name']} – {sh['age']}. {sh['price']}".strip()}
        isfree = bool(re.search(r'ללא עלות|חינם|כניסה חופשית', sh['price']))
        pm = re.search(r'(\d+)\s*₪', sh['price'])
        ev["isAccessibleForFree"] = isfree
        if isfree or pm:
            ev["offers"] = {"@type": "Offer", "priceCurrency": "ILS", "url": sh['link'] or fallback_url, "availability": "https://schema.org/InStock",
                            "price": "0" if isfree else pm.group(1)}
        items.append(ev)
    if cur:
        body += '</div></section>'
    return body, items

def city_filter(evs):
    cs = sorted({e['city'] for e in evs}, key=lambda c: (c != 'נהריה', c in KRAYOT, -sum(1 for x in evs if x['city'] == c), c))
    return ('<div class="hf" role="group" aria-label="סינון לפי עיר"><button type="button" class="on" data-c="">כל הערים</button>'
            + ''.join(f'<button type="button" data-c="{html.escape(c)}">{html.escape(c)}</button>' for c in cs) + '</div>')

FILTER_JS = body[body.index('<style>.hf'):body.index('</script>') + 9]
TODAY = datetime.date.today().isoformat()
HORIZON = (datetime.date.today() + datetime.timedelta(days=120)).isoformat()

# ---------- kids shows page ----------
SCHOOL_AGE = ['היי סקול דרמה', 'D.N.A', 'סולטיז']
def is_show(name, place):
    if any(x in name for x in SCHOOL_AGE):
        return False
    return bool(re.search(r'הצג|מופע|תיאטרון|מחזמר', name) or re.search(r'היכל התרבות|היכל התיאטרון', place))
PAGE_URL = f'{SITE}/kids-shows-nahariya'
shows2 = upcoming(is_show, TODAY, HORIZON)
sbody, sitems = event_cards(shows2, f'{SITE}/kids-shows-nahariya')
sbody = '<h2>הצגות ילדים לפי תאריכים</h2>' + city_filter(shows2) + sbody + FILTER_JS
sbody += ('<h2>עוד רעיונות</h2><p>לפעוטות שעוד קטנים להצגה: <a href="/gimboree-nahariya">ג׳ימבורי בנהריה</a>, '
          '<a href="/baby-activities-nahariya">פעילויות לתינוקות לפי ימים</a>, ולימים גשומים: <a href="/rainy-day-nahariya">מה עושים עם ילדים ביום גשום</a>.</p>')
nah_s = [x for x in shows2 if x['city'] == 'נהריה']
sfaq = [
    ("איפה יש הצגות ילדים בנהריה?", "רוב הצגות הילדים בנהריה מתקיימות בהיכל התרבות נהריה. באזור יש הצגות גם בהיכלי התרבות בעכו ובמעלות-תרשיחא, במארג בכפר ורדים ובהיכל התיאטרון בקרית מוצקין."),
    ("אילו הצגות ילדים יש בקרוב בנהריה?", ' '.join(f"{x['name']} ({hdate(x['date'])}, {x['time']})." for x in nah_s[:6]) or "כרגע אין הצגות ילדים מתוכננות בנהריה. כדאי לבדוק שוב בקרוב."),
    ("איפה יש הצגות ילדים בעכו, במעלות ובקריות?", ' '.join(f"{c}: " + ', '.join(f"{x['name']} ({hdate(x['date'])})" for x in [y for y in shows2 if y['city'] == c][:2]) + '.' for c in sorted({y['city'] for y in shows2 if y['city'] != 'נהריה'}, key=lambda c: (c in KRAYOT, c not in ('עכו', 'מעלות-תרשיחא'), c))) or "כרגע אין הצגות ילדים מתוכננות מחוץ לנהריה. כדאי לבדוק שוב בקרוב."),
    ("מאיזה גיל אפשר ללכת להצגת ילדים?", "רוב הצגות הילדים מתאימות מגיל 2–3. הגיל המומלץ לכל הצגה מופיע בפרטים שלה, ובהרבה הצגות כל צופה צריך כרטיס, גם פעוטות."),
    ("כמה עולה הצגת ילדים?", "המחיר משתנה בין ההצגות. המחיר של כל הצגה מופיע בפרטים שלה, כשהוא ידוע."),
]
sintro = ('<p>כל הצגות הילדים הקרובות לגילאי 2–6 בנהריה, בגליל המערבי ובקריות, במקום אחד ולפי תאריכים: שעה, גיל, מקום ומחיר, וקישור לכרטיסים. אפשר לסנן לפי עיר.</p>'
          '<p>הרשימה מתעדכנת יחד עם לוח הפעילויות באתר.</p>')
open(f'{ROOT}/kids-shows-nahariya.html', 'w', encoding='utf-8').write(page(
    'kids-shows-nahariya',
    'הצגות ילדים בנהריה והגליל המערבי – לוח הצגות קרובות | צריך כפר שלם',
    'הצגות ילדים קרובות לגילאי 2–6 בנהריה, עכו, מעלות-תרשיחא, כפר ורדים והקריות: תאריכים, שעות, גילאים ומחירים.',
    'הצגות ילדים בנהריה והגליל המערבי', sintro, sbody, sfaq, sitems))
print('kids-shows-nahariya.html', len(shows2), 'shows')

# ---------- rainy day page ----------
PAGE_URL = f'{SITE}/rainy-day-nahariya'
rbody = '<h2>ג׳ימבורי ומשחקיות מקורות</h2><p>כל המקומות האלה מקורים, ורובם מתאימים גם לתינוקות. שעות ומחירים מעודכנים באתר:</p>'
by_city2 = {}
for g in gyms:
    by_city2.setdefault(g['city'], []).append(g)
for c in [c for c in order if c in by_city2]:
    rbody += f'<h3 class="hd">{html.escape(c)}</h3><div class="pcs">' + ''.join(card_html(g) for g in by_city2[c]) + '</div>'
soon = upcoming(is_show, TODAY, (datetime.date.today() + datetime.timedelta(days=21)).isoformat())
if soon:
    sb, _ = event_cards(soon, f'{SITE}/rainy-day-nahariya')
    rbody += '<h2>הצגות ילדים בשבועות הקרובים</h2><p>הצגה באולם היא בילוי מצוין ליום גשום. כל ההצגות נמצאות ב<a href="/kids-shows-nahariya">עמוד הצגות הילדים</a>.</p>' + sb
rbody += ('<h2>קטיף בחממות – גם כשיורד גשם</h2>'
          '<p><b>להתאהב בטבע, מצובה</b>: קטיף תות שדה בתוך חממות, ויש מתחמי ישיבה מקורים, אז הגשם לא מפריע. קצת בוץ, כדאי להגיע עם מגפיים.</p>'
          '<p>פתוח בשבתות 9:00–13:00 (בשיא העונה גם בשישי). 40 ₪ לאדם מגיל 3, עד גיל 3 בחינם. '
          'הרשמה מראש בלבד: רועי <a href="tel:+972525156139" dir="ltr">052-515-6139</a> · <a href="https://www.facebook.com/katif4u/">פייסבוק</a></p>')
rbody += ('<h2>מפגשים לאמהות ותינוקות</h2><p>רוב המפגשים לאמהות ותינוקות מתקיימים במתנ״סים, במרכזים לגיל הרך ובסטודיו. '
          'כל המפגשים לפי ימים נמצאים ב<a href="/baby-activities-nahariya">עמוד הפעילויות לתינוקות</a>, וכל מה שקורה היום ב<a href="/">לוח הפעילויות</a>.</p>')
gfree = [g['name'] for g in gyms if g['city'] == 'נהריה' and g['entry'] == 'חינם']
rfaq = [
    ("מה עושים עם תינוק ביום גשום בנהריה?", "אפשר ללכת לג׳ימבורי מקורה, להצטרף למפגש לאמהות ותינוקות במתנ״ס או במרכז לגיל הרך, או לשבת בבית קפה. כל האפשרויות מרוכזות בעמוד הזה ובלוח הפעילויות באתר."),
    ("מה עושים עם פעוט ביום גשום בבוקר?", ("מקומות מקורים שפתוחים בבוקר: " + ' '.join(f"{g['name'].replace(chr(39),'׳')} – " + ', '.join(f'{d} {h.split(chr(32)+chr(183)+chr(32))[0]}' for d, h in g['hrs'] if re.match(r'\s*(8|9|10|11):', h)) + '.' for g in morning) + " " if morning else "") + "בנוסף, כמעט כל בוקר יש מפגשים מקורים לאמהות ופעוטות במתנ״סים ובמרכזים לגיל הרך. מה שקורה היום מופיע בלוח הפעילויות באתר."),
    ("יש ג׳ימבורי בחינם בנהריה?", ("כן. " + ', '.join(gfree) + ".") if gfree else "את המחירים של כל ג׳ימבורי אפשר לראות בעמוד הג׳ימבורי באתר."),
    ("איפה יש משחקייה מקורה באזור נהריה?", "יש ג׳ימבורי במתנ״סים בנהריה, ומשחקיות גדולות יותר באזור, כמו רינו במעיליא ומיי בייבי בירכא. הפרטים בעמוד."),
    ("יש לאן לצאת עם ילדים בשבת גשומה?", "כן. בקטיף העצמי להתאהב בטבע ליד מצובה התות גדל בתוך חממות ויש מתחמי ישיבה מקורים, אז אפשר לקטוף גם כשיורד גשם. פתוח בשבתות 9:00–13:00, 40 ₪ לאדם מגיל 3, והרשמה מראש בלבד."),
    ("יש הצגות ילדים בחורף?", "כן. בחורף יש הצגות ילדים בהיכלי התרבות בנהריה, בעכו ובמעלות-תרשיחא. כל ההצגות לפי תאריכים נמצאות בעמוד הצגות הילדים באתר."),
]
rintro = ('<p>יורד גשם ואי אפשר לצאת לגן השעשועים? ריכזנו מקומות מקורים לפעוטות ולילדים עד גיל 6 בנהריה ובגליל המערבי: '
          'ג׳ימבורי ומשחקיות, קטיף תות בחממות לשבת גשומה, הצגות ילדים קרובות, ומפגשים לאמהות ותינוקות.</p>')
open(f'{ROOT}/rainy-day-nahariya.html', 'w', encoding='utf-8').write(page(
    'rainy-day-nahariya',
    'מה עושים עם ילדים ביום גשום בנהריה והגליל המערבי | צריך כפר שלם',
    'רעיונות ליום גשום עם תינוקות ופעוטות בנהריה והגליל המערבי: ג׳ימבורי ומשחקיות מקורות, הצגות ילדים ומפגשים לאמהות ותינוקות.',
    'מה עושים עם ילדים ביום גשום בנהריה', rintro, rbody, rfaq, [{"@type": "Thing", "name": g['name']} for g in gyms]))
print('rainy-day-nahariya.html', len(gyms), 'places')

# ---------- kids activities in Nahariya ----------
PAGE_URL = f'{SITE}/kids-activities-nahariya'
_wk_end = (datetime.date.today() + datetime.timedelta(days=7)).isoformat()
_nk = [e for e in upcoming(lambda n, dp: 'נהריה' in dp, TODAY, (datetime.date.today() + datetime.timedelta(days=75)).isoformat()) if e['amax'] >= 18 and not re.match(r'(לאבות|להורים)', e['age']) and not any(x in e['name'] for x in SCHOOL_AGE)]
_reg = {}
for e in _nk:
    k = (datetime.date.fromisoformat(e['date']).weekday(), e['name'])
    _reg[k] = _reg.get(k, 0) + 1
_short = lambda n: re.sub(r'\s*\([^)]*\)', '', re.split(r' – ', n)[0]).strip()
_isreg = lambda e: _reg[(datetime.date.fromisoformat(e['date']).weekday(), e['name'])] >= 3
_week = [e for e in _nk if e['date'] <= _wk_end]
_soon = [e for e in _nk if e['date'] > _wk_end and not _isreg(e)]
kwb, kwi = event_cards(_week, PAGE_URL)
ksb, ksi = event_cards(_soon, PAGE_URL)
kbody = ('<nav class="toc" aria-label="בעמוד"><a href="#week">השבוע</a><a href="#soon">בהמשך</a><a href="#regular">קבוע בכל שבוע</a><a href="#gym">ג׳ימבורי</a><a href="#weekend">סופ״ש</a></nav>'
         '<h2 id="week">מה יש השבוע לילדים בנהריה</h2>' + (kwb or '<p>השבוע אין פעילות מתוכננת. כדאי להציץ בהמשך העמוד.</p>'))
if ksb:
    kbody += '<h2 id="soon">הצגות ואירועים לילדים בנהריה בהמשך</h2>' + ksb
_rl = {}
for e in _nk:
    if _isreg(e):
        w = (datetime.date.fromisoformat(e['date']).weekday() + 1) % 7
        _rl.setdefault(w, {}).setdefault(e['name'], e)
kbody += '<h2 id="regular">פעילויות קבועות לילדים בנהריה לפי ימים</h2><ul class="klist">'
for w in sorted(_rl):
    kbody += f'<li><b>יום {DAYS[w]}:</b> ' + ' · '.join(f'{esc(_short(e["name"]))} (<bdi dir="ltr">{esc(e["time"])}</bdi>)' for e in sorted(_rl[w].values(), key=lambda e: _tm(e['time']))) + '</li>'
kbody += '</ul>'
_ng = [g for g in gyms if g['city'] == 'נהריה']
kbody += ('<h2 id="gym">ג׳ימבורי בנהריה</h2><ul class="klist">' + ''.join(f"<li><b>{esc(g['name'])}</b>, {esc(re.sub(r', נהריה$', '', g['addr']))}" + (f" · {esc(g['entry'])}" if g['entry'] else '') + '</li>' for g in _ng)
          + '</ul><p>שעות הפתיחה של כל מקום נמצאות ב<a href="/gimboree-nahariya">עמוד הג׳ימבורי</a>.</p>')
kbody += ('<h2 id="weekend">מה עושים עם ילדים בנהריה בשישי ובשבת</h2><p>הגן הבוטני־זואולוגי, הטיילת, קטיף, פינות חי ומקומות בחינם באזור: הכול ב<a href="/weekend-nahariya">עמוד הסופ״ש</a>. '
          'יורד גשם? יש <a href="/rainy-day-nahariya">רעיונות ליום גשום</a>.</p><style>.klist{padding-inline-start:20px;line-height:1.75}.klist li{margin:6px 0}</style>')
def _uniq(es):
    seen, out = set(), []
    for e in es:
        if e['name'] not in seen:
            seen.add(e['name']); out.append(e)
    return out
_kfree = sorted({e['name'] for e in _nk if price_sum(e['price']) == 'חינם'})
_kshow = [e for e in _nk if is_show(e['name'], e['place'])]
kfaq = [
    ("אילו פעילויות לילדים יש השבוע בנהריה?", ' '.join(f"{_short(e['name'])} ({hdate(e['date'])}, {e['time']})." for e in _uniq(sorted(_week, key=_isreg))[:6]) or "כרגע אין פעילויות מתוכננות השבוע."),
    ("אילו פעילויות לילדים יש בנהריה בחינם?", ("בלוח מופיעות עכשיו: " + ', '.join(_kfree[:6]) + ". " if _kfree else "") + "בכל הג׳ימבוריים של המתנ״סים בנהריה הכניסה חופשית."),
    ("אילו הצגות ילדים יש בקרוב בנהריה?", ' '.join(f"{_short(e['name']) if 'תיאטרונצ' not in e['name'] else e['name']} ({hdate(e['date'])}, {e['time']})." for e in _uniq(_kshow)[:5]) or "כרגע אין הצגות ילדים מתוכננות בנהריה."),
    ("לאילו גילאים מתאימות הפעילויות?", "העמוד מיועד לפעוטות ולילדים עד גיל 6, וליד כל פעילות מופיע הגיל המתאים. לתינוקות בשנה הראשונה יש עמוד נפרד, פעילויות לתינוקות בנהריה."),
    ("מה עושים עם ילדים בנהריה אחר הצהריים?", "הג׳ימבוריים של המתנ״סים פתוחים אחר הצהריים בכניסה חופשית, ויש הצגות ילדים בהיכל התרבות. בלוח הפעילויות באתר אפשר לסנן ולראות רק פעילויות אחר הצהריים."),
]
kintro = ('<p>כל הפעילויות לילדים ולפעוטות עד גיל 6 בנהריה, במקום אחד: מה יש השבוע, הצגות ואירועים בהמשך, פעילויות קבועות, ג׳ימבורי ורעיונות לסופ״ש. ליד כל פעילות מופיעים השעה, הגיל, המקום והמחיר.</p>'
          '<p>העמוד מתעדכן יחד עם <a href="/">לוח הפעילויות</a>. לתינוקות בשנה הראשונה: <a href="/baby-activities-nahariya">פעילויות לתינוקות בנהריה</a>.</p>')
open(f'{ROOT}/kids-activities-nahariya.html', 'w', encoding='utf-8').write(page(
    'kids-activities-nahariya',
    'פעילויות לילדים בנהריה השבוע – הצגות, סדנאות וג׳ימבורי | צריך כפר שלם',
    'פעילויות לילדים ולפעוטות עד גיל 6 בנהריה: מה יש השבוע, הצגות ילדים, סדנאות, פעילויות קבועות וג׳ימבורי, עם שעות, גילאים ומחירים.',
    'פעילויות לילדים בנהריה', kintro, kbody, kfaq, kwi + ksi))
print('kids-activities-nahariya.html', len(_week), 'this week,', len(_soon), 'later')

# keep the "last updated" line on the main page current
_idx = f'{ROOT}/index.html'
_s = open(_idx, encoding='utf-8').read()

# day sections: "none" + empty note only when the day really has no activity
def _norm(m):
    sec = m.group(0)
    has = '<article class="act"' in sec
    head = re.match(r'<section class="([^"]*)"', sec)
    cls = [c for c in head.group(1).split() if c != 'none']
    if not has:
        cls.append('none')
        if 'class="empty"' not in sec:
            sec = sec.replace('<div class="acts">', '<div class="acts">\n<div class="empty">אין פעילות מתוכננת</div>', 1)
    else:
        sec = re.sub(r'\n?<div class="empty">[^<]*</div>', '', sec)
    return sec.replace(head.group(0), '<section class="%s"' % ' '.join(cls), 1)
_s = re.sub(r'<section class="day[^"]*".*?</section>', _norm, _s, flags=re.S)
_today = datetime.date.today().strftime('%d/%m/%Y')
_s2 = re.sub(r'<p class="upd">עודכן לאחרונה: [^<]*</p>', f'<p class="upd">עודכן לאחרונה: {_today}</p>', _s, count=1)
# ---------- Event structured data for the next 7 days (homepage) ----------
_LOCS = ['מעלות-תרשיחא', 'כפר ורדים', 'קרית ביאליק', 'קרית מוצקין', 'קרית אתא', 'קרית ים', 'קריית ביאליק', 'קריית מוצקין', 'קריית אתא', 'קריית ים', 'גרנות הגליל', 'קיבוץ לוחמי הגטאות', 'לוחמי הגטאות', 'אבן מנחם', 'מושב בצת', 'בצת', 'מצובה', 'מעונה', 'גיתה', 'שלומי', 'עכו', 'נהריה', 'מעלות', 'כברי', 'עברון', 'שבי ציון', 'רגבה', 'אכזיב']
def _events_ld(src):
    t0 = datetime.date.today(); t1 = t0 + datetime.timedelta(days=7)
    out = []
    for m in re.finditer(r'<section class="day[^"]*" id="(d[\d-]+)" data-date="(\d{4}-\d{2}-\d{2})".*?</section>', src, re.S):
        d = m.group(2)
        if not (t0.isoformat() <= d <= t1.isoformat()):
            continue
        for attrs, inner in re.findall(r'<article class="act"([^>]*)>(.*?)</article>', m.group(0), re.S):
            if 'בוטל' in inner:
                continue
            nm = re.search(r'<span class="name">(.*?)</span>', inner)
            tm = re.search(r'שעה: <span dir="ltr">(\d{1,2}):(\d{2})(?:[–-](\d{1,2}):(\d{2}))?', inner)
            if not nm or not tm:
                continue
            pl = re.search(r'data-place="([^"]*)"', attrs)
            place = html.unescape(pl.group(1)) if pl else ''
            addr = re.search(r'מיקום: (.*?)(?: · מחיר|<br)', inner, re.S)
            addr = text(addr.group(1)) if addr else place
            city = next((c for c in _LOCS if c in place + ' ' + addr), '')
            city = {'מעלות': 'מעלות-תרשיחא', 'קיבוץ לוחמי הגטאות': 'לוחמי הגטאות', 'מושב בצת': 'בצת'}.get(city, city)
            ev = {"@type": "Event", "name": text(nm.group(1)),
                  "startDate": f"{d}T{int(tm.group(1)):02d}:{tm.group(2)}:00+02:00",
                  "eventStatus": "https://schema.org/EventScheduled",
                  "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode",
                  "location": {"@type": "Place", "name": place or addr,
                               "address": dict({"@type": "PostalAddress", "streetAddress": addr, "addressCountry": "IL"}, **({"addressLocality": city} if city else {}))},
                  "url": f"{SITE}/#{m.group(1)}"}
            if tm.group(3):
                ev["endDate"] = f"{d}T{int(tm.group(3)):02d}:{tm.group(4)}:00+02:00"
            pr = re.search(r'מחיר: (.*?)(?:<br|$)', inner, re.S)
            prt = text(pr.group(1)) if pr else ''
            num = re.search(r'(\d+)\s*₪', prt)
            link = re.search(r'הרשמה:.*?<a href="(https?://[^"]+)"', inner, re.S)
            if 'data-free="1"' in attrs or re.match(r'\s*(ללא עלות|חינם|כניסה חופשית)', prt):
                ev["isAccessibleForFree"] = True
                ev["offers"] = {"@type": "Offer", "price": "0", "priceCurrency": "ILS"}
            elif num:
                ev["offers"] = {"@type": "Offer", "price": num.group(1), "priceCurrency": "ILS"}
            if "offers" in ev:
                ev["offers"]["url"] = html.unescape(link.group(1)) if link else ev["url"]
                ev["offers"]["availability"] = "https://schema.org/InStock"
            parts = [text(x) for x in re.split(r'<br\s*/?>', inner)]
            body = [x for x in parts[1:] if x and not x.startswith(('מיקום:', 'הרשמה:'))]
            age = re.search(r'שעה:.*?·\s*([^·<]+)', inner)
            ev["description"] = (' '.join(body) or f"{ev['name']}{' – ' + text(age.group(1)) if age else ''}. {place or addr}")[:300]
            out.append(ev)
    return out
_evs = _events_ld(_s2)
_ld = '<script type="application/ld+json" id="evld">' + json.dumps({"@context": "https://schema.org", "@graph": _evs}, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/') + '</script>'
if 'id="evld"' in _s2:
    _s2 = re.sub(r'<script type="application/ld\+json" id="evld">.*?</script>', lambda m: _ld, _s2, count=1, flags=re.S)
else:
    _s2 = _s2.replace('</head>', _ld + '\n</head>', 1)
print('index.html events ld', len(_evs))
open(_idx, 'w', encoding='utf-8').write(_s2)
print('index.html updated date', _today)


# ---------- activities.txt: plain list for the scheduled check ----------
_lines = ['# כל הפעילויות באתר: תאריך | שעה | שם | מקום | קישור', '# נוצר אוטומטית מ-index.html']
for m in re.finditer(r'<section class="day[^"]*" id="d[\d-]+" data-date="(\d{4}-\d{2}-\d{2})".*?</section>', idx, re.S):
    for attrs, inner in re.findall(r'<article class="act"([^>]*)>(.*?)</article>', m.group(0), re.S):
        nm = re.search(r'<span class="name">(.*?)</span>', inner)
        tm = re.search(r'<span dir="ltr">(.*?)</span>', inner)
        pl = re.search(r'data-place="([^"]*)"', attrs)
        links = [html.unescape(u) for u in re.findall(r'href="(https?://[^"]+)"', inner)]
        _lines.append(' | '.join([m.group(1), text(tm.group(1)) if tm else '', text(nm.group(1)) if nm else '',
                                  html.unescape(pl.group(1)) if pl else '', ' '.join(links)]))
for view, nxt in [('v-play', 'v-cafes'), ('v-cafes', 'v-kfar')]:
    for c in cards_from(view, nxt):
        nm = re.search(r'c-name">(.*?)</div>', c)
        if nm:
            _lines.append(' | '.join(['מקום-קבוע', '', text(nm.group(1)), 'ג׳ימבורי' if view == 'v-play' else 'בית קפה', '']))
_body = sorted(l for l in _lines[2:] if l[:1].isdigit()) + [l for l in _lines[2:] if not l[:1].isdigit()]
open(f'{ROOT}/activities.txt', 'w', encoding='utf-8').write('\n'.join(_lines[:2] + _body) + '\n')
print('activities.txt', len(_lines) - 2, 'lines')


# ---------- weekend page (draft) ----------
def _card(name, kind, where, rows, hrs=None, link='', tel=''):
    r = ''.join(f'<div class="c-row"><b>{k}:</b> {v}</div>' for k, v in rows)
    if tel:
        r += f'<div class="c-row"><b>טלפון:</b> <a class="tel" href="tel:+972{tel.replace("-", "")[1:]}" dir="ltr">{tel}</a></div>'
    h = ''
    if hrs:
        h = '<div class="c-row"><b>שעות פתיחה:</b></div><table class="hrs">' + ''.join(f'<tr><td>{d}</td><td dir="ltr" style="text-align:right">{x}</td></tr>' for d, x in hrs) + '</table>'
    l = f'<div class="c-row"><b>קישור:</b> <a href="{link}">לאתר</a></div>' if link else ''
    return f'<article class="card"><div class="c-name">{name}</div><div class="c-kind">{kind}</div> <span class="where">{where}</span>{r}{h}{l}</article>'

_DL = {'א': 0, 'ב': 1, 'ג': 2, 'ד': 3, 'ה': 4, 'ו': 5, 'ש': 6}
def _days(lbl):
    lbl = lbl.replace('שבת', 'ש׳').replace('ראשון', 'א׳')
    out = set()
    for a, b in re.findall(r'([אבגדהוש])׳?\s*[–-]\s*([אבגדהוש])׳?', lbl):
        i = _DL[a]
        while True:
            out.add(i)
            if i == _DL[b]:
                break
            i = (i + 1) % 7
    for c in re.findall(r'([אבגדהוש])׳', lbl):
        out.add(_DL[c])
    return out

def _wk_flags(raw, always=''):
    if always:
        return always
    hrs = re.findall(r'<tr><td>(.*?)</td><td[^>]*>(.*?)</td></tr>', raw)
    f = s = False
    for d, x in hrs:
        if 'סגור' in x:
            continue
        ds = _days(text(d))
        f = f or 5 in ds
        s = s or 6 in ds
    return ('f' if f else '') + ('s' if s else '')

def _wk(raw, always=''):
    fl = _wk_flags(raw, always)
    h = place_card(raw)
    if '<tr><td>' not in raw:
        # open public space: no opening hours, never "closed"
        h = h.replace('<details class="pc pl st-unk"><summary><div class="ctm"><b>שעות</b></div>',
                      '<details class="pc st-open"><summary><div class="ctm"><b>פתוח</b><small>כל יום</small></div>', 1)
        h = h.replace('<div class="cmore">', '<div class="cmore"><p><span class="lbl">שעות:</span> שטח פתוח, אפשר להגיע בכל יום ובכל שעה. עדיף באור יום.</p>', 1)
    return h.replace('<details class="pc ', f'<details data-wk="{fl}" class="pc ', 1), fl

WK = {
 'animals': [
  (_card('הגן הבוטני־זואולוגי', 'פינת חי וגן', 'נהריה', [('כתובת', 'בן גאון 8, נהריה'), ('כניסה', '15 ₪ לתושבי נהריה, 25 ₪ לתושבי חוץ, מגיל שנתיים'), ('מה יש', 'למורים, סוריקטות, יען, ארנבונים חופשיים ותצוגת חיות לילה. מדשאות לפיקניק ובית קפה עם פריטים לילדים. נגיש לעגלות.')],
         [('ו׳', '09:00–14:00'), ('שבת', '09:00–16:00')], 'https://www.nahariya.muni.il/', '04-640-2338'), ''),
  (_card('חי פארק', 'גן חיות', 'קריית מוצקין', [('כניסה', '70 ₪ למבוגר, 65 ₪ לילד מגיל שנתיים. תושבי מוצקין: 30 ₪ / 25 ₪'), ('טוב לדעת', 'כניסה אחרונה שעה לפני הסגירה. עד 7.1 מתקיים בערבים פסטיבל האורות, במחירים אחרים. קופי הסנאי והלונה פארק פתוחים רק בשבתות. אין צורך לשריין מקום.')],
         [('ו׳', '09:00–15:30'), ('שבת', '09:00–16:00')], 'https://haypark.co.il/מחירון/', '04-874-7445'), ''),
  (_card('קטיף עצמי – להתאהב בטבע', 'קטיף ופינת חי', 'מצובה', [('כניסה', '40 ₪ לאדם מגיל 3, עד גיל 3 בחינם'), ('מה יש', 'פירות העונה: בחורף תות שדה, תפוזים וירקות עלים, בקיץ ליצ׳י. מדשאות, ערסלים, מתחם ילדים ופינת חי. התות בחממות, אז מתאים גם בגשם.'), ('הרשמה', 'מראש בלבד, נפתחת ביום שישי בבוקר')],
         [('שבת', '09:00–13:00')], 'https://www.facebook.com/katif4u/', '052-515-6139'), ''),
 ],
 'nature': [
  (_card('ראש הנקרה', 'רכבל ונקרות', 'ראש הנקרה', [('כניסה', '47 ₪ למבוגר, 39 ₪ לילד מגיל 3, עד גיל 3 בחינם'), ('מה יש', 'רכבל, מסלול הליכה בתוך הנקרות וסרטון. כניסה אחרונה ב־16:00.'), ('עגלה', 'לא עד הסוף: בנקרות יש מעברים צרים ומדרגות. כדאי מנשא.')],
         [('ו׳', 'עד 17:00'), ('שבת', 'עד 17:00')], 'https://www.rosh-hanikra.com/tq/entry/', '073-271-0100'), ''),
  (_card('גן לאומי אכזיב', 'חוף ומדשאות', 'אכזיב', [('כניסה', 'בחורף (נוב׳–פבר׳) חצי מחיר: 20 ₪ למבוגר, 12.5 ₪ לילד'), ('מה יש', 'מדשאות רחבות מול הים, בריכות סלע ושרידי העיר העתיקה. בשבת כדאי להגיע מוקדם, נכנסים לפי מקום פנוי.')],
         [('ו׳', '08:00–15:00'), ('שבת', '08:00–16:00')], 'https://www.parks.org.il/reserve-park/גן-לאומי-אכזיב-וחוף-אכזיב/'), ''),
  (_card('שמורת עין אפק', 'שביל ביצה ועופות מים', 'ליד קריית ביאליק', [('כניסה', '24 ₪ למבוגר, 10 ₪ לילד'), ('מה יש', 'שביל עץ מעל הביצה, עופות מים, ותצפית מראש טחנת הקמח. הכניסה נסגרת שעה לפני הסגירה.')],
         [('ו׳', '08:00–15:00'), ('שבת', '08:00–16:00')], 'https://www.parks.org.il/reserve-park/שמורת-טבע-עין-אפק/'), ''),
 ],
 'free': [
  (_card('הגנים הבהאיים בעכו', 'גנים', 'צפון עכו', [('כניסה', 'חינם'), ('מה יש', 'שביל ארוך בין ברושים ומדשאות מטופחות. מתאים לטיול שקט עם עגלה. לא צריך להזמין מראש.')],
         [('ו׳', '09:00–17:00'), ('שבת', '09:00–17:00')], 'https://ganbahai.org.il/visit-us-akko/'), ''),
  (_card('הגן הבוטני בעכו', 'גן ומתקני משחק', 'עכו', [('כתובת', 'אהוד מנור 1, עכו'), ('כניסה', 'חינם'), ('מה יש', 'מתקני משחקים וברזיית מים. סגור בימים גשומים.')],
         [('ו׳', 'סגור'), ('שבת', '09:00–20:00')]), ''),
  (_card('אגם מונפורט', 'אגם ומדשאות', 'ליד מעלות-תרשיחא', [('כניסה', 'חינם. האטרקציות (סירות פדלים, החלקה על קרח, קארטינג) בתשלום נפרד'), ('מה יש', 'אגם ומדשאות רחבות לפיקניק ולטיול עם עגלה.')],
         None, '', '04-957-4004'), 'fs'),
  (_card('יער חניתה', 'מסלול לעגלות', 'חניתה', [('כניסה', 'חינם'), ('מה יש', 'שביל מעגלי של כ־2 ק״מ, מתאים לעגלה, יוצא מחניתה תחתית.')]), 'fs'),
  (_card('שביל נחל נעמן', 'מסלול לעגלות', 'קריית ביאליק / כפר מסריק', [('כניסה', 'חינם'), ('מה יש', 'שביל סלול ומוצל של כ־1.3 ק״מ לכל כיוון, עם גשרים ופינות ישיבה. כניסה מקריית ביאליק או מכפר מסריק.')]), 'fs'),
  (_card('פארק הגלגיליות', 'פארק ומתקני משחק', 'נהריה', [('כתובת', 'הטיילת, ליד שפך הגעתון, נהריה'), ('כניסה', 'חינם'), ('מה יש', 'פינה עם מתקנים מוזיקליים, מתקני שעשועים, מקומות החלקה גם לקטנטנים, סקייטפארק ומדשאות לפיקניק.')]), 'fs'),
  (_card('פארק האתגרים', 'פארק ומתקני משחק', 'נהריה', [('כתובת', 'דרום הטיילת, נהריה'), ('כניסה', 'חינם'), ('מה יש', 'מתקני משחק ואתגר ומדשאות מול הים.')]), 'fs'),
  (_card('פארק הלב', 'גן שעשועים', 'נהריה', [('כתובת', 'טרומפלדור 9, נהריה'), ('כניסה', 'חינם'), ('מה יש', 'דשא סינתטי, מגלשות ומתקני טיפוס. שטח ישר ונוח.')]), 'fs'),
  (_card('פארק לכל גיל', 'גן שעשועים', 'נהריה', [('כתובת', 'דוד בן גאון 36, נהריה'), ('כניסה', 'חינם'), ('מה יש', 'גן שעשועים גדול מאוד ליד הים, עם מגלשות בכל הגדלים.'), ('טוב לדעת', 'כמעט אין צל, והשטח גדול, אז כדאי להישאר קרוב לקטנים.')],
         [('ו׳', '08:00–20:00'), ('שבת', '08:00–20:00')]), ''),
  (_card('פארק האומגה', 'פארק ומתקני משחק', 'מעלות-תרשיחא', [('כתובת', 'שכונת האורנים, מעלות'), ('כניסה', 'חינם'), ('מה יש', 'חורשה ירוקה על גבעה, עם מתקנים לכמה גילאים ופינות לפיקניק. למרות השם, אין בו אומגה.')]), 'fs'),
  (_card('הטיילת בנהריה', 'טיילת', 'נהריה', [('כניסה', 'חינם'), ('מה יש', 'טיילת לאורך הים, מתאימה לעגלה ולאופניים.')]), 'fs'),
 ],
 'far': [
  (_card('נחל השופט', 'נחל ומסלול לעגלות', 'פארק רמת מנשה', [('כניסה', 'חינם'), ('מה יש', 'נחל שזורם כל השנה. מחניון החרובים יוצא שביל של כ־700 מ׳ לעגלות, חלקו סלול וחלקו לוחות עץ, ויש פיקניק בצל האורנים. בחורף השביל הארוך חלקלק.'), ('מרחק', 'כשעה נסיעה מנהריה')]), 'fs'),
  (_card('יער הקופים', 'בעלי חיים', 'יודפת', [('כניסה', '70 ₪ במקום, 65 ₪ באתר. משלמים מגיל שנתיים'), ('טוב לדעת', 'המסלול לא סלול ולא מתאים לעגלה. אסור להכניס אוכל מבחוץ.')],
         [('ו׳', '09:00–14:00'), ('שבת', '09:00–15:00')], 'https://en.kofim.co.il/מחירון', '04-980-1265'), ''),
  (_card('כפר הארנבונים – חוות נגר', 'בעלי חיים', 'בית לחם הגלילית', [('כניסה', '60 ₪ לאדם מגיל שנה, כרטיסים באתר מראש'), ('טוב לדעת', 'זו לא פינת ליטוף, המגע לפי רצון החיות. מוצל ונגיש לעגלות. יש מתקני משחקים וג׳ימבורי.')],
         [('ו׳', '10:00–14:30'), ('שבת', '10:00–16:00')], 'https://www.neger.farm/tickets', '050-819-8688'), ''),
  (_card('קטופותי', 'קטיף עצמי והאכלת עיזים', 'בית לחם הגלילית', [('כניסה', '60 ₪ מגיל שנתיים, עד גיל שנתיים בחינם. כולל תה, קפה והאכלת עיזים'), ('מה יש', 'קטיף עצמי וטעימות של ירקות, פירות, תבלינים ופרחים לפי העונה. סוכה מוצלת עם ספסלים, ופיתה בטאבון ב־20 ₪.'), ('טוב לדעת', 'אין צורך להזמין מראש. כניסה אחרונה שעה וחצי לפני הסגירה. קרוב לכפר הארנבונים, אפשר לשלב.')],
         [('שבת', '09:00–14:00')], 'https://www.ktofoti.co.il/', '054-550-7480'), ''),
 ],
}

wk_sec = {}
wk_items = []
for k, lst in WK.items():
    out = ''
    for raw, al in lst:
        h, _ = _wk(raw, al)
        out += h
        wk_items.append({"@type": "Place", "name": text(re.search(r'c-name">(.*?)<', raw).group(1))})
    wk_sec[k] = '<div class="pcs">' + out + '</div>'

_cafes = ''
for c in cards_from('v-cafes', 'v-kfar') if 'id="v-kfar"' in idx else []:
    if 'הגן הבוטני' in c:
        continue
    h, fl = _wk(c)
    if any(n in c for n in ('>על הגבול<', '>קפה לימן<', '>מתחם עברונה<', '>קפה אחו<', '>קפה רוקא<', '>קפה חניתה<')):
        _cafes += h
_cafes += _wk(_card('המקום של יואב – הפיצות של שישי', 'פיצות בטבע', 'מצובה', [('כתובת', 'דרך החקלאות 6, קיבוץ מצובה (בווייז: המקום של יואב)'), ('מה יש', 'פיצות חמות במתחם כפרי פתוח עם פינות ישיבה בטבע. מתקיים גם בחורף, בלי צורך להזמין מקום.')],
         [('ו׳', '11:30–14:00')], 'https://www.yoavsplace.com/', '054-560-0114'))[0]
wk_sec['cafes'] = '<div class="pcs">' + _cafes + '</div>'

WK_CSS = ('<style>.wkf{display:flex;gap:8px;margin:14px 0 6px;position:sticky;top:0;background:var(--bg);padding:8px 0;z-index:2}'
          '.wkf button{flex:1;min-height:44px;border-radius:999px;border:1.5px solid var(--ink);background:none;color:var(--ink);font:inherit;font-weight:700;cursor:pointer}'
          '.wkf button[aria-pressed=true]{background:var(--ink);color:var(--prim-fg)}'
          '.wkday{display:none;font-size:.75rem;font-weight:700;color:var(--muted)}</style>')
WK_JS = ("<script>(function(){var bs=document.querySelectorAll('.wkf button');function f(v){bs.forEach(function(b){b.setAttribute('aria-pressed',b.dataset.v===v?'true':'false');});"
         "document.querySelectorAll('[data-wk]').forEach(function(c){c.hidden=v!=='all'&&c.dataset.wk.indexOf(v)<0;});"
         "document.querySelectorAll('.wksec').forEach(function(s){s.hidden=!s.querySelector('[data-wk]:not([hidden])');});}"
         "bs.forEach(function(b){b.addEventListener('click',function(){f(b.dataset.v);});});"
         "var d=new Date().getDay();f(d===5?'f':d===6?'s':'all');})();</script>")

wintro = ('<p>מחפשות מה לעשות עם הקטנים בשישי או בשבת? ריכזנו מקומות בנהריה, בגליל המערבי ובקריות שמתאימים לילדים עד גיל 6: '
          'פינות חי וקטיף, טבע וים, מקומות בחינם, ובתי קפה עם מקום לילדים. לכל מקום בדקנו שעות ומחיר עדכניים.</p>'
          '<div class="wkf" role="group" aria-label="סינון לפי יום"><button type="button" data-v="all" aria-pressed="true">הכל</button>'
          '<button type="button" data-v="f" aria-pressed="false">שישי</button><button type="button" data-v="s" aria-pressed="false">שבת</button></div>')
wbody = (f'<section class="wksec"><h2>בעלי חיים וקטיף</h2>{wk_sec["animals"]}</section>'
         f'<section class="wksec"><h2>טבע וים</h2>{wk_sec["nature"]}</section>'
         f'<section class="wksec"><h2>שווה את הנסיעה</h2><p>קצת יותר רחוק, אבל שווה יציאה של חצי יום.</p>{wk_sec["far"]}</section>'
         f'<section class="wksec"><h2>בחינם</h2><p>פארקים, גנים ומסלולים בלי תשלום. רובם מתאימים לעגלה.</p>{wk_sec["free"]}</section>'
         f'<section class="wksec"><h2>בתי קפה עם מקום לילדים</h2><p>בתי הקפה שהכי שווים עם ילדים בסופ״ש. כל בתי הקפה, עם שעות לכל השבוע, ב<a href="/cafes-nahariya">עמוד בתי הקפה</a>.</p>{wk_sec["cafes"]}</section>'
         '<h2>ואם יורד גשם?</h2><p>בקטיף של להתאהב בטבע התות גדל בחממות, אז אפשר לקטוף גם בגשם. עוד רעיונות מקורים ב<a href="/rainy-day-nahariya">עמוד היום הגשום</a>, '
         'ומה שקורה בסופ״ש הקרוב ב<a href="/">לוח הפעילויות</a>.</p>' + WK_JS)
wfaq = [
    ("מה עושים עם ילדים בשבת בנהריה והגליל המערבי?", "אפשר לבקר בגן הבוטני־זואולוגי בנהריה, לקטוף תות בלהתאהב בטבע ליד מצובה, לרדת ברכבל בראש הנקרה, או לטייל בחינם בגנים הבהאיים בעכו, באגם מונפורט או ביער חניתה. כל המקומות, עם שעות ומחירים, מרוכזים בעמוד הזה."),
    ("איפה יש פינת חי פתוחה בשבת באזור נהריה?", "הגן הבוטני־זואולוגי בנהריה פתוח בשבת 9:00–16:00, ויש פינת חי גם בקטיף של להתאהב בטבע ליד מצובה. קצת יותר רחוק: חי פארק בקריית מוצקין, יער הקופים ביודפת וכפר הארנבונים בבית לחם הגלילית."),
    ("מה אפשר לעשות בסופ״ש בחינם עם ילדים בגליל המערבי?", "הגנים הבהאיים בעכו, אגם מונפורט, יער חניתה, הטיילת, פארק הגלגיליות, פארק האתגרים, פארק הלב ופארק לכל גיל בנהריה, פארק האומגה במעלות, שביל נחל נעמן, ובשבת גם הגן הבוטני בעכו. כולם בחינם, ורובם מתאימים לעגלה."),
    ("איפה יש קטיף עצמי בגליל המערבי?", "בלהתאהב בטבע ליד מצובה, פתוח בשבתות 9:00–13:00. בחורף יש תות שדה, תפוזים וירקות עלים, ובקיץ ליצ׳י. 40 ₪ לאדם מגיל 3, והרשמה מראש."),
    ("איזה בתי קפה פתוחים בשבת עם ילדים ליד נהריה?", "מתחם עברונה בעברון, עם משחקייה ופעילויות לילדים, קפה אחו בכליל, עם ישיבה מוצלת בין עצי זית, קפה רוקא בעין המפרץ, בין עצים ומדשאות, וקפה חניתה, שאפשר לשלב עם טיול עגלה ביער חניתה. בשישי שווים גם קפה לימן, על הגבול בשתולה והפיצות של שישי במקום של יואב במצובה. כל בתי הקפה בעמוד בתי הקפה."),
]
open(f'{ROOT}/weekend-nahariya.html', 'w', encoding='utf-8').write(page(
    'weekend-nahariya',
    'מה עושים עם ילדים בסופ״ש בנהריה והגליל המערבי | צריך כפר שלם',
    'רעיונות לשישי ושבת עם תינוקות וילדים עד גיל 6 בנהריה, בגליל המערבי ובקריות: פינות חי, קטיף, טבע, מקומות בחינם ובתי קפה פתוחים בשבת, עם שעות ומחירים.',
    'מה עושים עם ילדים בסופ״ש', wintro, wbody, wfaq, wk_items).replace('</head>', WK_CSS + '</head>'))
print('weekend-nahariya.html', len(wk_items), 'places')

# ---------- sitemap.xml: lastmod only when a page really changed; Hanukkah page only in season ----------
import hashlib
_HANUKKAH = [('2026-12-04', '2026-12-12'), ('2027-12-24', '2028-01-01'), ('2028-12-12', '2028-12-20'), ('2029-12-01', '2029-12-09')]
def _in_season(today):
    for a, b in _HANUKKAH:
        a = datetime.date.fromisoformat(a) - datetime.timedelta(days=45)
        b = datetime.date.fromisoformat(b) + datetime.timedelta(days=1)
        if a <= today <= b:
            return True
    return False
_pages = [('', 'index.html'), ('about', 'about.html'), ('legal', 'legal.html'), ('gimboree-nahariya', 'gimboree-nahariya.html'),
          ('cafes-nahariya', 'cafes-nahariya.html'), ('baby-activities-nahariya', 'baby-activities-nahariya.html'),
          ('kids-activities-nahariya', 'kids-activities-nahariya.html'), ('kids-shows-nahariya', 'kids-shows-nahariya.html'), ('rainy-day-nahariya', 'rainy-day-nahariya.html'), ('weekend-nahariya', 'weekend-nahariya.html'),
          ('hanukkah-nahariya', 'hanukkah-nahariya.html')]
_stf = f'{ROOT}/tools/sitemap_state.json'
try:
    _st = json.load(open(_stf, encoding='utf-8'))
except Exception:
    _st = {}
_td = datetime.date.today()
_urls = []
for slug, fn in _pages:
    if slug == 'hanukkah-nahariya' and not _in_season(_td):
        continue
    body = open(f'{ROOT}/{fn}', encoding='utf-8').read()
    body = re.sub(r'עודכן לאחרונה: [^<]*', '', body)
    h = hashlib.sha256(body.encode()).hexdigest()[:16]
    prev = _st.get(slug, {})
    if prev.get('h') != h:
        prev = {'h': h, 'd': _td.isoformat()}
    _st[slug] = prev
    _urls.append(f'<url><loc>{SITE}/{slug}</loc><lastmod>{prev["d"]}</lastmod></url>')
json.dump(_st, open(_stf, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
open(f'{ROOT}/sitemap.xml', 'w', encoding='utf-8').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join(_urls) + '</urlset>\n')
print('sitemap.xml', len(_urls), 'urls')
