"""Builds one page per IPO: ipo/<name>/index.html, plus ipo/pages.json and sitemap.xml.
Run: python3 build.py            (reads the live IPO data)
     python3 build.py ipo.json   (reads a local copy)
What the exchange does not publish goes in companies.json, by page name: web, logo (a file in logos/, "dark": true for a white one),
about, value_cr, registrar, lead, rhp, face, maker (market maker), ratios_text and anchor_doc_text (lists of
plain lines), and quota rows [group, note, shares] with quota_src (or quota_note to replace the whole footnote)."""
import os, datetime as dt
import hashlib
import html
import http.client
import json
import math
import re
import shutil
import subprocess
import tempfile
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).parent
SRC = "https://raw.githubusercontent.com/marketmiint/marketmiint.github.io/ipo/ipo.json"
SITE = "https://ipovise.in"
BANNED = ("verdict", "sealed")          # the site shows no opinion on any IPO, whatever the data carries
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
HOME = (ROOT / "index.html").read_text()
FOOTER = re.search(r'<footer class="site">.*?</footer>', HOME).group(0)
INFO = ("about", "how-to-apply", "disclaimer", "privacy", "terms", "contact")

EXTRA = """
h1{margin-top:20px}.tags{display:flex;gap:8px;flex-wrap:wrap;margin:8px 0 14px}.tags b{font-size:13px;padding:3px 10px;border-radius:99px;border:1px solid #444;color:#fff}.tags b.live{color:#3ddc84;border-color:#3ddc84}
html{scroll-behavior:smooth}.c{scroll-margin-top:12px;padding:18px}.c h2{color:var(--ink)}
.kv{display:block}.kv dt,.kv dd{margin:0;padding:0;border:0}.kv>div{display:flex;justify-content:space-between;gap:12px;padding:9px 0;border-top:1px solid var(--line)}.kv dt{color:var(--mute);min-width:0}.kv dt small{display:block;font-size:12px}.kv dd{font-weight:600;text-align:right;min-width:0;overflow-wrap:anywhere}.kv dd small{display:block;font-weight:400;color:var(--mute);font-size:12px}
.tl{list-style:none;display:grid;grid-template-columns:repeat(4,1fr)}.tl li{border-top:4px solid #333;padding:10px 4px 0 0;min-width:0}.tl li.done{border-color:#3ddc84}.tl span,.tl small{display:block;color:#a0a2a8;font-size:12px}.tl b{font:600 16px var(--mono)}
.bars>div{display:grid;grid-template-columns:1fr 64px;gap:2px 10px;margin-bottom:12px}.bars span{grid-column:1/-1;font-size:13px;color:var(--mute)}.bars i{position:relative;height:12px;align-self:center;background:var(--soft);border-radius:6px}.bars u{position:absolute;inset:0 auto 0 0;background:var(--accent);border-radius:6px}.bars em{position:absolute;top:-3px;bottom:-3px;width:2px;background:var(--ink)}.bars b{font:600 14px var(--mono);text-align:right}.bars .sm{padding-left:16px;opacity:.75}
.strip{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:10px;margin-bottom:14px}.strip div{background:var(--paper);border:1px solid var(--line);border-radius:12px;padding:12px 14px;min-width:0}.strip span{display:block;font-size:12px;color:var(--mute)}.strip b{font:600 19px var(--mono)}
.one{display:grid;grid-template-columns:minmax(0,1fr);gap:14px}
.now{background:#141517;color:#fff;border-radius:18px;padding:24px;margin-top:18px}.now h1{margin:0 0 4px}.now .big1{font:600 34px/1.2 var(--mono);color:#3ddc84}.now .tl{margin-top:20px}.now .dash{color:#a0a2a8}
:root[data-theme=dark] .now{background:#1d1f23}
.co{display:flex;gap:14px;align-items:center;flex-wrap:wrap}.co>div{min-width:0}.co a{color:inherit;opacity:.85;font-size:14px;overflow-wrap:anywhere}
.send{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-top:18px;font-size:13px;color:#a0a2a8}.send a{color:#fff;text-decoration:none;border:1px solid #555;border-radius:99px;padding:9px 16px;font-size:14px}.send a:hover{border-color:#3ddc84}
.intro{font-size:17px;margin:18px 0 0;max-width:720px}.tg{display:inline-block;margin:14px 0 0;background:#1c7fb5;color:#fff;border-radius:8px;padding:12px 18px;font-weight:600;font-size:15px;text-decoration:none}.tg:hover{background:#17699a}.toc{display:flex;flex-wrap:wrap;gap:8px;margin:14px 0}.toc a{border:1px solid var(--line);background:var(--paper);border-radius:99px;padding:6px 14px;text-decoration:none;font-size:14px}
.money{text-align:center;padding:26px 18px}.money .amt{font:600 clamp(32px,11vw,46px)/1.15 var(--mono)}.step{display:flex;gap:14px;justify-content:center;align-items:center;margin:14px 0}.step button{width:48px;height:48px;font-size:22px}.step input{width:70px;height:48px;text-align:center;font:600 20px var(--mono);border:1px solid var(--line);border-radius:8px;background:var(--paper);color:var(--ink)}
.nums .kv dd{white-space:nowrap;flex:none}.calc label{display:block;font-size:13px;color:var(--mute);margin-bottom:6px}.calc select{width:100%;max-width:420px;height:48px;font-size:16px;border:1px solid var(--line);border-radius:8px;background:var(--paper);color:var(--ink);padding:0 10px}.calc .err{color:#c0392b;font-weight:600;min-height:1.4em}:root[data-theme=dark] .calc .err{color:#ff8a7a}
.scroll{overflow-x:auto}table.quota{display:table!important;width:100%;margin:0;border-collapse:collapse;border-spacing:0;font-size:14px}table.quota thead{display:table-header-group!important}table.quota tbody{display:table-row-group!important}table.quota tr{display:table-row!important;background:none;border:0;margin:0;padding:0}table.quota th,table.quota td{display:table-cell!important;width:auto;margin:0;padding:8px 4px;background:none!important;border-radius:0;border-bottom:1px solid #8883;text-align:right;vertical-align:top;font-family:var(--body);font-size:inherit}table.quota th:first-child{text-align:left}table.quota small{display:block;font-weight:400;opacity:.65}table.quota thead th{font-size:12px;opacity:.65}table.quota .sm th{padding-left:16px;font-weight:400}table.quota .sm td{opacity:.7}table.quota .tot *{font-weight:700}table.quota td{white-space:nowrap}table.quota td::before{content:none!important}@media(max-width:480px){table.quota{font-size:12px}}
.more{margin-top:14px}.more ul{list-style:none;display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:0 18px}.more li{border-top:1px solid var(--line);padding:10px 0;min-width:0}.more li a{font-weight:600;overflow-wrap:anywhere}.more li small{display:block;color:var(--mute);font-size:12px}.more p{margin-top:12px}.more p a{text-decoration:underline}.asof a{text-decoration:underline}
#c p{margin:0 0 12px}#c a,#a a{text-decoration:underline}#f details{border-top:1px solid #8883;padding:10px 0}#f summary{cursor:pointer;font-weight:600}#f p{margin:8px 0 0}.asof{margin-top:24px}
.al .go,.al a.go{display:inline-block;background:var(--accent);color:var(--on);border-radius:8px;padding:12px 20px;font-weight:600;text-decoration:none;white-space:nowrap}.al a.go.sm{padding:9px 14px;font-size:14px}.al ol{margin:10px 0;padding-left:20px}section.al p,.al .pan p{margin:8px 0 0}section.al p:has(>.go),.al .pan p:has(>.go){margin:16px 0}.al .pan a,.c p a:not(.go){text-decoration:underline}
.cal{--co:#0b6b45;--cob:#dcefe4;--cc:#b4372d;--ccb:#f8e1de;--ca:#8a5600;--cab:#f8ecd2;--cl:#2b5ea8;--clb:#e0e9f7}:root[data-theme=dark] .cal{--co:#7fd6a8;--cob:#16301f;--cc:#ff8a80;--ccb:#3a1c19;--ca:#ffc857;--cab:#33280f;--cl:#8fb6f5;--clb:#172540}
.cal-bar{display:flex;flex-wrap:wrap;gap:10px 20px;justify-content:space-between;margin:14px 0}.cal-g{display:flex;gap:6px;flex-wrap:wrap}.cal-bar[hidden],.cal-side[hidden]{display:none}.cal-two{display:grid;grid-template-columns:300px minmax(0,1fr);gap:18px;align-items:start}
.cal-box{background:var(--paper);border:1px solid var(--line);border-radius:10px}.cal-mh{display:flex;justify-content:space-between;align-items:center;padding:8px 10px}.cal-mc{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:3px;padding:0 10px 10px;text-align:center}.cal-mc b{font-size:11px;color:var(--mute)}
.cal-mc button{border:0;padding:0;min-height:42px;background:none;font:600 13px var(--mono)}.cal-mc .wk{background:var(--soft)}.cal-mc .sel{background:var(--ink);color:var(--paper)}.cal-mc .td{box-shadow:inset 0 0 0 2px var(--accent)}.cal-dots{display:flex;gap:2px;justify-content:center;height:6px;margin-top:2px}.cal-dots i{width:6px;height:6px;border-radius:3px}
.cal-day{display:flex;gap:16px;padding:12px 16px;margin-bottom:10px;scroll-margin-top:12px}.cal-day.sel{border:2px solid var(--ink)}.cal-day.past{opacity:.65}.cal-dt{flex:0 0 58px;text-align:center;font-size:12px;color:var(--mute)}.cal-dt b{display:block;font:600 28px var(--mono);color:var(--ink)}.cal-body{flex:1;min-width:0}
.cal-sec{display:grid;grid-template-columns:96px minmax(0,1fr);gap:8px;padding:5px 0}.cal-sec+.cal-sec{border-top:1px solid var(--line)}.cal-t{justify-self:start;align-self:start;border-radius:5px;padding:2px 8px;font-size:12px;font-weight:700;white-space:nowrap}
.cal-list{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(230px,100%),1fr));gap:4px 10px}.cal-ipo{display:block;text-decoration:none;border:1px solid var(--line);border-radius:7px;padding:4px 10px;font-weight:600;font-size:13.5px;overflow-wrap:anywhere}.cal-ipo:hover{border-color:var(--accent)}.cal-ipo small{display:block;font-weight:500;font-size:12px;color:var(--mute)}
.cal-scroll{overflow-x:auto}.cal-row{display:grid;grid-template-columns:200px repeat(10,minmax(46px,1fr));min-width:660px;border-bottom:1px solid var(--line);font-size:13px}.cal-row>div{display:flex;align-items:center;justify-content:center;min-height:36px;text-align:center}.cal-row>div:first-child{justify-content:flex-start;flex-wrap:wrap;gap:0 5px;padding:3px 8px 3px 12px;text-align:left;position:sticky;left:0;background:var(--paper);z-index:1}.cal-row a{font-weight:600;text-decoration:none}.cal-row small{color:var(--mute)}.cal-row>.tx{background:var(--cob)}.cal-hd{font-size:12px;color:var(--mute);font-weight:600}
.cal-row .cal-t{align-self:center}.cal-ap{align-self:center;width:100%;height:20px;background:#0b6b45;color:#fff;font-weight:700;font-size:11px;line-height:20px}.cal-ap.s{border-radius:10px 0 0 10px}.cal-ap.e{background:#b4372d;border-radius:0 10px 10px 0}#mb{display:none;margin-bottom:10px}
@media(max-width:860px){.cal-two{grid-template-columns:minmax(0,1fr);gap:10px}#mb{display:inline-block}.cal-side:not(.open) .cal-box,.cal-side:not(.open) .cal-hint{display:none}.cal-day{gap:8px;padding:10px}.cal-dt{flex-basis:40px}.cal-dt b{font-size:20px}.cal-sec{grid-template-columns:minmax(0,1fr)}.cal-row{grid-template-columns:128px repeat(10,46px);min-width:588px}}
main.al h2{font-size:16px;margin:22px 0 8px}input#q{width:100%;max-width:420px;box-sizing:border-box;height:48px;margin-top:14px;padding:0 12px;font:inherit;font-size:16px;color:var(--ink);background:var(--paper);border:1px solid var(--line);border-radius:8px}input#q[hidden]{display:none}.al-list.c{padding:2px 14px}.al-list details{border-top:1px solid var(--line)}.al-list details:first-child{border:0}.al-list details[hidden]{display:none}.al-list summary{display:flex;align-items:center;gap:12px;padding:12px 0;cursor:pointer;list-style:none}.al-list summary::-webkit-details-marker{display:none}.dbox{width:40px;flex:none;text-align:center;font-size:12px;color:var(--mute)}.dbox b{display:block;font:600 22px var(--mono);color:var(--accent)}.nm{flex:1;min-width:0;overflow-wrap:anywhere}.nm small{display:block;font-size:12px;color:var(--mute)}.nm .tap{text-decoration:underline}.al-list details[open] .tap{visibility:hidden}.pan{padding:0 0 14px 52px;font-size:14px}
"""

