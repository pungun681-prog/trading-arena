"""Shared "toon" look for every page (spec: design/summary_design.md).

CORE: palette tokens (light-dark() + :root[data-theme] overrides), type, cards, sticky nav, gold hero, chips/pills,
team cards, SL-entry-TP ruler and mascot animation. FOOT: footer + link pills. MOTION: prefers-reduced-motion.
summary_page.py embeds these verbatim; the other pages add EXTRA (tables, buttons, notes) on top.
"""

FONTS = """<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Mitr:wght@400;500;600&family=Noto+Sans+Thai+Looped:wght@400;600&display=swap" rel="stylesheet">"""

CORE = """:root{color-scheme:light dark;
--bg:light-dark(#FFF8E7,#1E1A14);--card:light-dark(#FFFFFF,#2A241B);--ink:light-dark(#2B2118,#FFF3DC);--mute:light-dark(#6B5A45,#C9B99E);
--line:light-dark(#2B2118,#0E0B07);--shadow:light-dark(#2B2118,#0E0B07);--hl:light-dark(#0000,#FFFFFF14);
--gold:light-dark(#F4B400,#F6C343);--gold-soft:light-dark(#FFE9A8,#3A3020);--gold-text:light-dark(#8A5A00,#F6C343);
--buy:light-dark(#1A7A40,#6BD495);--buy-bg:light-dark(#DDF3E3,#1F3A28);--sell:light-dark(#B42F25,#FF8F80);--sell-bg:light-dark(#FFE1DB,#45231F);
--wait:light-dark(#2E6DA4,#86BEEB);--wait-bg:light-dark(#DDEBF7,#1E2E3D);--dead:light-dark(#6E665B,#A89F92);--dead-bg:light-dark(#EFEBE4,#332D25);
--dash:color-mix(in srgb,var(--ink) 25%,transparent);--disp:"Mitr",system-ui,sans-serif;--pad:16px}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}.nw{white-space:nowrap}
html{scroll-padding-top:84px;-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.7 "Noto Sans Thai Looped",system-ui,sans-serif;overflow-x:clip}
@media(min-width:900px){body{font-size:17px}:root{--pad:24px}}
.sprite{position:absolute;width:0;height:0;overflow:hidden}
.i{width:20px;height:20px;flex:none;vertical-align:-4px}
a{color:inherit}
:focus-visible{outline:3px solid var(--wait);outline-offset:3px;border-radius:8px}
.w{max-width:1200px;margin:0 auto;padding:0 var(--pad)}
h1,h2,h3,.disp{font-family:var(--disp);font-weight:600}
h2{font-size:24px;line-height:1.4;margin:0 0 4px}h3{font-size:19px;line-height:1.4;margin:0;font-weight:500}
@media(min-width:900px){h2{font-size:30px}h3{font-size:20px}}
.lead{color:var(--mute);margin:0 0 20px;max-width:65ch;font-size:17px}@media(min-width:900px){.lead{font-size:18px}}
.meta{color:var(--mute);font-size:14px;line-height:1.5;margin:10px 0 0}
.up{color:var(--buy)}.dn{color:var(--sell)}.flat{color:var(--mute)}
.num,.money,.bv,.pv,dd,.stat b{font-variant-numeric:tabular-nums}
.card{background:var(--card);border:2.5px solid var(--line);border-radius:20px;box-shadow:4px 4px 0 var(--shadow),inset 0 0 0 1px var(--hl);padding:16px}
section{padding-top:48px}@media(min-width:900px){section{padding-top:64px}}
.sechead{display:flex;gap:12px;align-items:flex-start;margin-bottom:8px}.sechead .i{width:32px;height:32px;margin-top:4px}

/* nav */
nav.top{position:sticky;top:0;z-index:5;background:var(--bg);border-bottom:2px dashed var(--dash)}
nav.top .w{display:flex;gap:8px;overflow-x:auto;padding-top:8px;padding-bottom:8px;scrollbar-width:thin}
nav.top a{flex:none;display:inline-flex;align-items:center;gap:6px;min-height:48px;padding:0 16px;border:2px solid var(--line);border-radius:999px;
background:var(--card);text-decoration:none;font-weight:600;font-size:15px;line-height:1.2}
nav.top a:hover{background:var(--gold-soft)}

/* hero */
.hero{background:var(--gold);color:#2B2118;border-bottom:2.5px solid #2B2118;padding:20px 0 28px}
.hero .top{display:grid;gap:20px}
.sim,.price{--gold-soft:#FFE9A8}.sim{display:inline-flex;align-items:center;gap:6px;border:2px solid #2B2118;border-radius:999px;padding:4px 14px;font-weight:600;font-size:15px;line-height:1.4;background:#FFF8E7}
.hero h1{font-size:clamp(30px,4.5vw,44px);line-height:1.3;margin:12px 0 6px}
.hero .sub{font-size:14px;line-height:1.5;margin:0}
.price{position:relative;background:#fff;color:#2B2118;border:2.5px solid #2B2118;border-radius:20px;box-shadow:4px 4px 0 #2B2118;padding:16px 96px 16px 18px}
.price .lab{display:flex;align-items:center;gap:8px;font-weight:600}.price .lab .i{width:24px;height:24px}
.price b{display:block;font:600 40px/1.15 var(--disp);margin:4px 0}.price small{font-size:14px;color:#6B5A45}
.price .host{position:absolute;right:-6px;top:-22px}
.score{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin-top:20px}
.score .card{padding:12px 14px;border-radius:16px;color:var(--ink)}
.score .ic{display:flex;align-items:center;gap:8px;color:var(--mute);font-size:14px;line-height:1.4}.score .ic .i{width:24px;height:24px;color:var(--ink)}
.score .v{display:flex;align-items:baseline;flex-wrap:wrap;gap:4px 8px;margin-top:2px}.score b{font:600 30px/1.2 var(--disp)}.score small{font-size:14px;color:var(--mute);line-height:1.4}.score .chip{padding:2px 8px;font-size:14px}
@media(min-width:900px){.hero{padding:32px 0 36px}.hero .top{grid-template-columns:minmax(0,3fr) minmax(0,2fr);align-items:end}
.price b{font-size:56px}.price{padding-right:140px}.price .host{width:120px;height:120px;top:-34px;right:-10px}.score{grid-template-columns:repeat(4,minmax(0,1fr))}}

/* chips & pills */
.chip{display:inline-flex;align-items:center;font:600 15px/1.2 "Noto Sans Thai Looped",sans-serif;border:2px solid currentColor;border-radius:999px;padding:5px 12px;white-space:nowrap}
.c-up{color:var(--buy);background:var(--buy-bg)}.c-dn{color:var(--sell);background:var(--sell-bg)}.c-flat{color:var(--mute);background:var(--bg)}
.pill{display:flex;align-items:center;gap:8px;min-height:40px;margin:8px 0 0;padding:6px 14px;border:2px solid currentColor;border-radius:999px;font-weight:600;font-size:15px;line-height:1.4}
.pill .i{width:24px;height:24px}.pill span{color:var(--ink)}.pill b{font-weight:600}
.s-buy{color:var(--buy);background:var(--buy-bg)}.s-sell{color:var(--sell);background:var(--sell-bg)}
.s-wait{color:var(--wait);background:var(--wait-bg)}.s-dead{color:var(--dead);background:var(--dead-bg)}
.counts{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 16px}.counts .pill{margin:0;min-height:36px;padding:4px 12px}
.vchip{display:inline-flex;align-items:center;gap:4px;flex:none;border:2px solid currentColor;border-radius:999px;padding:1px 10px 1px 6px;font-weight:600;font-size:14px;line-height:1.4;white-space:nowrap}
.v-keep{color:var(--buy);background:var(--buy-bg)}.v-watch{color:var(--gold-text);background:var(--gold-soft)}.v-retrain{color:var(--sell);background:var(--sell-bg)}

/* team cards */
.grid{display:grid;gap:16px;grid-template-columns:minmax(0,1fr)}
@media(min-width:600px){.grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(min-width:1024px){.grid.g3{grid-template-columns:repeat(3,minmax(0,1fr))}}
.team{display:flex;flex-direction:column}
.th{display:grid;grid-template-columns:72px minmax(0,1fr);gap:12px;align-items:center;min-height:72px}
.nick{display:flex;flex-wrap:wrap;align-items:center;gap:4px 8px;margin:2px 0 0;color:var(--mute);font-size:15px;line-height:1.5}
.money{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;margin-top:10px}
.money b{font:600 30px/1.2 var(--disp)}.money small{font-size:16px;font-family:"Noto Sans Thai Looped",sans-serif;color:var(--mute);font-weight:400}
@media(min-width:900px){.money b{font-size:32px}}
.money.dead b{text-decoration:line-through;text-decoration-thickness:2px;color:var(--dead)}
.t-dead{background:var(--dead-bg)}
details{margin-top:auto;padding-top:4px}
summary{display:flex;align-items:center;gap:8px;min-height:48px;cursor:pointer;font-weight:600;color:var(--mute);list-style:none;border-radius:12px}
summary::-webkit-details-marker{display:none}summary:hover{color:var(--ink)}
.chev{transition:transform .2s}details[open]>summary .chev{transform:rotate(180deg)}
.dl{margin:0;padding:0 0 4px 20px;font-size:15px;line-height:1.6}.dl li{margin:4px 0}

/* ruler */
.ruler{margin-top:14px;padding-top:12px}
.track{position:relative;display:flex;height:12px;border:2px solid var(--line);border-radius:999px;margin:0 2px}
.track i{display:block;height:100%}.track .lo{background:var(--sell-bg);border-radius:999px 0 0 999px}.track .hi{flex:1;background:var(--buy-bg);border-radius:0 999px 999px 0}
.track .ent{position:absolute;top:-4px;bottom:-4px;width:3px;margin-left:-1.5px;background:var(--ink);border-radius:2px}
.track .now{position:absolute;top:-15px;width:0;height:0;margin-left:-8px;border:8px solid transparent;border-top:10px solid var(--ink);border-bottom:0}
.rl{display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap;margin-top:6px;font-size:14px;line-height:1.5;font-variant-numeric:tabular-nums}
.rl span,.rc{display:inline-flex;align-items:center;gap:4px}.rc{display:flex;justify-content:center;font-size:14px;line-height:1.5;color:var(--mute);font-variant-numeric:tabular-nums}

/* mascots */
.mascot{flex:none;overflow:visible}
.bob{animation:bob 2.4s ease-in-out infinite}@keyframes bob{50%{transform:translateY(-3px)}}
.zz{animation:zz 3s ease-in-out infinite;opacity:0}@keyframes zz{50%{opacity:1;transform:translateY(-2px)}}
.still .bob,.still .zz{animation:none}.still .zz{display:none}"""

