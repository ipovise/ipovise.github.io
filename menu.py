"""Adds the side menu (the C4 icon sidebar) to every page: a left column on wide screens,
a row of links at the top on phones. Run by build.py, pages.py and blog.py after they write
their pages, or on its own: python3 menu.py
Each page gets the same block, so a link added here appears everywhere on the next build."""
import re
from pathlib import Path

ROOT = Path(__file__).parent

# (group, path, label, icon drawing on a 24x24 grid, thin line style); a new group name starts a heading
LINKS = [
    ("Markets", "/", "Home", '<path d="M4 10.5 12 4l8 6.500V20H4z"/><path d="M10 20v-5h4v5"/>'),
    ("Markets", "/ipo/upcoming/", "Upcoming IPOs", '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3.5 2"/>'),
    ("Markets", "/ipo/sme/", "SME IPOs", '<path d="M4 9.5 5.5 4.5h13L20 9.500V20H4z"/><path d="M4 9.5h16M9.5 20v-5.500h5V20"/>'),
    ("Markets", "/ipo/calendar/", "Calendar", '<rect x="4" y="5" width="16" height="15" rx="2.5"/><path d="M4 10h16M8.5 3v4M15.5 3v4"/><path d="M8 14h2M14 14h2"/>'),
    ("Markets", "/ipo/allotment/", "Allotment", '<circle cx="12" cy="12" r="8.5"/><path d="m8 12.5 2.8 2.8L16.2 9.500"/>'),
    ("Learn", "/blog/", "Blog", '<rect x="4" y="4" width="16" height="16" rx="2.5"/><path d="M8 9h8M8 12.500h8M8 16h5"/>'),
    ("Learn", "/how-to-apply/", "How to apply", '<rect x="5" y="4.500" width="14" height="16" rx="2.5"/><path d="M9 4.500h6M8.5 10l1.3 1.3L12 9M8.5 15.500l1.300 1.300L12 14.500M14 10.500h2M14 16h2"/>'),
    ("Learn", "/about/", "About", '<circle cx="12" cy="12" r="8.5"/><path d="M12 11v5M12 8v.2"/>'),
    ("Tools", "/ipo/calculator/", "Lot calculator", '<rect x="5" y="3.500" width="14" height="17" rx="2.5"/><path d="M8.5 8h7M8.5 12.500h.2M12 12.500h.2M15.500 12.500h.2M8.5 16.500h.2M12 16.500h.2M15.500 16.500h.2"/>'),
    ("Tools", "/ipo/subscription/", "Subscription status", '<rect x="4" y="4" width="16" height="16" rx="2.5"/><path d="M8.500 16v-4M12 16V8M15.500 16v-6"/>'),
    ("Help", "/contact/", "Contact", '<rect x="3.500" y="5.500" width="17" height="13" rx="2.500"/><path d="m4.500 8 7.500 5.500L19.500 8"/>'),
    ("Help", "/disclaimer/", "Disclaimer", '<path d="M12 4 21 19.500H3z"/><path d="M12 10v4M12 16.700v.2"/>'),
    ("Help", "/privacy/", "Privacy", '<path d="M12 3.500 19 6v6c0 4.300-3 7-7 8.500-4-1.500-7-4.200-7-8.500V6z"/><path d="M12 10.500v4M12 10.500a1 1 0 1 0 .1 0"/>'),
    ("Help", "/terms/", "Terms", '<path d="M6 3.500h8l4.500 4.500v12.500H6z"/><path d="M14 3.500V8h4.500M9 12.500h6M9 16h6"/>'),
]

