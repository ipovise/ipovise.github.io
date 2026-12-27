#!/usr/bin/env python3
"""Opens every page in headless Chrome at phone, tablet and desktop widths and fails on broken layout:
a box whose content spills out of it, boxes drawn on top of each other, sideways scroll, a repeated id,
a button jammed against text, a link that looks like plain text, or, on a desktop, a page narrower than
the site width (1240px).

    python3 check.py               every page
    python3 check.py ipo/calculator   only pages whose path contains this
"""
import functools
import http.server
import json
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WIDTHS = (375, 768, 1024, 1280, 1440, 1710)

HARNESS = """<!DOCTYPE html><meta charset=utf-8><body><script>
const PAGES=%s,WIDTHS=%s;
const name=e=>e.tagName.toLowerCase()+(e.id?'#'+e.id:'')+(typeof e.className==='string'&&e.className?'.'+e.className.trim().split(/\\s+/)[0]:'');
function look(d,w){const W=d.defaultView,bad=[],seen=e=>e.getClientRects().length&&W.getComputedStyle(e).visibility!=='hidden';
 for(const e of d.querySelectorAll('section,.c,.now,.strip>div,details,footer')){if(!seen(e)||W.getComputedStyle(e).overflow!=='visible')continue;
  const h=e.scrollHeight-e.clientHeight,x=e.scrollWidth-e.clientWidth;
  if(h>2)bad.push(name(e)+': content spills '+h+'px below its box');if(x>2)bad.push(name(e)+': content spills '+x+'px past its right side')}
 for(const p of d.querySelectorAll('main,.one')){const k=[...p.children].filter(e=>seen(e)&&!/absolute|fixed|sticky/.test(W.getComputedStyle(e).position));
  for(let i=1;i<k.length;i++){const a=k[i-1].getBoundingClientRect(),b=k[i].getBoundingClientRect();
   if(Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top)>2&&Math.min(a.right,b.right)-Math.max(a.left,b.left)>2)bad.push(name(k[i-1])+' and '+name(k[i])+' overlap')}}
 for(const e of d.querySelectorAll('details'))e.open=true;
 // a filled button needs air around it: nothing in the same box may sit closer than 8px above or below
 for(const a of d.querySelectorAll('main a,main button')){const s=W.getComputedStyle(a);
  if(!seen(a)||/rgba\\(.*, 0\\)|transparent/.test(s.backgroundColor)||parseFloat(s.paddingLeft)<12)continue;
  const r=a.getBoundingClientRect(),box=a.closest('section,details,.c,main'),t=d.createTreeWalker(box,4);
  for(let n=t.nextNode();n;n=t.nextNode()){if(!n.textContent.trim()||a.contains(n)||!seen(n.parentElement)||n.parentElement.offsetWidth===1)continue;   // 1px wide: for screen readers only
   const g=d.createRange();g.selectNodeContents(n);
   const hit=[...g.getClientRects()].find(q=>Math.min(q.right,r.right)-Math.max(q.left,r.left)>2&&Math.max(q.top-r.bottom,r.top-q.bottom)<8);
   if(hit){bad.push(name(box)+': button "'+a.textContent.trim()+'" is jammed against "'+n.textContent.trim().slice(0,30)+'"');break}}}
 // a link inside a sentence or note must look like one: black or grey without an underline does not
 const grey=c=>{const v=c.match(/[0-9.]+/g).slice(0,3).map(Number);return Math.max(...v)-Math.min(...v)<40};
 for(const a of d.querySelectorAll('main section p a,main .pan p a')){const s=W.getComputedStyle(a);
  if(seen(a)&&s.textDecorationLine==='none'&&grey(s.color)&&/rgba\\(.*, 0\\)|transparent/.test(s.backgroundColor)&&!parseFloat(s.borderTopWidth))
   bad.push(name(a.closest('section,details'))+': link "'+a.textContent.trim().slice(0,40)+'" looks like plain text')}
 // desktop: every page fills the same column, 1240px or the room beside the menu; measured on what is drawn, not on <main>
 const menu=d.querySelector('.ipomenu');
 if(menu&&w>=960){const col=W.matchMedia('(hover:none)').matches?212:60;   // no mouse (a touch screen, or the check running online): the menu stays open
  const want=Math.min(1240,w-col);
  const k=[...d.querySelectorAll('main *')].filter(e=>seen(e)&&!/absolute|fixed/.test(W.getComputedStyle(e).position)&&!e.closest('header,.banner,.bloghead,.scroll,.chips')&&!(d.body.classList.contains('review')&&(e.matches('.cover,.chap,nav')||e.querySelector('.wrap')))   /* full-width bands */).map(e=>e.getBoundingClientRect()).filter(r=>r.width);
  const got=k.length?Math.round(Math.max(...k.map(r=>r.right))-Math.min(...k.map(r=>r.left))):0;
  if(got<want-70||got>want+2)bad.push('content is '+got+'px wide, the site width here is '+want+'px');
  const foot=d.querySelector('body>footer>*'),left=k.length?Math.min(...k.map(r=>r.left)):0;
  if(foot&&Math.abs(foot.getBoundingClientRect().left-left)>40)bad.push('footer starts '+Math.round(foot.getBoundingClientRect().left-left)+'px away from the page content')
  // the header's logo and right-hand links line up with the two edges of the content
  const head=d.querySelector('body>header,main>header,.bloghead'),h=head?[...head.querySelectorAll('*')].filter(e=>seen(e)&&!e.children.length||e.matches('.brand')&&seen(e)).map(e=>e.getBoundingClientRect()).filter(r=>r.width):[];
  if(h.length&&k.length){const l=Math.round(Math.min(...h.map(r=>r.left))-left),r=Math.round(Math.max(...k.map(r=>r.right))-Math.max(...h.map(r=>r.right)));
   if(Math.abs(l)>40)bad.push('header starts '+l+'px away from the page content');
   if(head.querySelector('.right')&&Math.abs(r)>40)bad.push('header links end '+r+'px short of the page content')}
  // a full-width band must stop at the menu (10px spare: 100vw counts the scrollbar, which puts half of it under the menu)
  for(const e of d.querySelectorAll('header,.banner,.bloghead'))if(seen(e)&&e.getBoundingClientRect().left<menu.getBoundingClientRect().right-10)bad.push(name(e)+': slides '+Math.round(menu.getBoundingClientRect().right-e.getBoundingClientRect().left)+'px under the side menu')
  for(const e of d.querySelectorAll('main .post')){const x=e.getBoundingClientRect().width;if(x<want-70)bad.push(name(e)+': only '+Math.round(x)+'px of '+want+'px')}
  if(menu.getBoundingClientRect().width>61&&W.matchMedia('(hover:hover)').matches&&!menu.matches(':hover'))bad.push('side menu is not closed to icons')}
 const s=d.documentElement.scrollWidth-w;if(s>1)bad.push('page scrolls sideways by '+s+'px');
 const ids={};for(const e of d.querySelectorAll('[id]'))ids[e.id]=(ids[e.id]||0)+1;
 for(const i in ids)if(ids[i]>1)bad.push('id "'+i+'" is used '+ids[i]+' times');
 return bad}
(async()=>{const out=[];let n=0;
 await Promise.all(WIDTHS.map(async w=>{const f=document.createElement('iframe');f.style.cssText='border:0;height:900px;width:'+w+'px';document.body.append(f);
  for(const p of PAGES){const ok=await new Promise(done=>{const t=setTimeout(()=>done(false),15000);f.onload=()=>{clearTimeout(t);done(true)};f.src=p});
   const d=f.contentDocument;if(!d||!d.querySelector('main')){out.push([p,w,'did not load']);continue}
   await Promise.race([d.fonts.ready,new Promise(r=>setTimeout(r,2000))]);await new Promise(r=>setTimeout(r,100));
   for(const b of look(d,d.documentElement.clientWidth))out.push([p,w,b]);n++;
   fetch('/__at__?'+w+p)}
  f.remove()}));
 await fetch('/__done__',{method:'POST',body:JSON.stringify({n,out})})})();
</script>"""


