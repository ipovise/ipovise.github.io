"""Writes the help and legal pages (about/, privacy/, ...) and 404.html. Run after editing: python3 pages.py"""
import re

import build

UPDATED = "23 December 2026"
BOT = "https://t.me/MarketMintJoinBot?start=ipo"
HELP = "https://t.me/marketmiint?direct"


def a(u, t):
    ext = ' target="_blank" rel="noopener"' if u.startswith("http") else ""
    return f'<a href="{u}"{ext}>{t}</a>'


PAGES = {
    "about": ("About ipovise", "What this site is and where its figures come from", [
        ("One list of IPOs", "ipovise shows mainboard and SME IPOs in India: when they open and close, the price, the lot size, how much they are asked for, allotment and listing."),
        ("Where the figures come from", "Dates, price, lot size, quota and subscription come from the stock exchange. They are refreshed about every two hours from 6 AM to 10 PM India time. Company details the exchange does not publish are added by hand."),
        ("The verdict", "Some IPOs carry a verdict such as Apply or Avoid. It is a personal opinion. It is sealed for non-members until the shares list, then shown to everyone."),
        ("Right or wrong", "Verdicts on listed IPOs stay in view beside the price change at listing, including the ones that turned out wrong."),
    ]),
    "how-to-apply": ("How to apply for an IPO", "From application to listing, in five steps", [
        ("What you need", "A PAN, a demat account with a broker, and a bank account with UPI in your own name."),
        ("Apply", "In your broker app open the IPO section, pick the IPO, choose the number of lots, enter your UPI ID and submit. Some banks also let you apply in net banking. Use one application per PAN."),
        ("Approve the money block", "Your UPI app gets a request. Approve it by 5:00 PM on the closing day. The money stays in your account but is blocked."),
        ("Check your allotment", "On the allotment date, open the registrar's page and search with your PAN. Each IPO page on ipovise names the registrar. If you get no shares, the block is released."),
        ("Listing day", "Allotted shares reach your demat account before listing. You can sell or keep them once trading starts."),
    ]),
    "disclaimer": ("Disclaimer", "Read this before you apply for any IPO", [
        ("We are not SEBI registered", "ipovise is not registered with SEBI as a research analyst or investment adviser. A verdict on this site or in its channel is a personal opinion, not advice to buy or sell."),
        ("You can lose money", "Shares can list below the issue price. Demand figures and past listing results do not tell you what the next IPO will do."),
        ("Check the figures", "Figures can change, arrive late or be wrong. Read the prospectus before you apply."),
        ("Your decision", "You decide whether to apply. ipovise is not responsible for a loss that follows from using this site."),
        ("No link with the exchanges", "ipovise is not connected with or approved by SEBI, NSE, BSE, any company or any registrar. Their names belong to them."),
    ]),
    "privacy": ("Privacy policy", "What is stored, and where", [
        ("No sign-up on this site", "The website has no account, no form, no advertising and no visitor tracking, and it sets no cookies."),
        ("Saved on your device", "Your light or dark choice and your list filters are kept in your own browser. Clearing the browser's site data removes them."),
        ("Other services", "The site is hosted on GitHub Pages, its data file is read from GitHub and its fonts from Google Fonts. Some company logos load from other websites. These services can see your IP address and browser type."),
        ("If you buy a plan", "Payment is handled in Telegram. Our bot keeps your Telegram ID, name and username, the plan, its dates and the payment proof you send. It is used to give and end access and to answer you."),
        ("Removing your data", f"To have your bot records removed, {a(HELP, 'message us on Telegram')}. We do not sell your data."),
    ]),
    "terms": ("Terms of use", "By using ipovise you agree to these", [
        ("Using the site", "The site is free to read for your own use. Do not copy it in bulk or publish its verdicts as your own."),
        ("The paid plan", f"A plan opens the verdicts in our private Telegram channel before an IPO closes. It costs ₹499 for 1 month, ₹1,299 for 3 months or ₹3,999 for 12 months, and is bought through {a(BOT, 'our Telegram bot')}."),
        ("Payment and access", "You pay by UPI and send the proof to the bot. Access starts once the payment is checked by hand, so it may not be instant."),
        ("Renewal", "Nothing is charged automatically. The bot reminds you before a plan ends, and access stops on the end date unless you renew."),
        ("Sharing", "A plan is for one person. Do not forward or repost paid verdicts. Access can be removed for doing so."),
        ("Changes", "Prices, features and these terms can change. A change does not alter a plan you have already paid for."),
        ("Also read", f"The {a('/disclaimer/', 'disclaimer')} and the {a('/refunds/', 'refund policy')} are part of these terms."),
    ]),
    "refunds": ("Refund policy", "For the paid Telegram plan", [
        ("No refund after access", "Once you have been given access to the channel, the fee is not refunded, including when you leave early or a verdict turns out wrong."),
        ("Paid twice", "If you paid twice for the same plan, the extra payment is returned."),
        ("Paid but no access", "If we received your money and cannot give you access, it is returned."),
        ("How to ask", f"{a(HELP, 'Message us on Telegram')} with the order code and the UPI reference number."),
    ]),
    "contact": ("Contact", "We answer on Telegram", [
        ("Questions and corrections", f"{a(HELP, 'Message us on Telegram')}. If a figure looks wrong, send the IPO name and what should be there."),
        ("Plans and payments", f"Open {a(BOT, 'the Telegram bot')} to see plans or your subscription."),
        ("Stay safe", "Never send anyone your UPI PIN, OTP, password or demat login. We will not ask for them."),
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
    stamp = f'<p class="stamp">Last updated {UPDATED}</p>' if key in ("disclaimer", "privacy", "terms", "refunds") else ""
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title} | ipovise</title>
<meta name="description" content="{sub}.">{meta}
<link rel="icon" href="/favicon-32.png" sizes="32x32" type="image/png"><link rel="icon" href="/favicon.svg" type="image/svg+xml"><link rel="apple-touch-icon" href="/apple-touch-icon.png">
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


if __name__ == "__main__":
    main()