CSS = """<style id="ipomenu-css">
.ipomenu{display:flex;gap:4px;overflow-x:auto;padding:10px 12px;border-bottom:1px solid #8883;background:inherit}
.ipomenu a{display:flex;align-items:center;gap:8px;white-space:nowrap;padding:8px 10px;border-radius:8px;color:inherit;text-decoration:none;font-size:14px}
.ipomenu a i{display:flex;width:21px;height:21px}
.ipomenu a svg{width:21px;height:21px;fill:none;stroke:currentColor;stroke-width:1.4;stroke-linecap:round;stroke-linejoin:round}
.ipomenu a[aria-current=page]{background:#12b76a;color:#fff;font-weight:700}
.ipomenu h3{display:none}
@media(min-width:960px){
body.hasmenu{display:grid;grid-template-columns:60px minmax(0,1fr)}
body.hasmenu>*:not(.ipomenu):not(script):not(canvas){grid-column:2;min-width:0}
body.hasmenu .ipomenu{grid-column:1;grid-row:1/span 100;position:sticky;top:0;align-self:start;z-index:30;box-sizing:border-box;width:60px;height:100vh;overflow-y:auto;overflow-x:hidden;display:block;padding:18px 8px;border-bottom:0;border-right:1px solid #8883;background:var(--page,var(--bg,#fff));transition:width .18s ease .08s}
body.hasmenu .ipomenu h3{display:block;white-space:nowrap;font-size:11px;text-transform:uppercase;letter-spacing:.06em;opacity:0;margin:16px 8px 6px;font-weight:600}
body.hasmenu .ipomenu h3:first-child{margin-top:0}
body.hasmenu .ipomenu a{display:flex;margin:1px 0;overflow:hidden}
body.hasmenu .ipomenu a i{flex:none}
body.hasmenu .ipomenu a span{opacity:0;transition:opacity .15s}
body.hasmenu .ipomenu:hover,body.hasmenu .ipomenu:has(:focus-visible){width:212px;box-shadow:8px 0 24px #0002}
body.hasmenu .ipomenu:hover h3,body.hasmenu .ipomenu:has(:focus-visible) h3{opacity:.6}
body.hasmenu .ipomenu:hover a span,body.hasmenu .ipomenu:has(:focus-visible) a span{opacity:1}
body.hasmenu>main,body.hasmenu>footer{width:100%!important;max-width:1240px!important;margin-left:auto!important;margin-right:auto!important;box-sizing:border-box}
body.hasmenu>footer{padding-left:24px!important;padding-right:24px!important}
body.hasmenu>header,body.hasmenu>.banner,body.hasmenu>.bloghead{width:100%!important;max-width:none!important;margin-left:0!important;margin-right:0!important;padding-left:max(24px,calc((100% - 1192px)/2))!important;padding-right:max(24px,calc((100% - 1192px)/2))!important;box-sizing:border-box}
body.hasmenu:not(.review) main>header,body.hasmenu main>.banner,body.hasmenu main>.bloghead{margin-left:calc(50% - 50vw + 30px)!important;margin-right:calc(50% - 50vw + 30px)!important;padding-left:max(24px,calc((100vw - 1252px)/2))!important;padding-right:max(24px,calc((100vw - 1252px)/2))!important}
body.hasmenu.review>main{max-width:none!important}
body.hasmenu.review main>header{padding-left:max(16px,calc((100% - 1208px)/2))!important;padding-right:max(16px,calc((100% - 1208px)/2))!important}
body.hasmenu .wrap,body.hasmenu .top,body.hasmenu .after,body.hasmenu .morelive,body.hasmenu .post{max-width:1240px!important}
}
/* no mouse to hover with: a wide touch screen keeps the menu open */
@media(min-width:960px) and (hover:none){
body.hasmenu:not(.review) main>header,body.hasmenu main>.banner,body.hasmenu main>.bloghead{margin-left:calc(50% - 50vw + 106px)!important;margin-right:calc(50% - 50vw + 106px)!important;padding-left:max(24px,calc((100vw - 1404px)/2))!important;padding-right:max(24px,calc((100vw - 1404px)/2))!important}
body.hasmenu{grid-template-columns:212px minmax(0,1fr)}
body.hasmenu .ipomenu{width:212px}
body.hasmenu .ipomenu h3{opacity:.6}
body.hasmenu .ipomenu a span{opacity:1}
}
@media(prefers-reduced-motion:reduce){.ipomenu,.ipomenu a span{transition:none!important}}
</style>"""


def block(current):
    out, group = [], None
    for g, href, label, icon in LINKS:
        if g != group:
            out.append(f"<h3>{g}</h3>")
            group = g
        aria = ' aria-current="page"' if href == current else ""
        out.append(f'<a href="{href}"{aria}><i aria-hidden="true"><svg viewBox="0 0 24 24">{icon}</svg></i><span>{label}</span></a>')
    return '<aside class="ipomenu" aria-label="Site menu">' + "".join(out) + "</aside>"


def apply_to(path, rel):
    text = path.read_text()
    text = re.sub(r'<style id="ipomenu-css">.*?</style>', "", text, flags=re.S)
    text = re.sub(r'<aside class="ipomenu".*?</aside>', "", text, flags=re.S)
    current = "/" + rel.replace("index.html", "").replace("\\", "/")
    if current == "/404.html":
        current = "/404"
    text = text.replace("</head>", CSS + "</head>", 1)
    body = re.search(r"<body[^>]*>", text)
    if not body:
        return False
    tag = body.group(0)
    if "hasmenu" not in tag:
        if re.search(r'\sclass="', tag):
            new = re.sub(r'(\sclass=")', r'\1hasmenu ', tag, count=1)
        else:
            new = tag[:-1] + ' class="hasmenu">'
        tag = new
    text = text[:body.start()] + tag + block(current) + text[body.end():]
    path.write_text(text)
    return True


def apply():
    n = 0
    for path in sorted(ROOT.rglob("*.html")):
        if ".git" in path.parts or "node_modules" in path.parts:
            continue
        rel = path.relative_to(ROOT).as_posix()
        if apply_to(path, rel):
            n += 1
    return n


if __name__ == "__main__":
    print("menu on", apply(), "pages")