def main():
    want = sys.argv[1] if len(sys.argv) > 1 else ""
    pages = ["/" + p.parent.relative_to(ROOT).as_posix().lstrip(".") for p in sorted(ROOT.rglob("index.html"))
             if "<main" in p.read_text()]     # redirect pages have no <main>
    pages = [p if p.endswith("/") else p + "/" for p in pages]
    pages = [p for p in pages if want in p]
    if not pages:
        sys.exit(f"no page matches {want!r}")
    chrome = next((c for c in (shutil.which("google-chrome"), "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
                   if c and Path(c).exists()), None)
    if not chrome:
        sys.exit("Google Chrome was not found, so nothing was checked")
    result, finished = {}, threading.Event()

    class Server(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            if self.path.startswith("/__at__"):
                self.send_response(204)
                return self.end_headers()
            if self.path != "/__check__":
                return super().do_GET()
            body = (HARNESS % (json.dumps(pages), json.dumps(WIDTHS))).encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self):
            result.update(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            self.send_response(204)
            self.end_headers()
            finished.set()

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Server, directory=str(ROOT)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        # visit counting is blocked so the check does not show up as visitors
        browser = subprocess.Popen([chrome, "--headless=new", "--disable-gpu", "--no-first-run", f"--user-data-dir={profile}",
                                    "--window-size=1800,1000",
                                    "--host-resolver-rules=MAP *.cloudflareinsights.com 0.0.0.0", f"http://127.0.0.1:{server.server_port}/__check__"],
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        finished.wait(900)
        browser.terminate()
        browser.wait(30)
    server.shutdown()
    if not result:
        sys.exit("the check did not finish, so nothing is proven")
    for page, width, what in result["out"]:
        print(f"{page}  at {width}px  {what}")
    print(f"checked {len(pages)} pages at {len(WIDTHS)} widths: {len(result['out'])} problems")
    sys.exit(1 if result["out"] else 0)


if __name__ == "__main__":
    main()
