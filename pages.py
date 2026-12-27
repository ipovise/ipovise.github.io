"""Writes the help and legal pages (about/, privacy/, ...) and 404.html. Run after editing: python3 pages.py"""
import re

import build

UPDATED = "25 December 2026"
HELP = "https://t.me/marketmiint?direct"
# the longer line Google shows under each title
SEO = {
    "about": "About ipovise: a free list of mainboard and SME IPOs in India, where its figures come from and how often they are refreshed.",
    "how-to-apply": "How to apply for an IPO in India with UPI in five steps: what you need, approving the money block, checking allotment and listing day.",
    "disclaimer": "ipovise is not SEBI registered and gives no IPO advice. Read the risks and check every figure in the prospectus before you apply.",
    "privacy": "ipovise has no account, form, advertising or cookies. See what visit counting and hosting services receive and what stays on your device.",
    "terms": "Terms of use for ipovise: free to read for your own use, no bulk copying, and figures and company facts only, not IPO advice.",
    "contact": "Contact ipovise on Telegram with questions or to report a wrong IPO figure. We never ask for your UPI PIN, OTP or password.",
}


def a(u, t):
    ext = ' target="_blank" rel="noopener"' if u.startswith("http") else ""
    return f'<a href="{u}"{ext}>{t}</a>'


PAGES = {
    "about": ("About ipovise", "What this site is and where its figures come from", [
        ("One list of IPOs", "ipovise lists mainboard and SME IPOs in India. You can see when each one opens and closes, its price, its lot size, how much it wants to raise, and its allotment and listing dates."),
        ("Where the figures come from", "Dates, price, lot size, quota and subscription come from the stock exchange. We refresh them about every two hours, from 6 AM to 10 PM India time. We add the company details the exchange doesn't publish ourselves."),
        ("How reviews are made", "We write reviews only for upcoming IPOs, so some IPOs don't have one. Business, profit, use of money and risk come from the company's prospectus. Software helps us draft the reviews, so please check the important figures against the prospectus yourself."),
        ("Found a wrong figure?", f"Tell us on the {a('/contact/', 'Contact page')}. Include the IPO name and the figure. We will never ask for your UPI PIN, OTP or password."),
        ("Free to use", "Everything here is free to read. There is no sign-up and no paid section."),
        ("No recommendations", "We don't tell you to apply for or avoid any IPO. We put the figures in one place so you can decide. ipovise is not SEBI registered. " + a('/disclaimer/', 'Read the disclaimer') + "."),
    ]),
    "how-to-apply": ("How to apply for an IPO", "From application to listing, in five steps", [
        ("What you need", "A PAN, a demat account with a broker, and a bank account linked to UPI, in your own name."),
        ("Apply", "Open the IPO section in your broker's app, pick the IPO, choose how many lots you want, enter your UPI ID and submit. Some banks also let you apply through net banking. Make only one application per PAN."),
        ("Approve the money block", "Your UPI app will send a request. Approve it by 5:00 PM on the closing day. The money stays in your account, but it is blocked."),
        ("Check your allotment", "On the allotment date, open the registrar's page and search with your PAN. Each IPO page on ipovise names its registrar. If you get no shares, the blocked money is released."),
        ("Listing day", "Allotted shares reach your demat account before listing. You can sell or keep them once trading starts."),
    ]),
    "disclaimer": ("Disclaimer", "Read this before you apply for any IPO", [
        ("We are not SEBI registered", "ipovise is not registered with SEBI as a research analyst or investment adviser. Nothing on this site is a recommendation or advice to buy, sell or apply."),
        ("You can lose money", "Shares can list below the issue price. Demand figures and past listing results do not tell you what the next IPO will do."),
        ("Check the figures", "Figures can change, arrive late or be wrong. Read the prospectus before you apply."),
        ("Your decision", "You decide whether to apply. ipovise is not responsible for a loss that follows from using this site."),
        ("No link with the exchanges", "ipovise is not connected with or approved by SEBI, NSE, BSE, any company or any registrar. Their names belong to them."),
    ]),
    "privacy": ("Privacy policy", "What is stored, and where", [
        ("No sign-up on this site", "The website has no account, no form and no advertising, and it sets no cookies."),
        ("Visit counting", "We use Cloudflare Web Analytics to count page views and see which websites visitors come from. It sets no cookies. When a page loads, Cloudflare receives your IP address and browser details."),
        ("Saved on your device", "Your light or dark choice and your list filters are kept in your own browser. Clearing the browser's site data removes them."),
        ("Other services", "The site is hosted on GitHub Pages, its data file is read from GitHub and its fonts from Google Fonts. Some company logos load from other websites. These services can see your IP address and browser type."),
        ("If you message us", f"Messages you send us on Telegram are used only to answer you. To have them removed, {a(HELP, 'ask us on Telegram')}. We do not sell your data."),
    ]),
    "terms": ("Terms of use", "By using ipovise you agree to these", [
        ("Using the site", "The site is free to read for your own use. Do not copy it in bulk."),
        ("No advice", "The site gives figures and company facts. It does not recommend any IPO."),
        ("Changes", "Features and these terms can change."),
        ("Also read", f"The {a('/disclaimer/', 'disclaimer')} is part of these terms."),
    ]),
    "contact": ("Contact", "We answer on Telegram", [
        ("Questions and corrections", f"{a(HELP, 'Message us on Telegram')}. If a figure looks wrong, send us the IPO name and what it should say."),
        ("Stay safe", "Never share your UPI PIN, OTP, password or demat login with anyone. We will never ask for them."),
    ]),
    "404": ("Page not found", "That address has nothing on it", [
        ("Go to the list", f"{a('/', 'See all IPOs')}."),
    ]),
}