FOOT = """/* footer */
footer{margin-top:64px;background:var(--gold-soft);border-top:2.5px solid var(--line);padding:32px 0 40px}
.nextcard{display:grid;grid-template-columns:64px minmax(0,1fr);gap:16px;align-items:start}
.nextcard ul{margin:4px 0 0;padding-left:20px}
.links{display:flex;flex-wrap:wrap;gap:8px;margin:20px 0}
.links a{display:inline-flex;align-items:center;gap:6px;min-height:48px;padding:0 16px;border:2px solid var(--line);border-radius:999px;background:var(--card);font-weight:600;text-decoration:none;box-shadow:3px 3px 0 var(--shadow)}
.links a:active,nav.top a:active{transform:translate(2px,2px);box-shadow:1px 1px 0 var(--shadow)}
.disc{font-size:14px;line-height:1.5;color:var(--mute);margin:0}"""

MOTION = """@media(prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}.zz{opacity:1}}"""

# ---------------------------------------------------------------- shared by the other pages
import html as _html

from .summary_art import icon as _icon, sprite as _sprite

PAGES = [("index.html", "i-live", "สด"), ("summary.html", "i-book", "สรุป"), ("arena.html", "i-team", "แดชบอร์ด"),
         ("manager.html", "i-watch", "หัวหน้า"), ("backtest.html", "i-cal", "Backtest 2 ปี"),
         ("replay.html", "i-clock", "ย้อนหลัง 3 เดือน")]

