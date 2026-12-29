"""Writes the blog: blog/index.html (the list) and blog/<slug>/index.html for each post.
Run after editing POSTS: python3 blog.py"""
import re

import build
import pages

UPDATED = "27 December 2026"

POSTS = [
    {
        "slug": "what-is-an-ipo",
        "title": "What is an IPO?",
        "date": "27 Dec 2026",
        "tag": "Guide",
        "summary": "How a company sells shares to the public for the first time, and what that means for you as an investor.",
        "body": [
            "An IPO, or initial public offering, is the first time a private company sells its shares to the public. After the IPO, anyone can buy and sell those shares on a stock exchange such as NSE or BSE.",
            "Companies raise money this way to grow, repay loans or let early investors sell some of their stake. The company and its bankers set a price band, and investors bid within it.",
            "IPOs in India come in two kinds. Mainboard IPOs are for larger companies. SME IPOs are for smaller companies and have their own rules and lot sizes.",
            "Every IPO comes with a prospectus, called the RHP once it is final. It lists the business, the risks, the use of the money and the financial figures. Read it before you apply.",
            "An IPO is not a guarantee of profit. Shares can list above or below the issue price, and past results do not tell you what the next IPO will do.",
        ],
        "facts": [
            ("Who sells", "The company, and sometimes its existing shareholders"),
            ("Where it trades", "NSE or BSE, after listing"),
            ("Price", "Set as a band in the prospectus"),
        ],
    },
]

STYLE = """main{padding-bottom:40px}.bloghead{margin:0 calc(50% - 50vw);padding:36px max(24px,calc(50vw - 596px)) 28px;border-bottom:1px solid var(--line)}.bloghead h1{margin:0;font-size:clamp(30px,6vw,40px);letter-spacing:-.02em}.bloghead p{color:var(--mute);margin-top:8px;font-size:16px}
.posts{list-style:none;margin-top:16px}.posts li{display:grid;grid-template-columns:90px minmax(0,1fr);gap:8px 20px;border-top:1px solid var(--line);padding:20px 0}.posts li:first-child{border-top:0}.posts b{font:600 22px/1 var(--mono);color:var(--strong)}.posts span{display:block;font-size:12px;color:var(--mute)}.posts h2{margin:0;font-size:18px}.posts h2 a{color:var(--ink)}.posts p{max-width:68ch;margin:4px 0 0}
.post{margin-top:20px;max-width:720px}.post .tag{font-size:12px;font-weight:700;text-transform:uppercase;letter-spacing:.05em;color:var(--strong)}.post h1{margin:6px 0 4px;font-size:30px}.post .meta{color:var(--mute);font-size:14px}.post p{margin:14px 0}
.facts{border:1px solid var(--line);border-radius:12px;padding:14px 16px;margin:18px 0;display:grid;gap:4px}.facts div{display:flex;justify-content:space-between;gap:12px;border-bottom:1px solid var(--line);padding:6px 0;font-size:15px}.facts div:last-child{border-bottom:0}.facts b{text-align:right}
.disc{font-size:13px;color:var(--mute)}
@media(max-width:760px){main{padding:0 16px 32px}.bloghead{padding-left:16px;padding-right:16px}.posts li{grid-template-columns:1fr}}"""


def header(logo):
    return (f'<header><a class="brand" href="/">{logo}</a><div class="right"><a href="/">All IPOs</a>'
            '<div class="mode" role="group" aria-label="Page colours"><button data-mode="light">Light</button><button data-mode="dark">Dark</button></div></div></header>')


def head(title, desc, canonical, v):
    return (f'<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{title} | ipovise</title><meta name="description" content="{desc}"><link rel="canonical" href="{canonical}">'
            '<meta property="og:type" content="website"><meta property="og:site_name" content="ipovise">'
            f'<meta property="og:title" content="{title} | ipovise"><meta property="og:description" content="{desc}"><meta property="og:url" content="{canonical}">'
            f'<meta property="og:image" content="{build.SITE}/ipo/share/home.png"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta name="twitter:card" content="summary_large_image">'
            '<link rel="icon" href="/favicon-32.png" sizes="32x32" type="image/png"><link rel="icon" href="/favicon.svg" type="image/svg+xml"><link rel="apple-touch-icon" href="/apple-touch-icon.png">'
            '<link href="https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet">'
            f'{build.THEME}<link rel="stylesheet" href="/ipo/page.css?v={v}"><style>{STYLE}</style></head>')


def listing(logo, v):
    items = "".join(
        f'<li><div><b>{p["date"].split()[0]}</b><span>{p["date"].split(maxsplit=1)[1]}</span></div>'
        f'<div><span>{p["tag"]}</span><h2><a href="/blog/{p["slug"]}/">{p["title"]}</a></h2><p>{p["summary"]}</p></div></li>'
        for p in POSTS)
    return (head("Blog", "Plain guides on IPOs in India: what they are, how to apply and how allotment works.", f"{build.SITE}/blog/", v)
            + f'<body><main>{header(logo)}<div class="bloghead"><h1>Blog</h1><p>Guides on IPOs in India. Last updated {UPDATED}.</p></div>'
            f'<ol class="posts">{items}</ol></main>{build.FOOTER}{pages.MODE}</body></html>\n')


def post(p, logo, v):
    rows = "".join(f"<div><span>{k}</span><b>{val}</b></div>" for k, val in p["facts"])
    paras = "".join(f"<p>{t}</p>" for t in p["body"])
    url = f"{build.SITE}/blog/{p['slug']}/"
    return (head(p["title"], p["summary"], url, v)
            + f'<body><main>{header(logo)}<article class="post"><span class="tag">{p["tag"]}</span><h1>{p["title"]}</h1>'
            f'<p class="meta">By the ipovise team · Last updated {p["date"]}</p>'
            f'<div class="facts">{rows}</div>{paras}'
            '<p class="disc">Information only, not investment advice. ipovise is not SEBI registered. Check the prospectus before you apply. '
            'Related: <a href="/how-to-apply/">How to apply for an IPO</a>.</p></article></main>'
            f'{build.FOOTER}{pages.MODE}</body></html>\n')


def main():
    logo = re.search(r"LOGO='(<svg.*?</svg>)'", build.HOME, re.S).group(1)
    v = re.search(r"page\.css\?v=(\w+)", next((build.ROOT / "ipo").glob("*/index.html")).read_text()).group(1)
    (build.ROOT / "blog").mkdir(exist_ok=True)
    (build.ROOT / "blog" / "index.html").write_text(listing(logo, v))
    for p in POSTS:
        d = build.ROOT / "blog" / p["slug"]
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(post(p, logo, v))
    print("wrote blog with", len(POSTS), "post")
    import menu
    menu.apply()


if __name__ == "__main__":
    main()