JS = """const $=i=>document.getElementById(i),B=document.body.dataset;
const ist=()=>new Date().toLocaleDateString('en-CA',{timeZone:'Asia/Kolkata'}),today=ist();
const roll=()=>{if(ist()!==today&&!/INPUT|SELECT/.test(document.activeElement.tagName))location.reload()};
setInterval(roll,6e4);addEventListener('visibilitychange',roll);
const gap=d=>Math.round((Date.parse(d)-Date.parse(today))/864e5),days=n=>n===1?'1 day':n+' days';
const long=d=>new Date(d+'T12:00:00').toLocaleDateString('en-IN',{weekday:'long',day:'numeric',month:'long'});
function now(){const o=B.open,c=B.close,a=B.allot,l=B.list;let st='Closed',t,big,d='';
 if(today<o){st='Upcoming';t='Applications open in';big=days(gap(o));d=long(o)}
 else if(today<=c){st='Open';t='Applications close';big=gap(c)?'in '+days(gap(c)):'today';d=long(c)}
 else if(a&&today<=a){t='Allotment';big=gap(a)?'in '+days(gap(a)):'today';d=long(a)}
 else if(l&&(today<l||(today===l&&!B.gain))){t='Listing';big=gap(l)?'in '+days(gap(l)):'today';d=long(l)}
 else if(l){st='Listed';t='Listing result';big=B.gain?(+B.gain>0?'+':'')+B.gain+'%':'Listed';d=B.gain?'Against the issue price, on '+long(l):'Listed on '+long(l)}
 else{t='Applications';big='Closed';d='Listing date is not announced yet'}
 $('st').textContent=st;$('st').className=st==='Open'?'live':'';$('when').textContent=t;$('big').textContent=big;$('date').textContent=d;
 document.querySelectorAll('.tl li[data-d]').forEach(li=>li.classList.toggle('done',li.dataset.d<=today))}
if(B.open)now();
const one=+B.one,lot=+B.lot,min=+B.min,sme=B.sme==='1',big=+B.big;
if($('n')){const set=v=>{const n=Math.min(500,Math.max(min,Math.floor(+v)||min));$('n').value=n;$('amt').textContent='\\u20b9'+(n*one).toLocaleString('en-IN');
 $('info').textContent=n+(n>1?' lots, ':' lot, ')+(n*lot).toLocaleString('en-IN')+' shares'+(B.trust==='1'?'':', '+((n*one<=200000&&!sme)||(sme&&n===min)?'Retail':n<big?'Small HNI':'Big HNI'))};
 $('less').onclick=()=>set(+$('n').value-1);$('more').onclick=()=>set(+$('n').value+1);$('n').onchange=e=>set(e.target.value)}
addEventListener('click',e=>{const tip=e.target.closest('[data-tip]'),m=e.target.closest('[data-mode]');document.querySelector('.tip')?.remove();
 if(tip){const p=document.createElement('p');p.className='tip';p.setAttribute('role','status');p.textContent=tip.dataset.tip;document.body.append(p)}
 if(m){document.documentElement.dataset.theme=m.dataset.mode;try{localStorage.setItem('ipowise.theme',m.dataset.mode)}catch(x){}mode()}});
addEventListener('keydown',e=>{if(e.key==='Escape')document.querySelector('.tip')?.remove()});
function mode(){document.querySelectorAll('[data-mode]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.mode===document.documentElement.dataset.theme))}
mode();
"""

THEME = """<script>let T;try{T=localStorage.getItem('ipowise.theme')}catch(e){}
document.documentElement.dataset.theme=T||(matchMedia('(prefers-color-scheme:dark)').matches?'dark':'light')</script>"""


HELP = "https://t.me/marketmiint?direct"
JOIN = '<a class="tg" href="/telegram/" target="_blank" rel="noopener">Get IPO alerts on Telegram</a>'


def esc(s):
    return html.escape(str(s), quote=True)


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def url(u):
    return u if isinstance(u, str) and u.startswith("https://") else None


def inr(n):
    """1234567 -> 12,34,567"""
    s = str(int(round(n)))
    head, tail = s[:-3], s[-3:]
    head = re.sub(r"(\d)(?=(\d\d)+$)", r"\1,", head)
    return (head + "," if head else "") + tail


def cr(n):
    v = n / 1e7
    return "₹" + (inr(v) if v >= 100 else f"{v:.2f}".rstrip("0").rstrip(".")) + " cr"


def money(n):
    return "₹" + (inr(n) if n == int(n) else f"{n:,.2f}")


def dash(why):
    return f'<button class="dash" data-tip="{esc(why)}" title="{esc(why)}" aria-label="{esc(why)}">–</button>'


def day(d, fmt="%-d %b"):
    return dt.date.fromisoformat(d).strftime(fmt)


def kv(rows):
    return '<dl class="kv">' + "".join(f"<div><dt>{a}</dt><dd>{b}</dd></div>" for a, b in rows) + "</dl>"


def link(u, text):
    return f'<a href="{esc(u)}" target="_blank" rel="noopener">{text}</a>'


LOGOS = {}   # page folder -> [logo file, 1 if the logo is white]; a company without one gets its first letter


def mark(slug, name, size=""):
    """The company's logo box, or a letter tile"""
    path, dark = LOGOS.get(slug, ("", 0))
    letter = esc(name.strip()[:1].upper())
    plain = f"lg no{size}"
    if not path:
        return f'<span class="{plain}" aria-hidden="true">{letter}</span>'
    return (f'<span class="lg{" dk" if dark else ""}{size}" aria-hidden="true"><img src="{esc(path)}" alt="" loading="lazy" '
            f"""onerror="this.parentNode.className='{plain}';this.parentNode.textContent='{letter}'"></span>""")


def short(name):
    return re.sub(r"\s+(Private\s+)?(Limited|Ltd\.?)$", "", name.strip(), flags=re.I)


def now_box(rows, today):
    """A dated summary: what is open, and what opens, gets allotted and lists next. Every line names its date."""
    rows = sorted(rows, key=lambda r: (r["open"], r["name"]))
    full = lambda d: day(d, "%-d %B")
    def names(rs):
        out = [f'<a href="/ipo/{r["slug"]}/">{esc(r["name"])}</a>' for r in rs]
        return out[0] if len(out) == 1 else ", ".join(out[:-1]) + " and " + out[-1]
    lines = []
    opened = [r for r in rows if r["open"] <= today <= r["close"]]
    for d in sorted({r["close"] for r in opened}):
        lines.append((f"Open, closing {full(d)}", names([r for r in opened if r["close"] == d])))
    for key, label, none in (("open", "Opening", "No new dates announced yet"), ("allot", "Allotment due", None), ("list", "Listing", None)):
        due = [r for r in rows if r.get(key) and (r[key] > today if key == "open" else r[key] >= today)]
        if due:
            d = min(r[key] for r in due)
            lines.append((f"{label} {full(d)}", names([r for r in due if r[key] == d])))
        elif none:
            lines.append((f"{label} next", none))
    return (f'<section class="tsum" id="sum"><h2>As of {day(today, "%-d %B %Y")}</h2><ul>'
            + "".join(f"<li><b>{k}:</b> {v}</li>" for k, v in lines) + "</ul></section>")


def home_list(kept):
    """A plain list of every IPO inside the home page, for search engines and for before the script runs. No verdicts."""
    rows = sorted(kept.values(), key=lambda r: (r["open"], r["close"]), reverse=True)
    items = "".join(f'<li><a href="/ipo/{r["slug"]}/">{esc(r["name"])} IPO</a><small>{"SME" if r.get("sme") else "Mainboard"}, '
                    f'opens {day(r["open"], "%-d %b %Y")}, closes {day(r["close"], "%-d %b %Y")}</small></li>' for r in rows)
    return ('<h1 class="hh">IPO list India<span>: mainboard and SME IPO dates, price and lot size</span></h1>'
            f'<p class="small" id="load"></p>{now_box(kept.values(), dt.datetime.now(IST).date().isoformat())}<ul class="plain">{items}</ul>')


def page_title(name):
    """The longest wording that stays within about 60 characters"""
    n = short(name)
    for end in (" IPO: dates, price, lot size | ipovise", " IPO: price, dates | ipovise", " IPO | ipovise"):
        if len(n + end) <= 60:
            break
    return n + end


def crumbs(name, here):
    data = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{SITE}/"},
        {"@type": "ListItem", "position": 2, "name": f"{short(name)} IPO", "item": here}]}
    return '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False).replace("<", "\\u003c") + "</script>"


def ld(data):
    return '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False).replace("<", "\\u003c") + "</script>"


def stamp_time(at):
    return dt.datetime.fromisoformat(at).strftime("%-d %B %Y, %-I:%M %p")