EXTRA = """
nav.top a[aria-current=page]{background:var(--gold);color:#2B2118;--gold-soft:#FFE9A8}
.hero .pills{display:flex;flex-wrap:wrap;gap:8px;margin-top:12px}
.hp{display:inline-flex;align-items:center;gap:6px;min-height:36px;border:2px solid #2B2118;border-radius:999px;padding:2px 12px;font-weight:600;font-size:14px;line-height:1.4;background:#FFF8E7;color:#2B2118;--gold-soft:#FFE9A8;--buy-bg:#DDF3E3;--sell-bg:#FFE1DB;--wait-bg:#DDEBF7}
.hp.on{background:#DDF3E3;color:#1A7A40}.hp.on span{color:#2B2118}.hp.off{background:#EFEBE4;color:#6E665B}
.dot{display:inline-block;width:10px;height:10px;border-radius:50%;background:currentColor;flex:none}
.on .dot{animation:blink 1.6s infinite}@keyframes blink{50%{opacity:.25}}
.hero .lede{font-size:16px;line-height:1.6;margin:8px 0 0;max-width:70ch}@media(min-width:900px){.hero .lede{font-size:18px}}
section{scroll-margin-top:72px}
.sechead{display:flex;gap:12px;align-items:center;margin-bottom:4px}.sechead .i{width:32px;height:32px;margin:0}.sechead h2{margin:0}
.note{display:flex;gap:12px;align-items:flex-start;background:var(--gold-soft);margin-top:20px}.note>.i{width:32px;height:32px;margin-top:2px}
.note ul{margin:0;padding-left:20px}.note li{margin:4px 0}.note p{margin:0}
.banner{margin-top:16px}
/* buttons */
.seg{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 16px}
.seg button,.btn{font:600 15px/1.2 "Noto Sans Thai Looped",sans-serif;display:inline-flex;align-items:center;gap:6px;min-height:44px;padding:0 16px;border:2px solid var(--line);
border-radius:999px;background:var(--card);color:var(--ink);cursor:pointer;box-shadow:3px 3px 0 var(--shadow)}
.seg button[aria-pressed=true]{background:var(--gold);color:#2B2118;--gold-soft:#FFE9A8}
.seg button:active,.btn:active{transform:translate(2px,2px);box-shadow:1px 1px 0 var(--shadow)}
select{font:600 15px/1.2 "Noto Sans Thai Looped",sans-serif;min-height:44px;padding:0 12px;border:2px solid var(--line);border-radius:12px;background:var(--card);color:var(--ink);max-width:100%}
/* lists & tables */
.trades{list-style:none;margin:0;padding:4px 16px}
.trow{display:grid;grid-template-columns:40px minmax(0,1fr) auto;gap:12px;align-items:center;min-height:56px;padding:8px 0}
.trow+.trow{border-top:2px dashed var(--dash)}
.tx b{display:block;font-weight:600;line-height:1.4}.tx small{display:block;color:var(--mute);font-size:14px;line-height:1.5}
.pv{font:600 17px/1.3 var(--disp);text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}
.pv small{display:block;font:400 14px/1.4 "Noto Sans Thai Looped",sans-serif;color:var(--mute)}
.tbl{padding:0;overflow-x:auto}
table{border-collapse:collapse;width:100%;font-size:15px;line-height:1.5}
th{text-align:left;color:var(--mute);font-weight:600;font-size:14px;padding:10px 12px;border-bottom:2.5px solid var(--line);white-space:nowrap;background:var(--gold-soft)}
td{padding:10px 12px;border-bottom:2px dashed var(--dash);vertical-align:top}tr:last-child td{border-bottom:0}
td.n,th.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.sub{color:var(--mute);font-size:14px;line-height:1.5}.hero .sub{color:#2B2118}
.more{margin-top:8px}.more[open]>summary{margin-bottom:8px}
.kv{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin:12px 0 0;padding-top:10px;border-top:2px dashed var(--dash)}
.kv dt{font-size:14px;color:var(--mute);line-height:1.4}.kv dd{margin:0;font:600 18px/1.3 var(--disp);font-variant-numeric:tabular-nums}
.roles{list-style:none;margin:6px 0 0;padding:0}.roles li{display:grid;grid-template-columns:24px minmax(0,1fr);gap:10px;padding:6px 0;font-size:15px;line-height:1.6}
.roles li .i{width:24px;height:24px;margin-top:2px}.roles b{font-weight:600}
.jr{font-size:15px;line-height:1.6;margin-top:10px}.jr ul{margin:4px 0 0;padding-left:20px}.jr li{margin:2px 0}
.ok{color:var(--buy);font-weight:600}.no{color:var(--mute)}
.tag{display:inline-flex;align-items:center;gap:4px;border:2px solid currentColor;border-radius:999px;padding:0 10px;font-weight:600;font-size:14px;line-height:1.6;white-space:nowrap}
.tag .i{width:18px;height:18px}
.t-up{color:var(--buy);background:var(--buy-bg)}.t-dn{color:var(--sell);background:var(--sell-bg)}.t-mid{color:var(--gold-text);background:var(--gold-soft)}.t-mute{color:var(--mute);background:var(--bg)}
.spark{display:block;width:100%;height:44px;margin-top:12px}
#tip{position:fixed;pointer-events:none;background:var(--card);color:var(--ink);border:2px solid var(--line);border-radius:12px;box-shadow:3px 3px 0 var(--shadow);padding:6px 12px;font-size:14px;display:none;z-index:9;max-width:260px}
.figs2{display:grid;gap:12px;grid-template-columns:repeat(2,minmax(0,1fr));margin-top:20px}@media(min-width:900px){.figs2{grid-template-columns:repeat(4,minmax(0,1fr))}}
.figs2 .card{padding:12px 14px;border-radius:16px;color:var(--ink)}
.figs2 .ic{display:flex;align-items:center;gap:8px;color:var(--mute);font-size:14px;line-height:1.4}.figs2 .ic .i{width:24px;height:24px;color:var(--ink)}
.figs2 b{display:block;font:600 28px/1.25 var(--disp);font-variant-numeric:tabular-nums;margin-top:2px;overflow-wrap:anywhere}
.figs2 small{display:block;font-size:14px;color:var(--mute);line-height:1.4}
"""


def topnav(active):
    links = "".join(f'<a href="{u}"{" aria-current=page" if u == active else ""}>{_icon(ic)}{t}</a>' for u, ic, t in PAGES)
    return f'<nav class="top" aria-label="หน้าอื่นๆ"><div class="w">{links}</div></nav>'


def footer(disc, active=""):
    links = "".join(f'<a href="{u}">{_icon(ic)}{t}</a>' for u, ic, t in PAGES if u != active)
    return (f'<footer><div class="w"><div class="links" role="navigation" aria-label="รายงานอื่น">{links}</div>'
            f'<p class="disc">{disc}</p></div></footer>')


def page(title, desc, body, css="", script="", active=""):
    """A whole toon page: head (fonts, shared CSS + page CSS), icon sprite, top nav, body, optional script."""
    return f"""<!DOCTYPE html>
<html lang="th"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{_html.escape(title)}</title>
<meta name="description" content="{_html.escape(desc)}">
{FONTS}
<style>
{CORE}
{EXTRA}
{css}
{FOOT}

{MOTION}
</style></head><body>
{_sprite(True)}
{topnav(active)}
{body}
{script}
</body></html>"""
