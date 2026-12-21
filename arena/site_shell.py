"""Builds the one-link site for claude.ai (build/site/): a shell page whose menu stays on top and shows the
chosen report in a frame below it. Clicking only swaps the frame, so the menu works even where the viewer
does not let a page move to another file. On GitHub Pages the plain docs/ pages are used as they are.

    python3 -m arena.site_shell      -> build/site/{index.html (shell), live.html, summary.html, ...}
"""
import os
import re
import shutil

from .summary_art import icon, sprite
from .toon_style import CORE, EXTRA, FONTS, MOTION

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(HERE, "docs")
OUT = os.path.join(HERE, "build", "site")

# hash name, file in the site, file in docs/, icon, label
VIEWS = [("live", "live.html", "index.html", "i-live", "สด"),
         ("summary", "summary.html", "summary.html", "i-book", "สรุป"),
         ("dashboard", "arena.html", "arena.html", "i-team", "แดชบอร์ด"),
         ("manager", "manager.html", "manager.html", "i-watch", "หัวหน้า"),
         ("backtest", "backtest.html", "backtest.html", "i-cal", "Backtest 2 ปี"),
         ("replay", "replay.html", "replay.html", "i-clock", "ย้อนหลัง 3 เดือน")]

# added to every page shown inside the frame: hide its own site menu, and send menu/footer clicks up to the shell
IN_FRAME = """<style>.inframe nav.top:not(.sec){display:none}</style>
<script>{if(self!==top){document.documentElement.classList.add('inframe');
const go={'index.html':'live','summary.html':'summary','arena.html':'dashboard','manager.html':'manager','backtest.html':'backtest','replay.html':'replay','live.html':'live'};
document.addEventListener('click',e=>{const a=e.target.closest('a[href]');if(!a)return;const v=go[a.getAttribute('href')];
if(v){e.preventDefault();parent.postMessage({view:v},'*')}});}}</script>"""


def shell(default="live"):
    tabs = "".join(f'<a href="#{v}" data-v="{v}">{icon(ic)}{label}</a>' for v, _, _, ic, label in VIEWS)
    files = ",".join(f'{v}:"{f}"' for v, f, _, _, _ in VIEWS)
    return f"""<!DOCTYPE html>
<html lang="th"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>สนามแข่งทีมเทรดทอง</title>
<meta name="claude:search" content="เว็บรวมสนามแข่งทีมเทรดทองแบบจำลอง: เมนูด้านบนสลับดูหน้าสด สรุป แดชบอร์ด รายงานหัวหน้า ผล backtest 2 ปี และย้อนหลัง 3 เดือน. สไตล์การ์ตูน พื้นครีม สีทอง ตัวมาสคอตประจำทีม. คล้าย leaderboard หรือพอร์ตเทรดจำลอง.">
{FONTS}
<style>
{CORE}
{EXTRA}
html,body{{height:100%}}body{{display:flex;flex-direction:column;overflow:hidden}}
nav.top{{flex:none;position:static}}
nav.top a[aria-current=page]{{background:var(--gold);color:#2B2118}}
#view{{flex:1;width:100%;border:0;display:block;background:var(--bg)}}
{MOTION}
</style></head><body>
{sprite(extra=True)}
<nav class="top" aria-label="หน้าในเว็บนี้"><div class="w">{tabs}</div></nav>
<iframe id="view" title="หน้าที่เลือก"></iframe>
<script>{{
const F={{{files}}}, fr=document.getElementById('view'), tabs=[...document.querySelectorAll('nav.top a')];
const theme=()=>{{try{{const d=fr.contentDocument.documentElement,t=document.documentElement.dataset.theme;
 if(t)d.dataset.theme=t;else delete d.dataset.theme}}catch(e){{}}}};
function show(v){{if(!F[v])v='{default}';
 tabs.forEach(a=>a.dataset.v===v?a.setAttribute('aria-current','page'):a.removeAttribute('aria-current'));
 if(!fr.src.endsWith(F[v]))fr.src=F[v];
 const a=tabs.find(a=>a.dataset.v===v);a&&a.scrollIntoView({{block:'nearest',inline:'nearest'}});}}
tabs.forEach(a=>a.addEventListener('click',e=>{{e.preventDefault();const v=a.dataset.v;
 if(location.hash!=='#'+v){{try{{history.replaceState(null,'','#'+v)}}catch(_){{}}}}show(v)}}));
addEventListener('message',e=>{{if(e.source===fr.contentWindow&&e.data&&F[e.data.view]){{
 try{{history.replaceState(null,'','#'+e.data.view)}}catch(_){{}}show(e.data.view)}}}});
addEventListener('hashchange',()=>show(location.hash.slice(1)));
fr.addEventListener('load',theme);
new MutationObserver(theme).observe(document.documentElement,{{attributes:true,attributeFilter:['data-theme']}});
show(location.hash.slice(1));
}}</script>
</body></html>"""


def build():
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(shell())
    for _, f, src, _, _ in VIEWS:
        with open(os.path.join(DOCS, src), encoding="utf-8") as fh:
            s = fh.read()
        s = re.sub(r"</body>\s*</html>\s*$", IN_FRAME + "\n</body></html>", s, count=1)
        with open(os.path.join(OUT, f), "w", encoding="utf-8") as fh:
            fh.write(s)
    shutil.copy(os.path.join(DOCS, "live.json"), OUT)
    for v, *_ in VIEWS:                      # index pages that open on another view, for the older single-page links
        with open(os.path.join(OUT, f"start-{v}.html"), "w", encoding="utf-8") as fh:
            fh.write(shell(v))
    return OUT


if __name__ == "__main__":
    print(build())