def lot_plan(r):
    """(cost of one lot, smallest lots, most retail lots, first big-HNI lots) or None"""
    if not (r.get("price") and r.get("lot")):
        return None
    one = r["price"] * r["lot"]
    retail = max(1, int(200000 // one))
    big = int(1000000 // one) + 1
    low = max(2, int(200000 // one) + 1) if r.get("sme") else 1     # SME: at least 2 lots and above ₹2 lakh
    return one, low, retail, max(big, low + 1)


def trust(r):
    return bool(re.search(r"\b(InvIT|REIT)\b", r["name"], re.I))


def share(x):
    return "under 1%" if x < 0.01 else f"{x * 100:.0f}%"


def quota(r):
    offers, price = r.get("offers"), r.get("price")
    if not offers or not price:
        return None
    text = r.get("size_text") or ""
    m = re.search(r"anchor(?:\s+investor)?(?:\s+(?:allocation|reservation))?\s+portion\s+(?:of\s+)?([\d,]{5,})", text, re.I)
    anchor = float(m.group(1).replace(",", "")) if m else 0
    net = sum(n for _, _, n in offers)
    factor, scaled = 1.0, False
    if re.search(r"\bRs\.?|₹", text) and r.get("size"):          # issue fixed in rupees: share counts follow the final price
        f = (r["size"] * 1e7 / price - anchor) / net
        if 0.85 <= f <= 1.02:
            factor, scaled = f, True
    total = anchor + net * factor
    split = r.get("split") or {}
    rows = []
    fund = trust(r)
    if anchor:
        rows.append(("", "Anchor investors", "Big funds, filled before opening", anchor, True))
    for sr, name, n in offers:
        label, note = {"1": ("QIB", "Without anchor" if anchor else ""),
                       "2": ("NII", "Above ₹2 lakh"),
                       "3": ("Retail", "Up to ₹2 lakh")}.get(sr, (None, ""))
        if fund and sr == "2":
            label, note = "Other investors", ""
        if not label:
            label = "Employees" if "mployee" in name else "Shareholders" if "hareholder" in name else name
        rows.append(("", label, note, n * factor, True))
        if sr == "2":
            for k, lab in (("big", "NII, above ₹10 lakh"), ("small", "NII, ₹2 to 10 lakh")):
                if k in split:
                    rows.append(("sm", lab, "Part of NII", split[k][0] * factor, False))
    body = "".join(f'<tr class="{c}"><th scope="row">{esc(lab)}<small>{esc(note)}</small></th><td>{share(q / total) if pct else ""}</td><td>{inr(q)}</td><td>{cr(q * price)}</td></tr>'
                   for c, lab, note, q, pct in rows)
    body += f'<tr class="tot"><th scope="row">Total</th><td>100%</td><td>{inr(total)}</td><td>{cr(total * price)}</td></tr>'
    foot = [f"Value counted at {money(price)}." if scaled else f"Share counts as published by the exchange; value counted at {money(price)}."]
    if not anchor:
        foot.append("Anchor investors are not included because the exchange does not state their share.")
    if not any(sr not in ("1", "2", "3") for sr, _, _ in offers):
        foot.append("No separate quota for employees or existing shareholders is listed.")
    return ('<div class="scroll"><table class="quota"><thead><tr><th>Group</th><th>Share</th><th>Shares offered</th><th>Value</th></tr></thead><tbody>'
            + body + f'</tbody></table></div><p class="stamp">{" ".join(foot)}</p>')


def quota_added(r, co):
    """Quota typed into companies.json for issues where the exchange states none (SME)."""
    rows, price = co.get("quota"), r.get("price")
    if not rows or not price:
        return None
    total = sum(n for _, _, n in rows)
    body = "".join(f'<tr><th scope="row">{esc(g)}<small>{esc(note)}</small></th><td>{share(n / total)}</td><td>{inr(n)}</td><td>{cr(n * price)}</td></tr>' for g, note, n in rows)
    body += f'<tr class="tot"><th scope="row">Total</th><td>100%</td><td>{inr(total)}</td><td>{cr(total * price)}</td></tr>'
    foot = (f"{esc(co['quota_note'])} Value counted at {money(price)}." if co.get("quota_note") else
            f"The exchange does not publish this quota here. These share counts are from {esc(co.get('quota_src', 'a public IPO listing'))}; value counted at {money(price)}. Check the prospectus.")
    return ('<div class="scroll"><table class="quota"><thead><tr><th>Group</th><th>Share</th><th>Shares offered</th><th>Value</th></tr></thead><tbody>'
            + body + f'</tbody></table></div><p class="stamp">{foot}</p>')


GONE = set()     # pages whose IPO the data source no longer lists, filled by main()
NO_SOURCE = "Our data source does not list this IPO at present, so its demand figure is not shown. Check it on BSE or NSE."


def open_but_gone(r):
    return r["slug"] in GONE and r["open"] <= dt.datetime.now(IST).date().isoformat() <= r["close"]


def groups(r):
    """QIB, NII and Retail times, or nothing when the exchange gives a total but no split"""
    cats = r.get("cats") or {}
    if r.get("sub") and not any(cats.get(k) for k in ("qib", "nii", "retail")):
        return {}
    return cats


def bars(r):
    cats, split = groups(r), r.get("split") or {}
    rows = []
    for k, label in (("qib", "QIB"), ("nii", "NII"), ("retail", "Retail")):
        if cats.get(k) is not None:
            rows.append(("", label, cats[k]))
            if k == "nii":
                for s, lab in (("big", "NII, above ₹10 lakh"), ("small", "NII, ₹2 to 10 lakh")):
                    if s in split and split[s][1] is not None:
                        rows.append(("sm", lab, split[s][1]))
    if r.get("sub"):
        rows.append(("", "Total", r["sub"]))
    if not rows:
        return None
    top = max(6, max(v for _, _, v in rows))
    return ('<div class="bars">' + "".join(
        f'<div><span class="{c}">{lab}</span><i><u style="width:{v / top * 100:.1f}%"></u><em style="left:{100 / top:.2f}%"></em></i><b>{v:.2f}x</b></div>'
        for c, lab, v in rows) + "</div>"
            + ('<p class="small">QIB, NII and Retail: not published by the exchange for this IPO.</p>' if r.get("sub") and not cats else ""))


def others(r, kept):
    """Links to the six IPOs that opened around the same time, so that every IPO page is linked from others"""
    order = sorted(kept.values(), key=lambda x: (x["open"], x["slug"]))
    i = next(k for k, x in enumerate(order) if x["slug"] == r["slug"])
    near = {order[(i + d) % len(order)]["slug"]: order[(i + d) % len(order)] for d in (1, -1, 2, -2, 3, -3)}
    near.pop(r["slug"], None)
    items = "".join(f'<li class="nmx">{mark(x["slug"], x["name"])}<div><a href="/ipo/{x["slug"]}/">{esc(x["name"])} IPO</a><small>{"SME" if x.get("sme") else "Mainboard"}, '
                    f'opens {day(x["open"], "%-d %b %Y")}, closes {day(x["close"], "%-d %b %Y")}</small></div></li>'
                    for x in sorted(near.values(), key=lambda x: x["open"], reverse=True))
    return f'<nav class="c more" aria-label="Other IPOs"><h2>Other IPOs</h2><ul>{items}</ul><p><a href="/">See all IPOs</a></p></nav>' if items else ""


def lastmod(urls):
    """The day each page last changed, for the sitemap"""
    store = ROOT / "ipo" / "lastmod.json"
    seen = json.loads(store.read_text()) if store.exists() else {}
    today, out = dt.datetime.now(IST).date().isoformat(), {}
    for u in urls:
        text = (ROOT / u[len(SITE) + 1:] / "index.html").read_text()
        mark = hashlib.sha1(re.sub(r"\?v=\w+", "", text).encode()).hexdigest()[:12]     # a style change alone is not news
        out[u] = seen[u] if seen.get(u, [""])[0] == mark else [mark, today]
    store.write_text(json.dumps(out, indent=0, sort_keys=True) + "\n")
    return {u: d for u, (_, d) in out.items()}


SOURCE = ("Source: the company's Red Herring Prospectus and exchange subscription data. ipovise gives information only. "
          "It does not rate IPOs or tell you to apply or avoid, and it is not investment advice.")


def after_listing(html, r):
    """Review text is written before listing. Once the shares trade, reword the parts that have gone stale."""
    l, pct = r.get("list"), r.get("listed_pct")
    if not l or (pct is None and l >= dt.datetime.now(IST).date().isoformat()):
        return html
    on = day(l, "%-d %B %Y")
    result = (f"Listed on {on} at {'+' if pct > 0 else ''}{pct}% against the issue price." if pct is not None
              else f"Listing price: {dash(f'The shares listed on {on}. The listing price has not reached our data yet.')}")
    html = re.sub(r'<p class="small">Listing price: <button.*?</p>', lambda _: f'<p class="small">{result}</p>', html, flags=re.S)
    html = re.sub(r"\bthe shares are due to list on ", "the shares listed on ", html)
    return re.sub(r"\blisting(?: is)?(?: due)? on (?=\d)", "listed on ", html)


def review_desc(r):
    """The line Google shows under a review's title"""
    plan, price, low = lot_plan(r), r.get("price"), r.get("low")
    band = (f"{money(low)} to {money(price)}" if low and price and low < price else money(price)) if price else None
    return (f"{short(r['name'])} IPO review: {day(r['open'])} to {day(r['close'], '%-d %b %Y')}"
            + (f", price {band}" if band else "") + (f", minimum {money(plan[0] * plan[1])}" if plan else "")
            + ". Business, profits, use of money and risks.")


def checked(r):
    """Says how fresh a review's figures are and where they come from"""
    at = dt.datetime.fromisoformat(r["at"]).strftime("%-d %B %Y, %-I:%M %p")
    return (f'<p class="wrap small src">Exchange figures last updated {at}. How we check: price, dates and demand come from the '
            "stock exchange; business, profit and risk details come from the company's prospectus. Reviews are prepared "
            "with software help, so please confirm important figures in the prospectus.</p>")


def review_dates(slug_, meta, body):
    """When a review was first published and last rewritten, kept in ipo/reviews.json. Only new words
    in reviews/<slug>.json or .html move the second date: fresh exchange figures do not."""
    store = ROOT / "ipo" / "reviews.json"
    seen = json.loads(store.read_text()) if store.exists() else {}
    words = json.dumps([meta.get(k) for k in ("title", "heading", "intro")] + [body], ensure_ascii=False)
    mark = hashlib.sha1(words.encode()).hexdigest()[:12]
    old = seen.get(slug_)
    if old and old[0] == mark:
        return old[1], old[2]
    today = dt.datetime.now(IST).date().isoformat()
    first = old[1] if old else today
    if meta.get("published"):                  # a draft has no date yet
        seen[slug_] = [mark, first, today]
        store.write_text(json.dumps(seen, indent=0, sort_keys=True) + "\n")
    return first, today


def article(html, r, meta, first, last):
    """Tells search and AI tools that a review is an article by ipovise, and how fresh it is"""
    here = f"{SITE}/ipo/{r['slug']}/"
    org = {"@type": "Organization", "name": "ipovise", "url": f"{SITE}/",
           "logo": {"@type": "ImageObject", "url": f"{SITE}/apple-touch-icon.png"}}
    shot = re.search(r'<meta property="og:image" content="([^"]+)"', html)
    return ld({"@context": "https://schema.org", "@type": "Article", "headline": meta["heading"],
               "description": review_desc(r), "image": shot.group(1) if shot else f"{SITE}/apple-touch-icon.png",
               "datePublished": first, "dateModified": last, "inLanguage": "en-IN",
               "mainEntityOfPage": here, "author": org, "publisher": org})


def review_page(html, r, slug_):
    """Adds the long review in reviews/<slug>.json + .html. Edit those files to change it; "published": false hides it."""
    meta_file = ROOT / "reviews" / f"{slug_}.json"
    if not meta_file.exists():
        return html
    meta = json.loads(meta_file.read_text())
    if not (meta.get("published") or os.environ.get("DRAFTS")):
        return html
    body = meta_file.with_suffix(".html").read_text()
    art, chapters = body.split("<!--chapters-->")
    label = article(html, r, meta, *review_dates(slug_, meta, body))
    html = html.replace("</head>", label + "</head>", 1)
    price, low, lot = r.get("price"), r.get("low"), r.get("lot")
    gone = dash("The exchange has not given this figure yet.")
    stats = [("Price per share", (f"{money(low)} to " if low and low != price else "") + money(price) if price else gone),
             ("One lot", money(price * lot) if price and lot else gone),
             ("Issue size", f"₹{r['size']:,.2f}".rstrip("0").rstrip(".") + " cr" if r.get("size") else gone),
             ("Subscribed", f"{r['sub']:.2f}x" if r.get("sub") is not None else gone)]
    cover = (f'<div class="cover"><div class="wrap"><div class="head"><div>{mark(r["slug"], r["name"], " lg-x")}<h1>{esc(meta["heading"])}</h1><p class="lead">{esc(meta["intro"])}</p>{JOIN}</div>'
             f'<div class="shot">{art}</div></div><div class="stats">'
             + "".join(f'<div class="stat"><small>{k}</small><b>{v}</b></div>' for k, v in stats) + "</div></div></div>")
    ids = re.findall(r'<section id="(\w+)"', chapters)
    names = {"glance": "At a glance", "business": "Business", "profit": "Financials", "use": "Use of money", "holding": "Who is selling",
             "peers": "Price check", "strengths": "Strengths", "risks": "Risks"}
    live = re.search(r'<nav class="toc"[^>]*>(.*?)</nav>', html, re.S)
    chips = "".join(f'<a href="#{i}">{names.get(i, i.title())}</a>' for i in ids) + (live.group(1) if live else "")
    t = meta["title"]                          # Google cuts titles after about 60 characters
    if len(t) > 60:
        t = t.replace(", Allotment Status", ", Allotment")
    title = esc(t)
    html = re.sub(r"<title>.*?</title>", lambda _: f"<title>{title}</title>", html, count=1, flags=re.S)
    html = re.sub(r'(<meta property="og:title" content=")[^"]*', lambda m: m.group(1) + title, html, count=1)
    desc = esc(review_desc(r))
    html = re.sub(r'(<meta (?:name="description"|property="og:description") content=")[^"]*', lambda m: m.group(1) + desc, html)
    html = re.sub(r'(<link rel="stylesheet" href="/ipo/page.css[^>]*>)', r'\1<link rel="stylesheet" href="/ipo/review.css">', html, count=1)
    html = html.replace("<body ", '<body class="review" ', 1)
    html = html.replace(f"<h1>{esc(r['name'])} IPO</h1>", f"<h2>{esc(r['name'])} IPO</h2>", 1)
    html = re.sub(r'<p class="intro">.*?</p>\n?', "", html, count=1, flags=re.S)
    html = html.replace(JOIN + "\n", "", 1)                     # the review's cover has its own
    html = re.sub(r'<nav class="toc"[^>]*>.*?</nav>\n?', "", html, count=1, flags=re.S)
    html = html.replace('<div class="now">', f'{cover}<nav class="chips" aria-label="Page sections">{chips}</nav><div class="after"><div class="now">', 1)
    html = html.replace("<h2>What the company does</h2>", "<h2>Company details</h2>", 1)   # the review has that heading
    depth = 0                                  # find where the live status box closes
    for m in re.finditer(r"<div\b|</div>", html[html.index('<div class="now">'):]):
        depth += -1 if m.group() == "</div>" else 1
        if not depth:
            end = html.index('<div class="now">') + m.end()
            break
    html = html[:end] + f'</div>{chapters}<p class="wrap small src">{SOURCE}</p>{checked(r)}<div class="morelive">' + html[end:]
    html = html.replace("</main>", "</div><div id=\"tip\" role=\"tooltip\"></div></main>", 1)
    return after_listing(html.replace("</body>", '<script src="/ipo/review.js"></script></body>', 1), r)


def share_card(r):
    """The picture that shows when an IPO link is shared, as a 1200 x 630 page"""
    plan, price, low = lot_plan(r), r.get("price"), r.get("low")
    band = (f"{money(low)} to {money(price)}" if low and price and low < price else money(price)) if price else "Not yet"
    cells = (("Price", band), ("Minimum amount", money(plan[0] * plan[1]) if plan else "Not yet"),
             ("Opens", day(r["open"])), ("Closes", day(r["close"])))
    sub = ("SME" if r.get("sme") else "Mainboard") + " IPO" + (f" · {r['sector']}" if r.get("sector") else "")
    size = 76 if len(r["name"]) <= 24 else 60
    return ("<!DOCTYPE html><meta charset=utf-8><style>*{margin:0;padding:0;box-sizing:border-box}"
            "body{width:1200px;height:630px;overflow:hidden;background:#141517;color:#fff;font-family:'Helvetica Neue','DejaVu Sans',sans-serif}"
            f"main{{width:1200px;height:630px;padding:60px;position:relative}}h1{{font-size:{size}px;line-height:1.1}}"
            "p{font-size:30px;color:#3ddc84;margin:18px 0 50px}div{display:flex;gap:26px}section{flex:1;border-top:5px solid #3ddc84;padding-top:18px}"
            "small{display:block;font-size:24px;color:#a0a2a8;margin-bottom:8px}b{font-size:40px}"
            "footer{position:absolute;right:60px;bottom:40px;font-size:30px;font-weight:700;color:#3ddc84}</style>"
            f"<main><h1>{esc(r['name'])} IPO</h1><p>{esc(sub)}</p><div>"
            + "".join(f"<section><small>{k}</small><b>{v}</b></section>" for k, v in cells)
            + "</div><footer>ipovise.in</footer></main>")


def draw(card, folder, name):
    """Draws <name>.png when the card changes. Without Chrome the old picture is kept."""
    mark = hashlib.sha1(card.encode()).hexdigest()[:10]
    png, seen = folder / f"{name}.png", folder / f"{name}.txt"
    if not (png.exists() and seen.exists() and seen.read_text() == mark):
        chrome = next((c for c in (shutil.which("google-chrome"), "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
                       if c and Path(c).exists()), None)
        if chrome:
            with tempfile.TemporaryDirectory() as tmp:
                src, out = Path(tmp) / "card.html", Path(tmp) / "share.png"
                src.write_text(card)
                try:
                    subprocess.run([chrome, "--headless", "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1",
                                    "--window-size=1200,630", f"--screenshot={out}", src.as_uri()], capture_output=True, timeout=60)
                except subprocess.TimeoutExpired:
                    pass
                if out.exists():
                    png.write_bytes(out.read_bytes())
                    seen.write_text(mark)
    if not png.exists():
        return None
    return f"{SITE}/{png.relative_to(ROOT).as_posix()}?v={seen.read_text()}"


def share_image(r, folder):
    return draw(share_card(r), folder, "share")


REGISTRARS = (("mufg", "https://in.mpms.mufg.com/Initial_Offer/public-issues.html"), ("intime", "https://in.mpms.mufg.com/Initial_Offer/public-issues.html"),
              ("kfin", "https://ipostatus.kfintech.com/"), ("bigshare", "https://ipo.bigshareonline.com/ipo_status.html"),
              ("skyline", "https://www.skylinerta.com/ipo.php"), ("purva", "https://www.purvashare.com/investor-service/ipo-query"),
              ("integrated", "https://ipostatus.integratedregistry.in/"), ("mas services", "https://www.masserv.com/"),
              ("cameo", "https://ipo.cameoindia.com/"))
BSE_CHECK = "https://www.bseindia.com/investors/appli_check.aspx"


def registrar_of(r, co):
    """The registrar's short name and allotment page, either of which may be unknown"""
    full = r.get("registrar") or co.get("registrar")
    name = short(full) if full else None
    return name, next((u for k, u in REGISTRARS if name and k in name.lower()), None)


def outlink(u, text, cls=""):
    return f'<a{f' class="{cls}"' if cls else ""} href="{u}" target="_blank" rel="noopener">{text}</a>'


def check_button(r, co, cls="go"):
    page_ = registrar_of(r, co)[1]
    return outlink(page_ or BSE_CHECK, "Check ↗" if page_ else "Check on BSE ↗", cls)


def allot_steps(r, co):
    name, page_ = registrar_of(r, co)
    where = "that page" if page_ else "the BSE page"
    return (f"<ol><li>Press Check.</li><li>Choose {esc(r['name'])} on {where}.</li><li>Type your PAN there. ipovise never asks for it.</li></ol>"
            + (f'<p class="small">{outlink(BSE_CHECK, "Not showing? Check on BSE")}</p>' if page_ else
               '<p class="small">' + ("This registrar's checking page is not added yet" if name else "The registrar's name is not added yet")
               + ", so the button opens the BSE checking page.</p>"))


def allot_when(r):
    a, l = r.get("allot"), r.get("list")
    if not a:
        return "The allotment date is not announced yet."
    past = a < dt.datetime.now(IST).date().isoformat()
    return (f'Allotment <span class="al-due">{"was due" if past else "is expected"}</span> on <b>{day(a, "%A, %-d %B")}</b>.'
            + (f" Listing: <b>{day(l)}</b>." if l else " The listing date is not announced yet."))


def allot_status(r, co):
    """The allotment block on an IPO's own page"""
    name = registrar_of(r, co)[0]
    return (f"<p>{allot_when(r)}</p><p>Registrar: <b>{esc(name) if name else 'Not added yet'}</b></p>"
            f"<p>{check_button(r, co)}</p>{allot_steps(r, co)}")


def page(r, co, chrome):
    name, sme = r["name"], r.get("sme")
    o, c, a, l = r["open"], r["close"], r.get("allot"), r.get("list")
    price, low, lot = r.get("price"), r.get("low"), r.get("lot")
    band = (f"{money(low)} to {money(price)}" if low and price and low < price else money(price)) if price else None
    plan = lot_plan(r)
    web = url(co.get("web"))
    webname = re.sub(r"^https://(www\.)?|/$", "", web) if web else None
    sub = f'{link(web, esc(webname) + " ↗")}' if web else f'{"SME" if sme else "Mainboard"} IPO'
    facts = []
    if o:
        facts.append(f"{esc(name)} IPO opens on {day(o, '%-d %B')} and closes on {day(c, '%-d %B')}.")
    now_day = dt.datetime.now(IST).date().isoformat()
    listed = bool(l) and (l < now_day or (l == now_day and r.get("listed_pct") is not None))
    if listed:
        facts = [f"{esc(name)} IPO opened on {day(o, '%-d %B')} and closed on {day(c, '%-d %B')}. The shares listed on {day(l, '%-d %B')}."]
    elif a and l:
        facts.append(f"The allotment date is {day(a, '%-d %B')} and the listing date is {day(l, '%-d %B')}.")
    steps = "".join(f'<li data-d="{d or "9999"}"><span>{t}</span><b>{day(d) if d else dash(t + " date is not announced yet")}</b><small>{day(d, "%a") if d else ""}</small></li>'
                    for t, d in (("Opens", o), ("Closes", c), ("Allotment", a), ("Listing", l)))
    strip = [("Price band" if low and price and low < price else "Price", band or dash("Price not announced yet")),
             (f"One lot, {inr(lot)} shares" if lot else "One lot", money(plan[0]) if plan else dash("Price or lot size not announced yet")),
             ("Issue size", "₹" + f"{r['size']:,.2f}".rstrip("0").rstrip(".") + " cr" if r.get("size") else dash("Issue size not published yet")),
             ("Face value", money(r.get("face") or co["face"]) if r.get("face") or co.get("face") else dash("The exchange has not published the face value for this IPO"))]
    sections, toc = [], []

    def section(i, short_title, title, body, cls=""):
        toc.append(f'<a href="#{i}">{short_title}</a>')
        sections.append(f'<section class="c{cls}" id="{i}">' + (f"<h2>{title}</h2>" if title else "") + body + "</section>")

    if plan:
        one, smallest, retail, big = plan
        section("money", "Money needed", "", f'<p class="stamp">Money needed to apply</p><p class="amt" id="amt">{money(one * smallest)}</p>'
                f'<div class="step"><button id="less" aria-label="One lot less">−</button><input id="n" value="{smallest}" inputmode="numeric" aria-label="Number of lots"><button id="more" aria-label="One lot more">+</button></div>'
                f'<p id="info">{smallest} lot{"s" if smallest > 1 else ""}, {inr(smallest * lot)} shares{"" if trust(r) else ", Retail"}</p>'
                f'<p class="small"><a href="/ipo/calculator/?ipo={r["slug"]}">Open in the lot cost calculator</a></p>', " money")
    q = quota(r) or quota_added(r, co)
    section("q", "Quota", "Quota: who gets how many shares", q or "<p>The exchange has not published the quota for this IPO" + (" yet." if dt.date.fromisoformat(o) >= dt.datetime.now(IST).date() else ".") + "</p>")
    b = bars(r)
    if b:
        times = f"<p>Investors have asked for {r['sub']:.2f} times the shares on offer.</p>" if r.get("sub") else ""
        stamp = f'The mark is 1x, where every share on offer has been asked for. Updated {dt.datetime.fromisoformat(r["at"]).strftime("%-d %B, %-I:%M %p")}.'
        section("s", "Subscription", "Subscription" + (" so far" if dt.date.fromisoformat(c) >= dt.datetime.now(IST).date() else ""), times + b + f'<p class="stamp">{stamp}</p><p class="small"><a href="/ipo/subscription/">Subscription status of all IPOs</a></p>')
    else:
        section("s", "Subscription", "Subscription", "<p>" + ("Applications have not opened yet." if dt.datetime.now(IST).date().isoformat() < o else NO_SOURCE if open_but_gone(r) else "No demand figure is published for this IPO.") + '</p><p class="small"><a href="/ipo/subscription/">Subscription status of all IPOs</a></p>')
    if plan and not trust(r):
        row = lambda t, n: (f"{t}<small>{n} lot{'s' if n > 1 else ''}, {inr(n * lot)} shares</small>", money(n * plan[0]))
        _, smallest, retail, big = plan
        if sme:
            rows = [row("Retail, minimum", smallest), row("HNI, minimum", smallest + 1), row("Big HNI, minimum", big)]
        else:
            rows = [row("Retail, minimum", 1), row("Retail, maximum", retail), row("Small HNI, minimum", retail + 1), row("Big HNI, minimum", big)]
        section("l", "Lot sizes", "Lot sizes and amounts", kv(rows))
    section("al", "Allotment", f"{esc(name)} IPO allotment status", allot_status(r, co) + '<p class="small"><a href="/ipo/allotment/">Allotment status of other IPOs</a></p>', " al")
    text = (r.get("size_text") or "").lower()
    fresh, ofs = "fresh" in text, "offer for sale" in text
    about = [("Board", "SME" if sme else "Mainboard")]
    if fresh and ofs:
        about.append(("Type of issue", "New and existing shares<small>Part of the money goes to the company, part to owners who are selling.</small>"))
    elif fresh:
        about.append(("Type of issue", "All new shares<small>The money goes to the company. No existing owner is selling.</small>"))
    elif ofs:
        about.append(("Type of issue", "Existing shares only<small>The money goes to the owners who are selling, not to the company.</small>"))
    if co.get("value_cr") and price:
        about.append((f"Company value at {money(price)}", f"About ₹{inr(co['value_cr'])} crore"))
    if r.get("sector"):
        about.append(("Industry", esc(r["sector"])))
    section("a", "About the IPO", "About this IPO", kv(about))
    lead = r.get("lead") or co.get("lead") or []
    missing = "This has not been published for this IPO yet"
    company = [("Company website", link(web, esc(webname)) if web else dash("The exchange does not publish company websites and this one has not been added yet")),
               ("Lead manager" + ("s" if len(lead) > 1 else ""), "<br>".join(esc(short(x)) for x in lead) if lead else dash(missing))]
    for label, key in (("Full prospectus", "rhp"), ("Price ratios", "ratios"), ("Anchor investors", "anchor_doc")):
        doc = url(r.get(key)) or url(co.get(key))
        lines = co.get(key + "_text")
        company.append((label, link(doc, "Download from NSE" if "nseindia" in doc else "Download") if doc
                        else "<br>".join(map(esc, lines)) if lines else dash(missing)))
    if co.get("maker"):
        company.insert(2, ("Market maker", esc(short(co["maker"]))))
    intro = f"<p>{esc(co['about'])}</p>" if co.get("about") else '<p class="stamp">A short description of the company has not been added yet.</p>'
    section("c", "Company", "What the company does", intro + kv(company))
    ipo, today_ = f"{name} IPO", dt.datetime.now(IST).date().isoformat()
    faq = [(f"When does the {ipo} open and close?", f"It {'opens' if today_ < o else 'opened'} on {day(o, '%-d %B %Y')} and {'closes' if today_ <= c else 'closed'} on {day(c, '%-d %B %Y')}. The UPI request must be approved by 5:00 PM on the closing day.")]
    if band:
        faq.append((f"What is the price of the {ipo}?", f"{band} a share" + (f", in lots of {inr(lot)} shares." if lot else ".")))
    if plan:
        faq.append((f"What is the minimum amount for the {ipo}?", f"{money(plan[0] * plan[1])}, which is {plan[1]} lot{'s' if plan[1] > 1 else ''} of {inr(lot)} shares at {money(price)}."))
    faq.append((f"When is the {ipo} allotment?", f"Allotment {'was due' if a < today_ else 'is expected'} on {day(a, '%-d %B %Y')}. Check it on the registrar's page using your PAN." if a else "The allotment date is not announced yet."))
    faq.append((f"When is the {ipo} listing date?", f"{'Shares started trading on' if listed else 'The listing date is'} {day(l, '%-d %B %Y')}." if l else "The listing date is not announced yet."))
    section("f", "Questions", "Common questions", "".join(f"<details><summary>{esc(q_)}</summary><p>{esc(a_)}</p></details>" for q_, a_ in faq))

    title = page_title(name)
    desc = f"{name} IPO {'(SME) ' if sme else ''}opens {day(o, '%-d %b %Y')}, closes {day(c, '%-d %b %Y')}. " + (f"Price {band}. " if band else "") + "Lot size, quota, subscription, allotment and listing dates."
    here = f"{SITE}/ipo/{r['slug']}/"
    data = {"open": o, "close": c, "allot": a or "", "list": l or "", "gain": "" if r.get("listed_pct") is None else r["listed_pct"], "sme": 1 if sme else 0,
            "one": plan[0] if plan else 0, "lot": lot or 0, "min": plan[1] if plan else 1, "big": plan[3] if plan else 0, "trust": 1 if trust(r) else 0}
    money_box = sections.pop(0) if plan else ""
    q_url = lambda x: urllib.parse.quote(x, safe="")
    note = f"{name} IPO: dates, price, lot size and subscription"
    send = ('<div class="send"><span>Share this IPO</span>'
            + link(f"https://wa.me/?text={q_url(note + ' ' + here)}", "WhatsApp")
            + link(f"https://t.me/share/url?url={q_url(here)}&text={q_url(note)}", "Telegram") + "</div>")
    shot = chrome["share"](r)
    picture = (f'<meta property="og:image" content="{shot}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta name="twitter:card" content="summary_large_image">'
               if shot else f'<meta property="og:image" content="{SITE}/apple-touch-icon.png">')
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}"><link rel="canonical" href="{here}">
<meta property="og:type" content="website"><meta property="og:site_name" content="ipovise"><meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}"><meta property="og:url" content="{here}">{picture}
<link rel="icon" href="/favicon-32.png" sizes="32x32" type="image/png"><link rel="icon" href="/favicon.svg" type="image/svg+xml"><link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link href="https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet">
{crumbs(name, here)}
{ld({"@context": "https://schema.org", "@type": "FAQPage", "url": here, "name": f"{name} IPO", "dateModified": r["at"],
     "publisher": {"@type": "Organization", "name": "ipovise", "url": f"{SITE}/"},
     "mainEntity": [{"@type": "Question", "name": q_, "acceptedAnswer": {"@type": "Answer", "text": a_}} for q_, a_ in faq]})}
{THEME}<link rel="stylesheet" href="/ipo/page.css?v={chrome['v']}"></head>
<body {" ".join(f'data-{k}="{v}"' for k, v in data.items())}><main>
<header><a class="brand" href="/">{chrome['logo']}</a><div class="right"><a href="/">All IPOs</a><div class="mode" role="group" aria-label="Page colours"><button data-mode="light">Light</button><button data-mode="dark">Dark</button></div></div></header>
<div class="now"><div class="co">{mark(r["slug"], name, " lg-x")}<div><h1>{esc(name)} IPO</h1>{sub}</div></div>
<div class="tags"><b id="st">IPO</b><b>{"SME" if sme else "Mainboard"}</b></div><p id="when">Applications open</p><p class="big1" id="big">{day(o)}</p><p id="date">Closes {day(c)}</p><ol class="tl">{steps}</ol>{send}</div>
<p class="intro">{" ".join(facts)}</p>
{JOIN}
<nav class="toc" aria-label="Jump to">{"".join(toc)}</nav>
<div class="strip">{"".join(f"<div><span>{k}</span><b>{v}</b></div>" for k, v in strip)}</div>
<div class="one">{money_box}{"".join(sections)}</div>
{chrome["more"](r)}
<p class="stamp asof">Figures come from the stock exchange unless a note says otherwise. Figures last changed {stamp_time(r["at"])} IST. Check the prospectus before applying. {link(HELP, "Report a wrong figure")} (send the IPO name and the correct figure).</p>
</main>{FOOTER}<script src="/ipo/page.js?v={chrome['v']}"></script></body></html>
"""


CALC_JS = """const D=JSON.parse(document.getElementById('cd').textContent),C=i=>document.getElementById(i),
day2=new Date().toLocaleDateString('en-CA',{timeZone:'Asia/Kolkata'}),rs=v=>'\\u20b9'+v.toLocaleString('en-IN'),q=new URLSearchParams(location.search);
const find=()=>D.find(x=>x.s===C('ci').value);
function show(){const r=find(),t=C('cn').value.trim(),n=Number(t),ok=r&&r.one>0;let err='',amt='',info='';
 C('cn').disabled=C('less').disabled=C('more').disabled=!ok;
 if(ok){if(!/^[0-9]+$/.test(t))err='Type a whole number of lots, like '+r.min+'.';
  else if(n<r.min)err='The smallest application for this IPO is '+r.min+(r.min>1?' lots.':' lot.');
  else if(n>500)err='This calculator goes up to 500 lots.';
  else{amt=rs(n*r.one);info=n+(n>1?' lots, ':' lot, ')+(n*r.lot).toLocaleString('en-IN')+' shares'+(r.trust?'':', '+((!r.sme&&n*r.one<=200000)||(r.sme&&n===r.min)?'Retail':n<r.big?'Small HNI':'Big HNI'))}}
 C('amt').textContent=amt||'\\u2013';C('amt').title=amt?'':(ok?err:'Price or lot size is not out yet');C('info').textContent=info;C('err').textContent=err;
 let note='';if(r){if(!ok)note='The price or lot size for this IPO is not out yet, so the amount cannot be worked out. Please check again later.';
  else note=(r.band?'Worked out at the top price of the band, ':'Price ')+rs(r.price)+' a share.'+(day2>r.close?' Applications for this IPO have closed.':'')}
 C('note').textContent=note;C('page').href='/ipo/'+r.s+'/';C('page').textContent=r.name+' IPO: dates and details';
 history.replaceState(null,'','?ipo='+r.s+(amt?'&lots='+n:''))}
const pick=()=>{const r=find();C('cn').value=r.one>0?r.min:'';show()};
if(D.some(x=>x.s===q.get('ipo')))C('ci').value=q.get('ipo');
else if(q.get('ipo'))C('gone').textContent='That IPO was not found, so another one is shown.';
pick();if(q.get('lots')!==null&&find().one>0){C('cn').value=q.get('lots');show()}
C('ci').onchange=()=>{C('gone').textContent='';pick()};C('cn').oninput=show;
const step=d=>{const r=find(),n=Math.floor(Number(C('cn').value))||r.min-d;C('cn').value=Math.min(500,Math.max(r.min,n+d));show()};
C('less').onclick=()=>step(-1);C('more').onclick=()=>step(1);
"""


def calculator(kept, chrome):
    """One page: pick an IPO and a number of lots, see the money needed"""
    today = dt.datetime.now(IST).date().isoformat()
    now_ = sorted((r for r in kept.values() if r["close"] >= today), key=lambda r: (r["open"], r["name"]))
    old = sorted((r for r in kept.values() if r["close"] < today), key=lambda r: (r["open"], r["name"]), reverse=True)
    data = []
    for r in now_ + old:
        plan = lot_plan(r)
        data.append({"s": r["slug"], "name": r["name"], "close": r["close"], "price": r.get("price") or 0, "lot": r.get("lot") or 0,
                     "one": plan[0] if plan else 0, "min": plan[1] if plan else 1, "big": plan[3] if plan else 0,
                     "band": 1 if r.get("low") and r.get("price") and r["low"] < r["price"] else 0,
                     "sme": 1 if r.get("sme") else 0, "trust": 1 if trust(r) else 0})
    group = lambda label, rows: f'<optgroup label="{label}">' + "".join(f'<option value="{r["slug"]}">{esc(r["name"])}{" (SME)" if r.get("sme") else ""}</option>' for r in rows) + "</optgroup>" if rows else ""
    rows = []
    for r in now_:
        plan = lot_plan(r)
        rows.append((f'<span class="nmx">{mark(r["slug"], r["name"])}<span><a href="/ipo/{r["slug"]}/">{esc(r["name"])} IPO</a><small>Opens {day(r["open"])}, closes {day(r["close"])}'
                     + (f', {plan[1]} lot{"s" if plan[1] > 1 else ""} of {inr(r["lot"])} shares' if plan else "") + "</small></span></span>",
                     money(plan[0] * plan[1]) if plan else dash("Price or lot size not announced yet")))
    table = kv(rows) if rows else "<p>No IPO is open or coming up right now.</p>"
    title = "IPO lot size calculator: money needed to apply | ipovise"
    desc = "Pick an IPO and the number of lots to see the money you need to apply. Mainboard and SME IPOs in India, with lot size and minimum amount."
    here = f"{SITE}/ipo/calculator/"
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title>
<meta name="description" content="{desc}"><link rel="canonical" href="{here}">
<meta property="og:type" content="website"><meta property="og:site_name" content="ipovise"><meta property="og:title" content="{title}"><meta property="og:description" content="{desc}"><meta property="og:url" content="{here}"><meta property="og:image" content="{SITE}/apple-touch-icon.png">
<link rel="icon" href="/favicon-32.png" sizes="32x32" type="image/png"><link rel="icon" href="/favicon.svg" type="image/svg+xml"><link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link href="https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet">
{THEME}<link rel="stylesheet" href="/ipo/page.css?v={chrome['v']}"></head>
<body><main>
<header><a class="brand" href="/">{chrome['logo']}</a><div class="right"><a href="/">All IPOs</a><div class="mode" role="group" aria-label="Page colours"><button data-mode="light">Light</button><button data-mode="dark">Dark</button></div></div></header>
<h1>IPO lot cost calculator</h1>
<p class="intro">Pick an IPO and the number of lots to see the money you need to apply.</p>
<div class="one">
<section class="c calc money"><noscript><p>The calculator needs scripts turned on. The minimum amounts are listed below.</p></noscript>
<label for="ci">IPO</label><select id="ci">{group("Open and upcoming", now_)}{group("Closed", old)}</select><p class="small" id="gone" role="status"></p>
<p class="stamp">Money needed to apply</p><p class="amt" id="amt" aria-live="polite">–</p>
<div class="step"><button id="less" aria-label="One lot less">−</button><input id="cn" inputmode="numeric" aria-label="Number of lots"><button id="more" aria-label="One lot more">+</button></div>
<p class="err" id="err" role="alert"></p><p id="info"></p><p class="small" id="note"></p><p><a id="page" href="/">All IPOs</a></p></section>
<section class="c nums"><h2>Minimum amount for open and upcoming IPOs</h2>{table}</section>
</div>
<p class="stamp asof">Figures come from the stock exchange. The money is blocked in your bank account until allotment. Check the prospectus before applying.</p>
</main>{FOOTER}<script type="application/json" id="cd">{blob}</script><script src="/ipo/page.js?v={chrome['v']}"></script><script>{CALC_JS}</script></body></html>
"""


ALLOT_JS = """(()=>{const t=new Date().toLocaleDateString('en-CA',{timeZone:'Asia/Kolkata'}),$=i=>document.getElementById(i),next=$('next'),past=$('past');
[...next.querySelectorAll('details')].filter(d=>d.dataset.a<t).forEach(d=>{d.querySelector('.al-due').textContent='was due';past.querySelector('.al-list').prepend(d)});
const q=$('q'),find=()=>{const v=q.value.trim().toLowerCase();let n=0;[next,past].forEach(s=>{let k=0;s.querySelectorAll('details').forEach(d=>{d.hidden=!d.dataset.n.includes(v);if(!d.hidden)k++});s.hidden=!k;n+=k});$('none').hidden=!!n};
q.hidden=false;q.oninput=find;find()})()"""


def allotment(kept, companies, chrome):
    """One page: every recent and coming allotment with its check button"""
    today = dt.datetime.now(IST).date()
    since, today = (today - dt.timedelta(days=14)).isoformat(), today.isoformat()
    shown = sorted((r for r in kept.values() if r.get("allot") and r["allot"] >= since), key=lambda r: (r["allot"], r["name"]))

    def row(r):
        co = companies.get(r["slug"], {})
        name = registrar_of(r, co)[0]
        return (f'<details data-a="{r["allot"]}" data-n="{esc(r["name"].lower())}"><summary><span class="dbox"><b>{day(r["allot"], "%-d")}</b>{day(r["allot"], "%b")}</span>'
                f'{mark(r["slug"], r["name"])}<span class="nm"><b>{esc(r["name"])}</b><small>{esc(name) if name else "Registrar not added yet"}</small><small class="tap">Details</small></span>'
                f'{check_button(r, co, "go sm")}</summary><div class="pan"><p>{allot_when(r)}</p>{allot_steps(r, co)}'
                f'<p class="small"><a href="/ipo/{r["slug"]}/">{esc(r["name"])} IPO: full details</a></p></div></details>')

    group = lambda i, label, rows: f'<section id="{i}"{"" if rows else " hidden"}><h2>{label}</h2><div class="c al-list">{"".join(map(row, rows))}</div></section>'
    title = "IPO allotment status: dates and registrar links | ipovise"
    desc = "Check IPO allotment status: allotment date, registrar and the official checking page for mainboard and SME IPOs in India."
    here = f"{SITE}/ipo/allotment/"
    empty = "" if shown else "<p>No allotment is due right now.</p>"
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title>
<meta name="description" content="{desc}"><link rel="canonical" href="{here}">
<meta property="og:type" content="website"><meta property="og:site_name" content="ipovise"><meta property="og:title" content="{title}"><meta property="og:description" content="{desc}"><meta property="og:url" content="{here}">{picture(chrome, "allotment")}
<link rel="icon" href="/favicon-32.png" sizes="32x32" type="image/png"><link rel="icon" href="/favicon.svg" type="image/svg+xml"><link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link href="https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet">
{THEME}<link rel="stylesheet" href="/ipo/page.css?v={chrome['v']}"></head>
<body><main class="al">
<header><a class="brand" href="/">{chrome['logo']}</a><div class="right"><a href="/">All IPOs</a><div class="mode" role="group" aria-label="Page colours"><button data-mode="light">Light</button><button data-mode="dark">Dark</button></div></div></header>
<h1>IPO allotment status</h1>
<p class="intro">See when allotment is due and check it on the official registrar page.</p>
<input id="q" type="search" placeholder="Search IPO name" aria-label="Search IPO name" autocomplete="off" hidden>
{empty}{group("next", "Coming next", [r for r in shown if r["allot"] >= today])}{group("past", "Date passed, check now", [r for r in reversed(shown) if r["allot"] < today])}
<p id="none" role="status" hidden>No allotment found for that name. Older IPOs are on the <a href="/">full IPO list</a>.</p>
<p class="stamp asof">Dates come from the stock exchange and can change. The registrar decides the allotment; ipovise only links to the checking page.</p>
</main>{FOOTER}<script src="/ipo/page.js?v={chrome['v']}"></script><script>{ALLOT_JS}</script></body></html>
"""


CAL_JS = r"""(()=>{const $=i=>document.getElementById(i),D=JSON.parse($('cd').textContent),NOW=new Date().toLocaleDateString('en-CA',{timeZone:'Asia/Kolkata'});
const K=[['open','Opens','co'],['close','Closes','cc'],['allot','Allotment','ca'],['list','Lists','cl']];
const P=s=>new Date(s+'T00:00:00Z'),S=d=>d.toISOString().slice(0,10),add=(s,n)=>{const d=P(s);d.setUTCDate(d.getUTCDate()+n);return S(d)};
const F=(s,o)=>P(s).toLocaleDateString('en-IN',{timeZone:'UTC',...o});
const work=(s,n,step=1)=>{const a=[];for(let d=s;a.length<n;d=add(d,step))if(P(d).getUTCDay()%6)a.push(d);return a};
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const get=(k,d,ok)=>{try{const v=localStorage.getItem(k);return ok.includes(v)?v:d}catch(e){return d}},put=(k,v)=>{try{localStorage.setItem(k,v)}catch(e){}};
let view=get('ipovise.cal.view','list',['list','timeline']),board=get('ipovise.cal.board','all',['all','main','sme']),sel=NOW,month=NOW.slice(0,7);
const rows=()=>D.filter(v=>board==='all'||(board==='sme')===!!v.sme);
const events=d=>K.map(k=>[k,rows().filter(v=>v[k[0]]===d)]).filter(x=>x[1].length);
const tag=(k,t)=>`<span class="cal-t" style="background:var(--${k[2]}b);color:var(--${k[2]})">${t||k[1]}</span>`;
const info=v=>[v.sme?'SME':'Mainboard',v.price?'₹'+v.price.toLocaleString('en-IN'):'price not announced',v.lot?'lot '+v.lot.toLocaleString('en-IN'):'lot not announced'].join(' · ');
const url=v=>`/ipo/${v.slug}/`;
const press=(id,cur)=>$(id).querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.v===cur));
function draw(){
 press('view',view);press('board',board);
 const days=work(sel,5),t=work(sel,10);
 $('range').textContent=F(days[0],{day:'numeric',month:'short'})+' to '+F(view==='list'?days[4]:t[9],{day:'numeric',month:'short'});
 $('mt').textContent=F(month+'-01',{month:'long',year:'numeric'});
 let c=[...'MTWTFSS'].map(x=>`<b>${x}</b>`).join('')+'<i></i>'.repeat((P(month+'-01').getUTCDay()+6)%7);
 for(let d=month+'-01';d.startsWith(month);d=add(d,1)){const e=events(d);c+=`<button data-d="${d}" aria-label="${F(d,{day:'numeric',month:'long'})}${e.length?', '+e.map(x=>x[0][1]).join(', '):''}" class="${d===sel?'sel':days.includes(d)?'wk':''} ${d===NOW?'td':''}">${+d.slice(8)}<span class="cal-dots">${e.map(x=>`<i style="background:var(--${x[0][2]})"></i>`).join('')}</span></button>`}
 $('mc').innerHTML=c;
 if(view==='list'){
  $('out').innerHTML=days.map(d=>{const e=events(d);return `<div class="cal-box cal-day ${d===sel?'sel':''} ${d<NOW?'past':''}" id="d${d}"><div class="cal-dt"><b>${+d.slice(8)}</b>${d===NOW?'<strong style="color:var(--accent)">Today</strong>':F(d,{weekday:'short'})}<br>${F(d,{month:'short'})}</div><div class="cal-body">${e.map(([k,vs])=>`<div class="cal-sec">${tag(k)}<div class="cal-list">${vs.map(v=>`<a class="cal-ipo nmx" href="${url(v)}">${v.m}<span>${esc(v.name)}<small>${info(v)}</small></span></a>`).join('')}</div></div>`).join('')||`<p class="small">Nothing scheduled${d===NOW?' today':''}</p>`}</div></div>`}).join('');
 }else{
  const r=rows().filter(v=>t.some(d=>(d>=v.open&&d<=v.close)||d===v.allot||d===v.list)).sort((a,b)=>b.open.localeCompare(a.open)||a.name.localeCompare(b.name));
  const x=d=>d===NOW?'tx':'';
  $('out').innerHTML=r.length?`<div class="cal-box cal-scroll"><div class="cal-row cal-hd"><div>IPO</div>${t.map(d=>`<div class="${x(d)}">${+d.slice(8)}<br>${F(d,{weekday:'short'})}</div>`).join('')}</div>${r.map(v=>{const miss=!v.allot&&!v.list?'Allotment and listing dates are not announced yet':!v.allot?'Allotment date is not announced yet':!v.list?'Listing date is not announced yet':'';return `<div class="cal-row"><div><span class="nmx">${v.s}<a href="${url(v)}">${esc(v.name)}</a></span>${v.sme?'<small>SME</small>':''}${miss?`<button class="dash" data-tip="${miss}" title="${miss}" aria-label="${miss}">–</button>`:''}</div>${t.map(d=>{let h='';if(d>=v.open&&d<=v.close)h=`<div class="cal-ap ${d===v.open?'s':''} ${d===v.close?'e':''}">${d===v.open?'Open':d===v.close?'Close':''}</div>`;if(d===v.allot)h=tag(K[2],'Allot');if(d===v.list)h=tag(K[3],'List');return `<div class="${x(d)}">${h}</div>`}).join('')}</div>`}).join('')}</div>`:'<div class="cal-box cal-day"><p class="small">No IPO dates in these two weeks.</p></div>';
 }}
$('view').onclick=e=>{const v=e.target.dataset.v;if(v){view=v;put('ipovise.cal.view',v);draw()}};
$('board').onclick=e=>{const v=e.target.dataset.v;if(v){board=v;put('ipovise.cal.board',v);draw()}};
$('mc').onclick=e=>{const b=e.target.closest('[data-d]');if(b){sel=b.dataset.d;draw();if(view==='list')$('d'+sel)?.scrollIntoView({behavior:'smooth',block:'start'})}};
const shift=n=>{sel=n>0?add(work(sel,5)[4],1):work(add(sel,-1),5,-1)[4];month=sel.slice(0,7);draw()};
$('prev').onclick=()=>shift(-1);$('next').onclick=()=>shift(1);$('today').onclick=$('range').onclick=()=>{sel=NOW;month=NOW.slice(0,7);draw()};
const mv=n=>{const d=P(month+'-01');d.setUTCMonth(d.getUTCMonth()+n);month=S(d).slice(0,7);draw()};$('mp').onclick=()=>mv(-1);$('mn').onclick=()=>mv(1);
$('mb').onclick=()=>{const o=$('side').classList.toggle('open');$('mb').textContent=o?'Hide month':'Show month'};
document.querySelectorAll('.cal [hidden]').forEach(e=>e.hidden=false);draw()})()"""


def dates_card(kept, title):
    """Share picture for a list page: the steps of the next IPO to open"""
    today = dt.datetime.now(IST).date().isoformat()
    full = [r for r in kept.values() if r.get("open") and r.get("close")]
    r = min((r for r in full if r["open"] >= today), key=lambda r: (r["open"], r["name"]), default=None) or max(full, key=lambda r: (r["open"], r["name"]))
    steps = [(r["open"], "Opens"), (r["close"], "Closes")] + [(r[k], n) for k, n in (("allot", "Allotment"), ("list", "Listing")) if r.get(k)]
    if (dt.date.fromisoformat(r["close"]) - dt.date.fromisoformat(r["open"])).days > 1:
        steps.insert(1, ((dt.date.fromisoformat(r["open"]) + dt.timedelta(days=1)).isoformat(), "Open"))
    boxes = "".join(f"<section><b>{day(d, '%-d')}</b><small>{day(d, '%b')}</small><p>{n}</p></section>" for d, n in steps)
    return ("<!DOCTYPE html><meta charset=utf-8><style>*{margin:0;padding:0;box-sizing:border-box}"
            "body{width:1200px;height:630px;overflow:hidden;background:#fff;color:#14161a;font-family:'Helvetica Neue','DejaVu Sans',sans-serif}"
            "main{padding:70px}header{font-size:40px;font-weight:700}header i{font-style:normal;color:#12b76a}h1{font-size:72px;margin:50px 0 30px}"
            "div{display:flex;gap:18px}section{flex:1;border:3px solid #12b76a;border-radius:16px;text-align:center;padding:22px 0}"
            "b{font-size:60px}small{display:block;font-size:24px;color:#586159}p{font-size:26px;margin-top:10px}</style>"
            f"<main><header><i>&#9650;</i> ipovise</header><h1>{title}</h1><div>{boxes}</div></main>")


def picture(chrome, name):
    shot = chrome["cards"].get(name)
    if not shot:
        return f'<meta property="og:image" content="{SITE}/apple-touch-icon.png">'
    return (f'<meta property="og:image" content="{shot}"><meta property="og:image:width" content="1200">'
            '<meta property="og:image:height" content="630"><meta name="twitter:card" content="summary_large_image">')


LIST_JS = """(()=>{const ist=()=>new Date().toLocaleDateString('en-CA',{timeZone:'Asia/Kolkata'}),t=ist();let board='';
const roll=()=>{if(ist()!==t&&document.activeElement.tagName!=='INPUT')location.reload()};setInterval(roll,6e4);addEventListener('visibilitychange',roll);
const draw=()=>{document.querySelectorAll('.ls').forEach(s=>{let n=0;s.querySelectorAll('.lr[data-o]').forEach(r=>{r.hidden=(s.dataset.soon&&r.dataset.o<=t)||(board&&r.dataset.b!==board);if(!r.hidden)n++});s.querySelector('.lr.lh').hidden=!n;s.querySelector('.none').hidden=!!n});
document.querySelectorAll('[data-board]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.board===board))};
document.querySelectorAll('[data-board]').forEach(b=>b.onclick=()=>{board=b.dataset.board;draw()});
document.querySelectorAll('[data-mode]').forEach(b=>{const set=()=>document.querySelectorAll('[data-mode]').forEach(x=>x.setAttribute('aria-pressed',x.dataset.mode===document.documentElement.dataset.theme));
b.addEventListener('click',()=>{document.documentElement.dataset.theme=b.dataset.mode;try{localStorage.setItem('ipowise.theme',b.dataset.mode)}catch(e){}set()});set()});draw()})()"""

LIST_CSS = """.lt{display:flex;gap:6px;margin:12px 0}.ls h2{margin:22px 0 4px;font-size:18px}.lr{display:grid;grid-template-columns:minmax(0,1fr) 56px 82px 74px;gap:8px;padding:11px 0;border-bottom:1px solid var(--line);font-size:13px}
.lr[hidden]{display:none}.lr.lh{color:var(--mute);font-size:12px}.lr a{font-weight:600;font-size:14px;text-decoration:none}.lr i{font-style:normal;font-size:10px;color:var(--mute);border:1px solid var(--line);border-radius:4px;padding:0 4px;margin-left:6px;white-space:nowrap}
@media(min-width:700px){.lr{grid-template-columns:minmax(0,1fr) 120px 160px 140px;font-size:15px}}
@media(max-width:360px){.lr{grid-template-columns:minmax(0,1fr) 46px 72px 60px;gap:6px;font-size:11.5px}}"""


def list_page(kept, chrome, key):
    """/ipo/upcoming/ and /ipo/sme/: a short table of IPOs"""
    today = dt.datetime.now(IST).date().isoformat()

    def table(sid, label, rows, soon=False):
        def row(r):
            plan, price, low = lot_plan(r), r.get("price"), r.get("low")
            band = (f"{money(low)} to {inr(price)}" if low and low < price else money(price)) if price else dash("Price not announced yet")
            need = money(plan[0] * plan[1]) if plan else dash("Price or lot size not announced yet")
            board = "sme" if r.get("sme") else "main"
            return (f'<div class="lr" data-o="{r["open"]}" data-b="{board}"><div class="nmx">{mark(r["slug"], r["name"])}<span><a href="/ipo/{r["slug"]}/">{esc(r["name"])}</a>'
                    f'<i>{"SME" if r.get("sme") else "Mainboard"}</i></span></div><div>{day(r["open"])}</div><div>{band}</div><div>{need}</div></div>')
        return (f'<section class="ls" id="{sid}"{" data-soon=1" if soon else ""}>' + (f"<h2>{label}</h2>" if label else "")
                + '<div class="lr lh"><div>IPO</div><div>Opens</div><div>Price</div><div>Minimum</div></div>' + "".join(map(row, rows))
                + f'<p class="small none"{" hidden" if rows else ""}>Nothing to show here right now. <a href="/">See all IPOs</a></p></section>')

    soonest = lambda rows: sorted(rows, key=lambda r: (r["open"], r["name"]))
    newest = lambda rows: sorted(rows, key=lambda r: (r["open"], r["name"]), reverse=True)
    if key == "upcoming":
        h1, title = "Upcoming IPOs", "Upcoming IPOs in India: dates and price | ipovise"
        desc = "Upcoming IPOs in India: mainboard and SME issues opening soon, with opening date, price band and the minimum amount needed to apply."
        intro = "Mainboard and SME IPOs opening soon."
        body = ('<div class="lt" role="group" aria-label="Board"><button data-board="">All</button><button data-board="main">Mainboard</button><button data-board="sme">SME</button></div>'
                + table("soon", "", soonest(r for r in kept.values() if r["open"] > today), True))
    else:
        sme = [r for r in kept.values() if r.get("sme")]
        h1, title = "SME IPOs", "SME IPO list: open, upcoming and recent | ipovise"
        desc = "SME IPO list for India: issues open now, coming next and recently closed, with opening date, price and the minimum amount to apply."
        intro = "Small company IPOs. The minimum amount is much higher than for mainboard IPOs."
        body = (table("now", "Open and upcoming", soonest(r for r in sme if r["close"] >= today))
                + table("past", "Recently closed", newest(r for r in sme if r["close"] < today)[:20]))
    here = f"{SITE}/ipo/{key}/"
    crumb = ld({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{SITE}/"}, {"@type": "ListItem", "position": 2, "name": h1, "item": here}]})
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title>
<meta name="description" content="{desc}"><link rel="canonical" href="{here}">
<meta property="og:type" content="website"><meta property="og:site_name" content="ipovise"><meta property="og:title" content="{title}"><meta property="og:description" content="{desc}"><meta property="og:url" content="{here}">{picture(chrome, key)}
<link rel="icon" href="/favicon-32.png" sizes="32x32" type="image/png"><link rel="icon" href="/favicon.svg" type="image/svg+xml"><link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link href="https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet">
{crumb}
{THEME}<link rel="stylesheet" href="/ipo/page.css?v={chrome['v']}"><style>{LIST_CSS}</style></head>
<body><main>
<header><a class="brand" href="/">{chrome['logo']}</a><div class="right"><a href="/">All IPOs</a><div class="mode" role="group" aria-label="Page colours"><button data-mode="light">Light</button><button data-mode="dark">Dark</button></div></div></header>
<h1>{h1}</h1><p class="small">{intro}</p>
{now_box([r for r in kept.values() if key == "upcoming" or r.get("sme")], today)}
{body}
<p class="stamp asof">Figures come from the stock exchange and can change. Check the prospectus before applying.</p>
</main>{FOOTER}<script>{LIST_JS}</script></body></html>
"""


def calendar(kept, chrome):
    """One page: opening, closing, allotment and listing dates, by day or as a timeline"""
    today = dt.datetime.now(IST).date().isoformat()
    keys = ("name", "slug", "sme", "price", "lot", "open", "close", "allot", "list")
    data = [{**{k: r.get(k) for k in keys}, "m": mark(r["slug"], r["name"]), "s": mark(r["slug"], r["name"], " lg-s")}
            for r in sorted(kept.values(), key=lambda r: r["name"])]
    coming = sorted((r[k], label, r["name"], r["slug"]) for r in data
                    for k, label in (("open", "opens"), ("close", "closes"), ("allot", "allotment"), ("list", "lists")) if r.get(k) and r[k] >= today)
    plain = "".join(f'<li>{day(d, "%-d %b %Y")}: <a href="/ipo/{s}/">{esc(n)} IPO</a> {label}</li>' for d, label, n, s in coming)
    fallback = f'<div class="cal-box cal-day"><ul>{plain}</ul></div>' if plain else '<div class="cal-box cal-day"><p>No IPO dates are coming up right now.</p></div>'
    group = lambda i, label, items: f'<div class="cal-g" id="{i}" role="group" aria-label="{label}">' + "".join(f'<button data-v="{v}">{t}</button>' for v, t in items) + "</div>"
    tags = "".join(f'<span class="cal-t" style="background:var(--{c}b);color:var(--{c})">{t}</span>' for c, t in (("co", "Opens"), ("cc", "Closes"), ("ca", "Allotment"), ("cl", "Lists")))
    title = "IPO calendar: opening, allotment, listing dates | ipovise"
    desc = "IPO calendar for India: see which mainboard and SME IPOs open, close, allot shares and list on each date, in one day by day view."
    here = f"{SITE}/ipo/calendar/"
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title>
<meta name="description" content="{desc}"><link rel="canonical" href="{here}">
<meta property="og:type" content="website"><meta property="og:site_name" content="ipovise"><meta property="og:title" content="{title}"><meta property="og:description" content="{desc}"><meta property="og:url" content="{here}">{picture(chrome, "calendar")}
<link rel="icon" href="/favicon-32.png" sizes="32x32" type="image/png"><link rel="icon" href="/favicon.svg" type="image/svg+xml"><link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link href="https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet">
{THEME}<link rel="stylesheet" href="/ipo/page.css?v={chrome['v']}"></head>
<body><main class="cal">
<header><a class="brand" href="/">{chrome['logo']}</a><div class="right"><a href="/">All IPOs</a><div class="mode" role="group" aria-label="Page colours"><button data-mode="light">Light</button><button data-mode="dark">Dark</button></div></div></header>
<h1>IPO calendar</h1>
<p class="intro">Opening, closing, allotment and listing dates.</p>
<div class="cal-bar" hidden>{group("view", "View", (("list", "List"), ("timeline", "Timeline")))}<div class="cal-g"><button id="prev" aria-label="Earlier dates">‹</button><button id="range"></button><button id="next" aria-label="Later dates">›</button><button id="today">Today</button></div>{group("board", "Board", (("all", "All"), ("main", "Mainboard"), ("sme", "SME")))}</div>
<div class="cal-two"><aside class="cal-side" id="side" hidden><button id="mb">Show month</button><div class="cal-box"><div class="cal-mh"><button id="mp" aria-label="Previous month">‹</button><b id="mt"></b><button id="mn" aria-label="Next month">›</button></div><div class="cal-mc" id="mc"></div></div><div class="cal-g" style="margin-top:10px">{tags}</div><p class="small cal-hint">Tap a date to jump to it.</p></aside><section id="out">{fallback}</section></div>
<p class="stamp asof">Dates come from the stock exchange and can change. Check the registrar or exchange before acting.</p>
</main>{FOOTER}<script type="application/json" id="cd">{blob}</script><script src="/ipo/page.js?v={chrome['v']}"></script><script>{CAL_JS}</script></body></html>
"""


SUB_CSS = """.sx-bar{display:flex;flex-wrap:wrap;gap:8px;margin:14px 0}.sx-bar input,.sx-bar button{font:inherit;font-size:16px;min-height:44px;color:var(--ink);background:var(--paper);border:1px solid var(--line);border-radius:8px;padding:0 14px}
.sx-bar input{flex:1;min-width:180px}.sx-bar button{cursor:pointer}.sx-bar button[aria-pressed=true]{background:var(--ink);color:var(--paper)}.sx h2{font-size:18px;margin:24px 0 10px}.sx[hidden],.sx-row[hidden],.sx-bar[hidden]{display:none}
.sx-row{background:var(--paper);border:1px solid var(--line);border-radius:10px;margin-bottom:8px}.sx-row summary{display:grid;grid-template-columns:28px minmax(0,1.3fr) minmax(60px,2fr) 112px;gap:12px;align-items:center;padding:14px;cursor:pointer;list-style:none}
.sx-row summary::-webkit-details-marker{display:none}.sx-row summary a{font-weight:600}.sx-tag{display:inline-block;font-size:11px;border:1px solid var(--line);border-radius:99px;padding:0 8px;margin-left:6px;color:var(--mute);white-space:nowrap}
.sx-no{color:var(--mute);font-size:13px}.sx-track{height:8px;background:var(--line);border-radius:8px;overflow:hidden}.sx-track i{display:block;height:100%;background:var(--accent);border-radius:8px}.sx-track i.low{background:var(--count)}
.sx-fig{text-align:right;font:600 18px var(--mono);white-space:nowrap}.sx-fig small,.sx-when{font:13px Manrope,sans-serif;color:var(--mute)}.sx-when{display:none;text-align:right}
.sx-more{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:12px;padding:0 14px 14px 54px}.sx-more small{display:block;color:var(--mute);font-size:12px}.sx-more p{grid-column:1/-1;margin:0;font-size:14px}
#sx-soon .sx-fig,#sx-soon .sx-track,#sx-soon .sx-g,#sx-soon .sx-no{visibility:hidden}#sx-soon .sx-fig{display:none}#sx-soon .sx-when{display:block}#sx-soon .sx-g{display:none}
.sx-empty{background:var(--paper);border:1px dashed var(--line);border-radius:10px;padding:16px}
@media(max-width:500px){.sx-bar input{flex-basis:100%}.sx-bar button{flex:1}}
@media(max-width:600px){.sx-row summary{grid-template-columns:22px minmax(0,1fr) auto;gap:8px 10px;padding:12px}.sx-track{grid-column:2/4;grid-row:2}#sx-soon .sx-track{display:none}.sx-more{padding-left:14px;grid-template-columns:repeat(2,minmax(0,1fr))}}"""

SUB_JS = """(()=>{const t=new Date().toLocaleDateString('en-CA',{timeZone:'Asia/Kolkata'}),el=i=>document.getElementById(i);
const all=[...document.querySelectorAll('.sx-row')],box={open:el('sx-open'),soon:el('sx-soon'),closed:el('sx-closed')};
all.forEach(r=>box[r.dataset.o>t?'soon':r.dataset.c>=t?'open':'closed'].querySelector('.sx-list').append(r));
const by={open:(a,b)=>b.dataset.s-a.dataset.s,soon:(a,b)=>a.dataset.o.localeCompare(b.dataset.o),closed:(a,b)=>b.dataset.s-a.dataset.s};
Object.entries(box).forEach(([k,s])=>{const l=s.querySelector('.sx-list');[...l.children].sort((a,b)=>by[k](a,b)||a.dataset.n.localeCompare(b.dataset.n)).forEach((r,i)=>{l.append(r);r.querySelector('.sx-no').textContent=i+1;r.open=false})});
const first=box.open.querySelector('.sx-row')||box.closed.querySelector('.sx-row');if(first)first.open=true;
const next=[...box.soon.querySelectorAll('.sx-row')];
if(next.length){const d=next[0].dataset.o,names=next.filter(r=>r.dataset.o===d).map(r=>r.querySelector('a').textContent);
el('sx-next').textContent='Next to open, on '+new Date(d+'T12:00:00').toLocaleDateString('en-IN',{weekday:'long',day:'numeric',month:'long'})+': '+names.join(', ')+'.'}else el('sx-next').textContent='No new opening dates have been announced yet.';
let board='';const q=el('sx-q');
const draw=()=>{const v=q.value.trim().toLowerCase(),f=v||board;let n=0;
Object.entries(box).forEach(([k,s])=>{let c=0;s.querySelectorAll('.sx-row').forEach(r=>{r.hidden=!r.dataset.n.includes(v)||(board&&r.dataset.b!==board);if(!r.hidden)c++});n+=c;
s.hidden=!c&&(f||k!=='open')});
el('sx-empty').hidden=!!(f||box.open.querySelector('.sx-row'));el('sx-none').hidden=!(f&&!n);
document.querySelectorAll('[data-board]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.board===board))};
document.querySelectorAll('[data-board]').forEach(b=>b.onclick=()=>{board=b.dataset.board;draw()});q.oninput=draw;el('sx-tools').hidden=false;draw()})()"""


def subscription(kept, chrome):
    """/ipo/subscription/: how many times each open or just closed IPO has been applied for, most wanted first"""
    today = dt.datetime.now(IST).date()
    since, today = (today - dt.timedelta(days=14)).isoformat(), today.isoformat()
    shown = [r for r in kept.values() if r["close"] >= since]

    def row(r):
        total, cats = r.get("sub"), groups(r)
        width = min(100, max(2, math.log10(1 + total) / math.log10(301) * 100)) if total else 0
        gone = not total and open_but_gone(r)
        missing = "Not published" if r["close"] < today else "Not available" if gone else "No figure yet"
        fig = f"{total:.2f}×" if total else f"<small>{missing}</small>"
        none = missing
        cell = lambda label, value: f"<div><small>{label}</small>{value}</div>"
        cells = "".join(f'<div class="sx-g"><small>{n}</small>{f"{cats[k]:.2f}×" if cats.get(k) is not None else none}</div>'
                        for k, n in (("qib", "QIB"), ("nii", "NII"), ("retail", "Retail")))
        price, lot = r.get("price"), r.get("lot")
        cells += (cell("Opens", day(r["open"])) + cell("Closes", day(r["close"]))
                  + cell("Allotment", day(r["allot"]) if r.get("allot") else "Not announced")
                  + cell("Issue price", money(price) if price else "Not announced")
                  + cell("Lot size", f"{inr(lot)} shares" if lot else "Not announced"))
        return (f'<details class="sx-row" data-o="{r["open"]}" data-c="{r["close"]}" data-s="{total or 0}" data-b="{"sme" if r.get("sme") else "main"}" data-n="{esc(r["name"].lower())}">'
                f'<summary><span class="sx-no"></span><span class="nmx">{mark(r["slug"], r["name"])}<span><a href="/ipo/{r["slug"]}/">{esc(r["name"])}</a><span class="sx-tag">{"SME" if r.get("sme") else "Mainboard"}</span></span></span>'
                f'<span class="sx-track"><i{" class=low" if total and total < 1 else ""} style="width:{width:.0f}%"></i></span>'
                f'<span><span class="sx-fig">{fig}</span><span class="sx-when">Opens {day(r["open"])}</span></span></summary>'
                f'<div class="sx-more">{cells}{f"<p>{NO_SOURCE}</p>" if gone else ""}<p><a href="/ipo/{r["slug"]}/">{esc(r["name"])} IPO: full details</a></p></div></details>')

    state = lambda r: "soon" if r["open"] > today else "open" if r["close"] >= today else "closed"
    order = sorted(shown, key=lambda r: (r.get("sub") or 0), reverse=True)

    def group(key, label, extra=""):
        rows = [r for r in order if state(r) == key]
        if key == "soon":
            rows.sort(key=lambda r: (r["open"], r["name"]))
        return (f'<section class="sx" id="sx-{key}"{"" if rows or key == "open" else " hidden"}><h2>{label}</h2>{extra}'
                f'<div class="sx-list">{"".join(map(row, rows))}</div></section>')

    soon = sorted((r for r in shown if state(r) == "soon"), key=lambda r: (r["open"], r["name"]))
    coming = (f"Next to open, on {day(soon[0]['open'], '%A, %-d %B')}: " + ", ".join(esc(r["name"]) for r in soon if r["open"] == soon[0]["open"]) + "."
              if soon else "No new opening dates have been announced yet.")
    empty = (f'<div class="sx-empty" id="sx-empty"{" hidden" if any(state(r) == "open" for r in shown) else ""}>'
             f'<b>Nothing is open right now.</b><br><span id="sx-next">{coming}</span></div>')
    at = max((r["at"] for r in shown), default=None)
    title = "IPO subscription status today: QIB, NII, Retail | ipovise"
    desc = "Live IPO subscription status in India: how many times each open mainboard and SME IPO is subscribed, with QIB, NII and Retail figures."
    here = f"{SITE}/ipo/subscription/"
    crumb = ld({"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{SITE}/"}, {"@type": "ListItem", "position": 2, "name": "IPO subscription status", "item": here}]})
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title>
<meta name="description" content="{desc}"><link rel="canonical" href="{here}">
<meta property="og:type" content="website"><meta property="og:site_name" content="ipovise"><meta property="og:title" content="{title}"><meta property="og:description" content="{desc}"><meta property="og:url" content="{here}">{picture(chrome, "subscription")}
<link rel="icon" href="/favicon-32.png" sizes="32x32" type="image/png"><link rel="icon" href="/favicon.svg" type="image/svg+xml"><link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link href="https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet">
{crumb}
{THEME}<link rel="stylesheet" href="/ipo/page.css?v={chrome['v']}"><style>{SUB_CSS}</style></head>
<body><main>
<header><a class="brand" href="/">{chrome['logo']}</a><div class="right"><a href="/">All IPOs</a><div class="mode" role="group" aria-label="Page colours"><button data-mode="light">Light</button><button data-mode="dark">Dark</button></div></div></header>
<h1>IPO subscription status</h1>
<p class="intro">How many times each IPO has been applied for. Figures from the stock exchange, checked about every 2 hours from 6 AM to 10 PM.</p>
<p class="small">{f"Figures last changed {stamp_time(at)} IST." if at else "No figures yet."}</p>
<div class="sx-bar" id="sx-tools" hidden><input id="sx-q" type="search" placeholder="Search IPO name" aria-label="Search IPO name" autocomplete="off"><button data-board="">All</button><button data-board="main">Mainboard</button><button data-board="sme">SME</button></div>
<p class="sx-empty" id="sx-none" role="status" hidden>No IPO matches. Clear the search or choose All. Older IPOs are on the <a href="/">full IPO list</a>.</p>
{group("open", "Open now", empty)}{group("soon", "Opening next")}{group("closed", "Recently closed, final figures")}
<p class="small">QIB are large institutions. NII are applications above ₹2 lakh. Retail are applications up to ₹2 lakh, and for SME IPOs the smallest application. 1× means every share on offer has been asked for.</p>
<p class="stamp asof">Figures come from the stock exchange and can change. ipovise does not rate IPOs or tell you to apply or avoid.</p>
</main>{FOOTER}<script src="/ipo/page.js?v={chrome['v']}"></script><script>{SUB_JS}</script></body></html>
"""


# GitHub Pages cannot redirect, so /ipo/ sends the visitor on with a tag
TO_HOME = ('<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><title>IPO list | ipovise</title>'
           f'<link rel="canonical" href="{SITE}/"><meta http-equiv="refresh" content="0; url=/"></head>'
           '<body><a href="/">All IPOs</a></body></html>\n')


def llms(kept):
    """llms.txt: a short plain guide to the site for AI tools. A new review is added to it by itself."""
    def line(label, path, what):
        return f"- [{label}]({SITE}/{path}): {what}\n"
    pages = (("All IPOs", "", "Every mainboard and SME IPO with opening and closing dates and price"),
             ("Upcoming IPOs", "ipo/upcoming/", "IPOs opening soon, with price and minimum amount to apply"),
             ("SME IPOs", "ipo/sme/", "SME issues open now, coming next and recently closed"),
             ("Subscription status", "ipo/subscription/", "Times subscribed for open and just closed IPOs, with QIB, NII and Retail"),
             ("IPO calendar", "ipo/calendar/", "Open, close, allotment and listing dates day by day"),
             ("Allotment status", "ipo/allotment/", "Allotment date, registrar and official checking page"),
             ("Lot size calculator", "ipo/calculator/", "Money needed for the number of lots you pick"))
    helps = (("How to apply", "how-to-apply/", "Applying for an IPO with UPI in five steps"),
             ("About", "about/", "What ipovise is and where its figures come from"),
             ("Disclaimer", "disclaimer/", "Not SEBI registered, gives no advice"),
             ("Contact", "contact/", "Report a wrong figure on Telegram"))
    reviews = ""
    for s, r in sorted(kept.items()):
        meta = ROOT / "reviews" / f"{s}.json"
        if meta.exists() and json.loads(meta.read_text()).get("published"):
            reviews += line(f"{short(r['name'])} IPO review", f"ipo/{s}/", "Dates, price, business, profits, use of money and risks")
    return ("# ipovise\n\n> A free list of mainboard and SME IPOs in India: dates, price, lot size, subscription, allotment and listing.\n"
            "\n## Facts about the figures\n\n"
            "- Dates, price, lot size, quota and subscription come from the stock exchange\n"
            "- Refreshed about every two hours from 6 AM to 10 PM India time\n"
            "- Company details the exchange does not publish are added by hand\n"
            "- Free to read, with no sign-up\n"
            "- Not SEBI registered. It does not tell anyone to apply for or avoid an IPO\n"
            "\n## Main pages\n\n" + "".join(line(*p) for p in pages)
            + "\n## Help\n\n" + "".join(line(*p) for p in helps)
            + ("\n## IPO reviews\n\n" + reviews if reviews else ""))


def fetch_feed(waits=(5, 15, 30, 60)):
    """Read the data file, waiting and trying again when the server is briefly busy or the line drops."""
    for wait in (*waits, None):
        try:
            with urllib.request.urlopen(f"{SRC}?t={int(dt.datetime.now().timestamp())}", timeout=60) as res:
                return json.load(res)
        except (OSError, http.client.HTTPException, ValueError) as e:
            refused = isinstance(e, urllib.error.HTTPError) and e.code < 500 and e.code != 429
            if refused or wait is None:
                raise
            print(f"data fetch failed ({e}), trying again in {wait}s")
            time.sleep(wait)


def main():
    if len(sys.argv) > 1:
        feed = json.loads(Path(sys.argv[1]).read_text())
    else:
        feed = fetch_feed()
    if not feed.get("ipos"):
        sys.exit("no IPOs in the data: nothing changed")
    out = ROOT / "ipo"
    out.mkdir(exist_ok=True)
    store = out / "data.json"                 # every IPO ever seen, so a page stays after it leaves the list
    kept = json.loads(store.read_text()) if store.exists() else {}
    links = {}                                # name used by the home page -> page folder
    for r in feed["ipos"]:
        s = slug(r["name"])
        old = kept.get(s)
        if old and abs((dt.date.fromisoformat(r["open"]) - dt.date.fromisoformat(old["open"])).days) > 60:
            s, old = f"{s}-{r['open'][:7]}", kept.get(f"{s}-{r['open'][:7]}")     # a later issue of the same company
        row = {**{k: v for k, v in (old or {}).items() if v is not None and k not in BANNED}, **{k: v for k, v in r.items() if v is not None and k not in BANNED}}
        row["slug"] = s
        same = old and {k: v for k, v in old.items() if k != "at"} == {k: v for k, v in row.items() if k != "at"}
        row["at"] = old["at"] if same else feed["updated"]
        kept[s] = row
        links[re.sub(r"[^a-z0-9]+", "-", f"{r['name']}-{r['open']}".lower())] = s
    kept = {s: {k: v for k, v in r.items() if k not in BANNED} for s, r in kept.items()}
    GONE.clear()
    GONE.update(set(kept) - set(links.values()))
    companies = json.loads((ROOT / "companies.json").read_text())
    for s, co in companies.items():
        p = co.get("logo") or ""
        if p.startswith("/logos/") and (ROOT / p[1:]).is_file():
            LOGOS[s] = [p, 1 if co.get("dark") else 0]
    (out / "logos.json").write_text(json.dumps(LOGOS, separators=(",", ":"), sort_keys=True))
    css = HOME[HOME.index("<style>") + 7:HOME.index("</style>")] + EXTRA
    chrome = {"logo": re.search(r"LOGO='(<svg.*?</svg>)'", HOME, re.S).group(1),
              "more": lambda r: others(r, kept),
              "share": lambda r: share_image(r, out / r["slug"]),
              "v": format(sum((i + 1) * ord(ch) for i, ch in enumerate(css + JS)) % 16 ** 8, "x")}
    (out / "page.css").write_text(css)
    (out / "share").mkdir(exist_ok=True)
    chrome["cards"] = {name: draw(dates_card(kept, title), out / "share", name) for name, title in (
        ("home", "IPO list India"), ("allotment", "IPO allotment status"), ("calendar", "IPO calendar"), ("upcoming", "Upcoming IPOs"), ("sme", "SME IPOs"), ("subscription", "IPO subscription status"))}
    (out / "page.js").write_text(JS)
    (out / "index.html").write_text(TO_HOME)
    for s, r in kept.items():
        (out / s).mkdir(exist_ok=True)
        (out / s / "index.html").write_text(review_page(page(r, companies.get(s, {}), chrome), r, s))
    (out / "calculator").mkdir(exist_ok=True)
    (out / "calculator" / "index.html").write_text(calculator(kept, chrome))
    (out / "calendar").mkdir(exist_ok=True)
    (out / "calendar" / "index.html").write_text(calendar(kept, chrome))
    (out / "allotment").mkdir(exist_ok=True)
    (out / "allotment" / "index.html").write_text(allotment(kept, companies, chrome))
    (out / "subscription").mkdir(exist_ok=True)
    (out / "subscription" / "index.html").write_text(subscription(kept, chrome))
    for key in ("upcoming", "sme"):
        (out / key).mkdir(exist_ok=True)
        (out / key / "index.html").write_text(list_page(kept, chrome, key))
    store.write_text(json.dumps(kept, ensure_ascii=False, indent=0, sort_keys=True) + "\n")
    (out / "pages.json").write_text(json.dumps(links, separators=(",", ":"), sort_keys=True))
    home = re.sub(r"<!--list-->.*?<!--/list-->", lambda _: f"<!--list-->{home_list(kept)}<!--/list-->", HOME, flags=re.S)
    (ROOT / "index.html").write_text(re.sub(r'<meta property="og:image".*', lambda _: picture(chrome, "home"), home, count=1))
    (ROOT / "llms.txt").write_text(llms(kept))
    urls = [f"{SITE}/"] + [f"{SITE}/{p}/" for p in INFO] + [f"{SITE}/ipo/calculator/", f"{SITE}/ipo/allotment/", f"{SITE}/ipo/calendar/", f"{SITE}/ipo/upcoming/", f"{SITE}/ipo/sme/", f"{SITE}/ipo/subscription/"] + [f"{SITE}/ipo/{s}/" for s in sorted(kept)]
    urls += [f"{SITE}/blog/"] + [f"{SITE}/blog/{p.parent.name}/" for p in sorted(ROOT.glob("blog/*/index.html"))]
    changed = lastmod(urls)
    (ROOT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                                      + "".join(f"<url><loc>{u}</loc><lastmod>{changed[u]}</lastmod></url>" for u in urls) + "</urlset>\n")
    print("pages", len(kept))
    import menu
    menu.apply()


if __name__ == "__main__":
    main()