STYLE = """main{padding-bottom:40px}.banner{background:#1d1f23;color:#fff;margin:0 calc(50% - 50vw);padding:30px max(24px,calc(50vw - 596px))}.banner h1{font-size:clamp(28px,6vw,40px)}.banner p{color:#3ddc84;margin-top:4px}
.pts{list-style:none;margin-top:16px}.pts li{display:grid;grid-template-columns:70px 260px minmax(0,1fr);gap:8px 20px;border-top:1px solid var(--line);padding:20px 0}.pts li:first-child{border-top:0}.pts b{font:600 28px/1 var(--mono);color:var(--strong)}.pts h2{color:var(--ink);margin:0;font-size:17px}.pts p{max-width:68ch}.pts a{overflow-wrap:anywhere}
@media(max-width:760px){main{padding:0 16px 32px}.banner{padding-left:16px;padding-right:16px}.pts li{grid-template-columns:44px minmax(0,1fr)}.pts b{font-size:20px}.pts p{grid-column:1/-1}}"""

MODE = """<script>document.querySelectorAll('[data-mode]').forEach(b=>{const set=()=>document.querySelectorAll('[data-mode]').forEach(x=>x.setAttribute('aria-pressed',x.dataset.mode===document.documentElement.dataset.theme));
b.onclick=()=>{document.documentElement.dataset.theme=b.dataset.mode;try{localStorage.setItem('ipowise.theme',b.dataset.mode)}catch(e){}set()};set()})</script>"""


def render(key, logo, v):
    title, sub, points = PAGES[key]
    meta = '<meta name="robots" content="noindex">' if key == "404" else f'<link rel="canonical" href="{build.SITE}/{key}/">'
    items = "".join(f"<li><b>{i:02d}</b><h2>{t}</h2><p>{p}</p></li>" for i, (t, p) in enumerate(points, 1))
    share = "" if key == "404" else (
        f'<meta property="og:type" content="website"><meta property="og:site_name" content="ipovise"><meta property="og:title" content="{title} | ipovise">'
        f'<meta property="og:description" content="{SEO[key]}"><meta property="og:url" content="{build.SITE}/{key}/">'
        f'<meta property="og:image" content="{build.SITE}/ipo/share/home.png"><meta property="og:image:width" content="1200">'
        '<meta property="og:image:height" content="630"><meta name="twitter:card" content="summary_large_image">\n')
    stamp = f'<p class="stamp">Last updated {UPDATED}</p>' if key in ("disclaimer", "privacy", "terms") else ""
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title} | ipovise</title>
<meta name="description" content="{SEO.get(key, sub + '.')}">{meta}
{share}<link rel="icon" href="/favicon-32.png" sizes="32x32" type="image/png"><link rel="icon" href="/favicon.svg" type="image/svg+xml"><link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link href="https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet">
{build.THEME}<link rel="stylesheet" href="/ipo/page.css?v={v}"><style>{STYLE}</style></head>
<body><main>
<header><a class="brand" href="/">{logo}</a><div class="right"><a href="/">All IPOs</a><div class="mode" role="group" aria-label="Page colours"><button data-mode="light">Light</button><button data-mode="dark">Dark</button></div></div></header>
<div class="banner"><h1>{title}</h1><p>{sub}</p></div>
<ol class="pts">{items}</ol>{stamp}
</main>{build.FOOTER}{MODE}</body></html>
"""


def main():
    logo = re.search(r"LOGO='(<svg.*?</svg>)'", build.HOME, re.S).group(1)
    v = re.search(r"page\.css\?v=(\w+)", next((build.ROOT / "ipo").glob("*/index.html")).read_text()).group(1)
    for key in PAGES:
        path = build.ROOT / ("404.html" if key == "404" else f"{key}/index.html")
        path.parent.mkdir(exist_ok=True)
        path.write_text(render(key, logo, v))
    print("wrote", len(PAGES))
    import menu
    menu.apply()


if __name__ == "__main__":
    main()
