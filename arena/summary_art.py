"""Inline SVG art for the summary page: the UI icon sprite, ten team mascots, and the host mascot ทองน้อย.

Everything is drawn here as plain SVG strings (no images, no remote files). Mascot colours are fixed hex so they
look the same in light and dark themes; UI icons use currentColor plus the page's -bg tokens for the duotone fill.
"""
import html

INK = "#2B2118"
O = f'stroke="{INK}" stroke-width="2.5" stroke-linejoin="round"'
STATE_WORD = {"buy": "ถือ Buy", "sell": "ถือ Sell", "wait": "รอจังหวะ", "dead": "ตายแล้ว"}

# ---------------------------------------------------------------- UI icons (24×24, currentColor, duotone)
_ICONS = {
    "i-buy": '<circle cx="12" cy="12" r="10" style="fill:var(--buy-bg)"/><path d="M12,17 V7 M7.5,11.5 L12,7 l4.5,4.5"/>',
    "i-sell": '<circle cx="12" cy="12" r="10" style="fill:var(--sell-bg)"/><path d="M12,7 v10 M7.5,12.5 L12,17 l4.5,-4.5"/>',
    "i-wait": '<path d="M8,4 c0,5 8,5 8,8 c0,3 -8,3 -8,8 h8 c0,-5 -8,-5 -8,-8 c0,-3 8,-3 8,-8 z" style="fill:var(--wait-bg)"/>'
              '<path d="M7,4 h10 M7,20 h10 M8,4 c0,5 8,5 8,8 c0,3 -8,3 -8,8 M16,4 c0,5 -8,5 -8,8 c0,3 8,3 8,8"/>'
              '<path d="M10,18.5 l2,-2.5 2,2.5 z" style="fill:currentColor"/>',
    "i-sl": '<path d="M8.3,3 h7.4 l5.3,5.3 v7.4 l-5.3,5.3 h-7.4 l-5.3,-5.3 v-7.4 z" style="fill:var(--sell-bg)"/><path d="M8,12 h8"/>',
    "i-tp": '<path d="M6,4 h11 l-3,4 l3,4 H6" style="fill:var(--buy-bg)"/><path d="M6,21 V4"/>',
    "i-entry": '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="4"/><circle cx="12" cy="12" r="1.5" style="fill:currentColor"/>',
    "i-clock": '<circle cx="12" cy="12" r="9" style="fill:var(--gold-soft)"/><path d="M12,7 v5 l3,2"/>',
    "i-cal": '<rect x="4" y="5" width="16" height="15" rx="3" style="fill:var(--gold-soft)"/><path d="M4,10 h16 M8,3 v4 M16,3 v4"/>'
             '<rect x="14" y="13" width="3" height="3" style="fill:currentColor" stroke-width="1"/>',
    "i-book": '<path d="M12,6 c-2,-1.5 -5,-2 -8,-1.5 v13 c3,-.5 6,0 8,1.5 c2,-1.5 5,-2 8,-1.5 v-13 c-3,-.5 -6,0 -8,1.5 z" '
              'style="fill:var(--gold-soft)"/><path d="M12,6 v13"/>',
    "i-gh": '<rect x="3" y="6" width="12" height="12" rx="2"/><path d="M6.5,10.5 l-1.5,1.5 1.5,1.5 M11.5,10.5 l1.5,1.5 -1.5,1.5"/>'
            '<circle cx="18" cy="7" r="3.5" style="fill:var(--gold-soft)"/><path d="M17,11.5 h2"/>',
    "i-keep": '<circle cx="12" cy="12" r="10" style="fill:var(--buy-bg)"/><path d="M7.5,12.5 l3,3 6,-6.5"/>',
    "i-watch": '<path d="M2.5,12 c3,-5.5 16,-5.5 19,0 c-3,5.5 -16,5.5 -19,0 z" style="fill:var(--gold-soft)"/>'
               '<circle cx="12" cy="12" r="3" style="fill:currentColor"/>',
    "i-retrain": '<path d="M2,9 l10,-5 10,5 -10,5 z" style="fill:var(--sell-bg)"/><path d="M6,11 v4.5 c3,2.5 9,2.5 12,0 V11 M21,9 v5"/>',
    "i-trophy": '<path d="M7,4 h10 v5 a5,5 0 0 1 -10,0 z" style="fill:var(--gold-soft)"/>'
                '<path d="M7,6 H4.5 a2.5,2.5 0 0 0 2.8,4 M17,6 h2.5 a2.5,2.5 0 0 1 -2.8,4 M12,14 v3 M8,20 h8 M9.5,17 h5"/>',
    "i-ghost": '<path d="M5,20 V11 a7,7 0 0 1 14,0 v9 l-2.3,-2 -2.4,2 -2.3,-2 -2.4,2 -2.3,-2 z" style="fill:var(--dead-bg)"/>'
               '<path d="M8.5,10 l2,2 m0,-2 l-2,2 M13.5,10 l2,2 m0,-2 l-2,2" stroke-width="1.6"/>',
    "i-gold": '<path d="M3,18 h18 l-3,-8 H6 z" style="fill:#F4B400"/><path d="M6,10 l1.5,-3 h9 l1.5,3 z" style="fill:#FFD95A"/>'
              '<path d="M8,14 h3" style="stroke:#fff"/>',
    "i-team": '<circle cx="6" cy="9" r="3"/><circle cx="18" cy="9" r="3"/><circle cx="12" cy="7" r="3" style="fill:var(--gold-soft)"/>'
              '<path d="M1.5,19 a4.5,4.5 0 0 1 9,0 M13.5,19 a4.5,4.5 0 0 1 9,0 M7,18 a5,5 0 0 1 10,0"/>',
    "i-wallet": '<rect x="3" y="7" width="18" height="13" rx="3" style="fill:var(--gold-soft)"/><path d="M3,10 h18"/>'
                '<rect x="15" y="12" width="6" height="4" rx="2"/>',
    "i-warn": '<path d="M12,3 L22,20 H2 z" style="fill:var(--gold-soft)"/><path d="M12,9 v5"/>'
              '<circle cx="12" cy="17" r="1.2" style="fill:currentColor" stroke="none"/>',
    "i-chev": '<path d="M8,10 l4,4 4,-4"/>',
    "i-link": '<path d="M10,14 l4,-4 M9,7 l1.5,-1.5 a3.5,3.5 0 0 1 5,5 L14,12 M15,17 l-1.5,1.5 a3.5,3.5 0 0 1 -5,-5 L10,12"/>',
}


# extra icons used by the other pages (live, dashboard, manager, backtest); opt-in so summary.html stays the same
_EXTRA_ICONS = {
    "i-idea": '<path d="M9,17 h6 M10,20.5 h4 M9,17 c0,-3 -4,-4.5 -4,-8.5 a7,7 0 0 1 14,0 c0,4 -4,5.5 -4,8.5" style="fill:var(--gold-soft)"/>'
              '<path d="M12,7 v4"/>',
    "i-chart": '<rect x="3" y="3" width="18" height="18" rx="3" style="fill:var(--wait-bg)"/><path d="M7,16 v-3 M12,16 v-8 M17,16 v-5"/>',
    "i-trade": '<rect x="3" y="3" width="18" height="18" rx="9" style="fill:var(--gold-soft)"/><path d="M9,16 V8 l-2.5,2.5 M9,8 l2.5,2.5 M15,8 v8 l-2.5,-2.5 M15,16 l2.5,-2.5"/>',
    "i-live": '<circle cx="12" cy="12" r="3.5" style="fill:currentColor"/><path d="M7.5,7.5 a6.5,6.5 0 0 0 0,9 M16.5,7.5 a6.5,6.5 0 0 1 0,9 M4.5,4.5 a10.5,10.5 0 0 0 0,15 M19.5,4.5 a10.5,10.5 0 0 1 0,15"/>',
    "i-list": '<rect x="4" y="3" width="16" height="18" rx="3" style="fill:var(--gold-soft)"/><path d="M8,8 h8 M8,12 h8 M8,16 h5"/>',
    "i-bell": '<path d="M6,16 v-5 a6,6 0 0 1 12,0 v5 l2,2 H4 z" style="fill:var(--gold-soft)"/><path d="M10,21 h4"/>',
    "i-egg": '<path d="M12,3 c4,0 7,6 7,10.5 a7,7 0 0 1 -14,0 C5,9 8,3 12,3 z" style="fill:var(--gold-soft)"/><path d="M6,12 l3,-2 3,2 3,-2 3,2"/>',
    "i-home": '<path d="M4,11 L12,4 l8,7 v9 H4 z" style="fill:var(--gold-soft)"/><path d="M10,20 v-5 h4 v5"/>',
}


def sprite(extra=False):
    """One hidden <svg> holding every icon <symbol> and the shared mascot clip path."""
    icons = {**_ICONS, **_EXTRA_ICONS} if extra else _ICONS
    syms = "".join(
        f'<symbol id="{k}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.25" '
        f'stroke-linecap="round" stroke-linejoin="round">{v}</symbol>' for k, v in icons.items())
    return ('<svg class="sprite" aria-hidden="true" focusable="false"><defs>'
            '<clipPath id="disc"><circle cx="32" cy="32" r="30"/></clipPath></defs>' + syms + '</svg>')


def icon(name, cls="i"):
    return f'<svg class="{cls}" aria-hidden="true" focusable="false"><use href="#{name}"/></svg>'


# ---------------------------------------------------------------- face kit + badges
def face(fx, fy, state, eye=INK):
    s = f'stroke-linecap="round" stroke-linejoin="round" fill="none" stroke-width="2.5"'
    if state == "buy":
        body = (f'<path d="M-6,0 q2,-3 4,0 M2,0 q2,-3 4,0" stroke="{eye}" {s}/>'
                f'<path d="M-4,5 q4,5 8,0 z" fill="{INK}" stroke="{INK}" stroke-width="1.5" stroke-linejoin="round"/>'
                '<circle cx="-8" cy="4" r="2.5" fill="#F7A8A0"/><circle cx="8" cy="4" r="2.5" fill="#F7A8A0"/>')
    elif state == "sell":
        body = (f'<circle cx="-4" cy="0" r="2.2" fill="{eye}"/><circle cx="4" cy="0" r="2.2" fill="{eye}"/>'
                f'<path d="M-7,-5 l4,2 M7,-5 l-4,2" stroke="{eye}" {s}/><path d="M-3,6 h6" stroke="{INK}" {s}/>')
    elif state == "dead":
        body = (f'<path d="M-6,-2 l4,4 m0,-4 l-4,4 M2,-2 l4,4 m0,-4 l-4,4" stroke="{eye}" {s} stroke-width="2"/>'
                f'<path d="M-4,6 q2,-2 4,0 q2,2 4,0" stroke="{INK}" {s} stroke-width="2"/>')
    else:  # wait
        body = (f'<path d="M-6,0 h4 M2,0 h4" stroke="{eye}" {s}/>'
                f'<circle cx="0" cy="6" r="1.6" fill="none" stroke="{INK}" stroke-width="2"/>')
    return f'<g transform="translate({fx} {fy})">{body}</g>'


def badge(state):
    ring = f'<circle cx="52" cy="52" r="9" stroke="{INK}" stroke-width="2" fill="%s"/>'
    w = 'fill="none" stroke-width="2.25" stroke-linecap="round" stroke-linejoin="round"'
    if state == "buy":
        g = ring % "#2FB463" + f'<path d="M52,57 v-9 m-4,4 l4,-4 l4,4" stroke="#fff" {w}/>'
    elif state == "sell":
        g = ring % "#E0533F" + f'<path d="M52,47 v9 m-4,-4 l4,4 l4,-4" stroke="#fff" {w}/>'
    elif state == "dead":
        g = (ring % "#9C9384" + '<circle cx="52" cy="51" r="4.2" fill="#fff"/>'
             f'<circle cx="50.5" cy="50.5" r="1" fill="{INK}"/><circle cx="53.5" cy="50.5" r="1" fill="{INK}"/>')
    else:
        g = ring % "#7FB3E0" + f'<path d="M48.5,48.5 h7 l-7,7 h7" stroke="{INK}" {w}/>'
    return g


# ---------------------------------------------------------------- team bodies (64×64 box)
def _shine(cx, cy, rx, ry, rot=0):
    return f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="#fff" opacity=".6" transform="rotate({rot} {cx} {cy})"/>'


def _hawk(st):
    return ((f'<path d="M19,44 l-10,5 l5,-9 z M21,47 l-7,9 l1,-9 z" fill="#C8602A" {O}/>'
             f'<path d="M17,34 L4,25 L13,43 z" fill="#C8602A" {O}/><path d="M47,34 L60,25 L51,43 z" fill="#C8602A" {O}/>'
             f'<path d="M23,24 L25,12 L30,19 L33,9 L36,19 L41,13 L41,24 z" fill="#E07A3F" {O}/>'
             f'<ellipse cx="32" cy="36" rx="17" ry="16" fill="#E07A3F" {O}/>'
             f'<ellipse cx="32" cy="44" rx="10" ry="7" fill="#F7C59F"/>'
             f'<path d="M39,30 L49,34 L39,38 z" fill="#F4B400" {O}/>' + _shine(21, 30, 2.5, 5, 20)), (29, 31), INK)


def _salmon(st):
    return ((f'<path d="M4,51 q6,-4 12,0 t12,0 t12,0 M37,48 l4,3 l-4,3" fill="none" stroke="#5BA8D8" stroke-width="3" stroke-linecap="round"/>'
             f'<path d="M49,34 L60,24 L58,34 L60,44 z" fill="#E5735E" {O}/>'
             f'<path d="M27,24 q8,-10 16,-1 z" fill="#E5735E" {O}/>'
             f'<ellipse cx="34" cy="34" rx="18" ry="12" fill="#F7907C" {O}/>'
             f'<ellipse cx="36" cy="40" rx="12" ry="4.5" fill="#FFD2C4"/>'
             f'<path d="M42,29 q3,5 0,10" fill="none" stroke="{INK}" stroke-width="2" stroke-linecap="round"/>'
             + _shine(38, 27, 5, 1.8)), (25, 32), INK)


def _turtle(st):
    return ((f'<ellipse cx="22" cy="48" rx="7" ry="3.5" transform="rotate(25 22 48)" fill="#B9E08F" {O}/>'
             f'<ellipse cx="46" cy="48" rx="7" ry="3.5" transform="rotate(-25 46 48)" fill="#B9E08F" {O}/>'
             f'<path d="M51,40 l8,2 l-7,4 z" fill="#B9E08F" {O}/>'
             f'<path d="M16,42 a18,18 0 0 1 36,0 z" fill="#5FAE5A" {O}/>'
             f'<rect x="14" y="40" width="40" height="5" rx="2.5" fill="#3E8A3A" {O}/>'
             f'<circle cx="28" cy="34" r="4" fill="#A8D98C"/><circle cx="37" cy="30" r="4" fill="#A8D98C"/>'
             f'<circle cx="45" cy="36" r="3.5" fill="#A8D98C"/>'
             f'<circle cx="15" cy="35" r="10" fill="#B9E08F" {O}/>' + _shine(34, 26, 4, 1.8, -15)), (15, 34), INK)


def _hero(st):
    return ((f'<path d="M21,30 L43,30 L51,55 L13,55 z" fill="#E5483B" {O}/>'
             f'<path d="M45,33 L50,22" stroke="{INK}" stroke-width="8" stroke-linecap="round"/>'
             f'<path d="M45,33 L50,22" stroke="#6EC1F0" stroke-width="3.5" stroke-linecap="round"/>'
             f'<circle cx="32" cy="36" r="16" fill="#6EC1F0" {O}/>'
             f'<circle cx="51" cy="20" r="4.5" fill="#6EC1F0" {O}/>'
             f'<rect x="17" y="25" width="30" height="10" rx="5" fill="{INK}"/>'
             f'<path d="M25,49 h5 v-3 h5 v-3 h6" fill="none" stroke="#F4B400" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>'
             + _shine(21, 42, 2.2, 4, 15)), (32, 30), "#fff")


def _rocket(st):
    flame = ""
    if st in ("buy", "sell"):
        flame = (f'<path d="M25,47 q-2,9 3,13 q1,-5 4,-2 q3,-3 4,2 q5,-4 3,-13 z" fill="#F4B400" {O}/>'
                 '<path d="M29,47 q0,6 3,9 q3,-3 3,-9 z" fill="#E07A3F"/>')
    squeeze = ""
    if st == "wait":
        squeeze = f'<path d="M12,24 v12 M8,27 v6 M52,24 v12 M56,27 v6" stroke="{INK}" stroke-width="2.5" stroke-linecap="round"/>'
    return ((squeeze + '<g transform="rotate(10 32 32)">' + flame +
             f'<path d="M22,40 l-8,10 l8,-2 z M42,40 l8,10 l-8,-2 z" fill="#C2185B" {O}/>'
             f'<path d="M22,22 Q22,10 32,4 Q42,10 42,22 z" fill="#C2185B" {O}/>'
             f'<rect x="21" y="17" width="22" height="31" rx="9" fill="#F48FB1" {O}/>'
             f'<circle cx="32" cy="29" r="9.5" fill="#fff" {O}/>' + _shine(25, 42, 1.6, 3.5) + '</g>'), (33, 27), INK)


def _goat(st):
    return ((f'<path d="M0,64 V52 H18 V45 H36 V38 H64 V64 z" fill="#C9B28A" {O}/>'
             f'<rect x="22" y="40" width="4" height="7" rx="1.5" fill="#F3E6CF" {O} stroke-width="2"/>'
             f'<rect x="33" y="38" width="4" height="7" rx="1.5" fill="#F3E6CF" {O} stroke-width="2"/>'
             f'<path d="M17,36 l-5,-2" stroke="{INK}" stroke-width="2.5" stroke-linecap="round"/>'
             f'<ellipse cx="28" cy="37" rx="11" ry="6.5" fill="#F3E6CF" {O}/>'
             f'<path d="M36,31 l2,8 l2,-8 z" fill="#A0704C" {O} stroke-width="2"/>'
             f'<circle cx="38" cy="24" r="9.5" fill="#F3E6CF" {O}/>'
             f'<path d="M32,17 c-5,-7 -13,-2 -8,3 M44,17 c5,-7 13,-2 8,3" fill="none" stroke="#A0704C" stroke-width="3.5" stroke-linecap="round"/>'
             + _shine(23, 35, 3, 1.5)), (38, 24), INK)


def _otter(st):
    return ((f'<path d="M0,64 V50 q7,-5 14,0 t14,0 t14,0 t14,0 t14,0 V64 z" fill="#BFE3F5"/>'
             f'<path d="M0,50 q7,-5 14,0 t14,0 t14,0 t14,0 t14,0" fill="none" stroke="#5BA8D8" stroke-width="3"/>'
             f'<path d="M50,41 q9,0 9,6" fill="none" stroke="{INK}" stroke-width="7" stroke-linecap="round"/>'
             f'<path d="M50,41 q9,0 9,6" fill="none" stroke="#A0704C" stroke-width="3" stroke-linecap="round"/>'
             f'<ellipse cx="35" cy="41" rx="18" ry="8.5" fill="#A0704C" {O}/>'
             f'<ellipse cx="37" cy="39" rx="11" ry="4.5" fill="#E8C9A6"/>'
             f'<circle cx="12" cy="24" r="3.5" fill="#A0704C" {O}/><circle cx="28" cy="24" r="3.5" fill="#A0704C" {O}/>'
             f'<circle cx="20" cy="32" r="10.5" fill="#A0704C" {O}/>'
             f'<ellipse cx="20" cy="34" rx="8" ry="6.5" fill="#E8C9A6"/>'
             f'<circle cx="33" cy="33" r="3" fill="#E8C9A6" {O} stroke-width="2"/><circle cx="41" cy="33" r="3" fill="#E8C9A6" {O} stroke-width="2"/>'
             + _shine(44, 37, 3, 1.3)), (20, 32), INK)


def _owl(st):
    dots = "".join(f'<circle cx="{x}" cy="50" r="1.9" fill="{"#2FB463" if i < 3 else "#fff"}" stroke="{INK}" stroke-width="1.2"/>'
                   for i, x in enumerate((24, 28, 32, 36, 40)))
    return ((f'<path d="M18,22 L19,7 L28,15 z M46,22 L45,7 L36,15 z" fill="#3A938A" {O}/>'
             f'<ellipse cx="32" cy="35" rx="16" ry="18" fill="#4FB3A9" {O}/>'
             f'<ellipse cx="32" cy="41" rx="10" ry="10" fill="#BFE6E0"/>'
             f'<circle cx="27" cy="27" r="6" fill="#fff" {O} stroke-width="2"/><circle cx="37" cy="27" r="6" fill="#fff" {O} stroke-width="2"/>'
             f'<path d="M30.5,31 l1.5,3 l1.5,-3 z" fill="#F4B400" stroke="{INK}" stroke-width="1.2" stroke-linejoin="round"/>'
             f'<rect x="19" y="44" width="26" height="11" rx="3" fill="#fff" {O} stroke-width="2"/>' + dots
             + _shine(21, 30, 1.6, 4, 10)), (32, 28), INK)


def _cat(st):
    if st == "wait":
        hy = 40
        extra_top = ""
        paws = (f'<circle cx="25" cy="45" r="3.2" fill="#fff" {O} stroke-width="2"/>'
                f'<circle cx="39" cy="45" r="3.2" fill="#fff" {O} stroke-width="2"/>')
    else:
        hy = 30
        extra_top = (f'<rect x="24" y="39" width="16" height="4" rx="2" fill="#E5483B" {O} stroke-width="1.8"/>'
                     f'<circle cx="32" cy="44" r="2.8" fill="#F4B400" {O} stroke-width="1.8"/>')
        paws = f'<rect x="44" y="18" width="8" height="13" rx="4" fill="#fff" {O}/>'
    head = (f'<path d="M21,{hy - 5} L21,{hy - 17} L30,{hy - 10} z M43,{hy - 5} L43,{hy - 17} L34,{hy - 10} z" fill="#fff" {O}/>'
            f'<path d="M23,{hy - 8} L23,{hy - 13} L27,{hy - 10} z M41,{hy - 8} L41,{hy - 13} L37,{hy - 10} z" fill="#F7A8A0"/>'
            f'<circle cx="32" cy="{hy}" r="12" fill="#fff" {O}/>')
    box = (f'<path d="M14,44 l-9,-7 l10,-2 l5,9 z M50,44 l9,-7 l-10,-2 l-5,9 z" fill="#C48A50" {O}/>'
           f'<rect x="12" y="44" width="40" height="22" rx="2" fill="#D9A066" {O}/>'
           f'<path d="M22,52 h20" stroke="#B07A45" stroke-width="2.5" stroke-linecap="round"/>')
    fy = 37 if st == "wait" else 30
    return ((head + extra_top + box + paws + _shine(25, hy - 5, 1.6, 3, 20)), (32, fy), INK)


def _frog(st):
    down = st == "sell"
    by = 18 if down else 44           # bar y
    oy = 20 if down else 0            # frog shift
    bar = (f'<rect x="12" y="{by - 8 if down else by}" width="3" height="12" rx="1.5" fill="{INK}"/>'
           f'<rect x="49" y="{by - 8 if down else by}" width="3" height="12" rx="1.5" fill="{INK}"/>'
           f'<rect x="6" y="{by}" width="52" height="4.5" rx="2.25" fill="{INK}"/>')
    arcs = (f'<path d="M9,{36 + oy} q-3,-6 1,-11 M4,{32 + oy} q-2,-4 1,-7" fill="none" stroke="{INK}" stroke-width="2" stroke-linecap="round"/>'
            if not down else
            f'<path d="M9,{14 + oy} q-3,6 1,11 M4,{18 + oy} q-2,4 1,7" fill="none" stroke="{INK}" stroke-width="2" stroke-linecap="round"/>')
    frog = (f'<g transform="translate(0 {oy})">'
            f'<path d="M21,30 q-11,3 -9,12 l7,-1 q-2,-4 5,-6 z M43,30 q11,3 9,12 l-7,-1 q2,-4 -5,-6 z" fill="#95B530" {O}/>'
            f'<ellipse cx="32" cy="29" rx="13" ry="10" fill="#B5D643" {O}/>'
            f'<circle cx="27" cy="21" r="5.5" fill="#B5D643" {O}/><circle cx="37" cy="21" r="5.5" fill="#B5D643" {O}/>'
            f'<ellipse cx="32" cy="32" rx="8" ry="5.5" fill="#E3F0A8"/>'
            + _shine(23, 28, 1.6, 3.2, 20) + '</g>')
    return ((bar + arcs + frog), (32, 22 + oy), INK)


BODIES = {
    "trend_rider": _hawk, "double_revert": _salmon, "turtle": _turtle, "supertrend": _hero, "squeeze": _rocket,
    "pullback": _goat, "stoch_trend": _otter, "ensemble": _owl, "asian_breakout": _cat, "pdhl_breakout": _frog,
}
NICK = {
    "trend_rider": "เหยี่ยวไล่เทรนด์", "double_revert": "ปลาว่ายทวนน้ำ", "turtle": "เต่าใจเย็น รอทะลุกรอบ",
    "supertrend": "ฮีโร่ตามเส้นซูเปอร์เทรนด์", "squeeze": "จรวดรอจุดระเบิด", "pullback": "แพะรอย่อแล้วปีน",
    "stoch_trend": "นากลอยตามน้ำ", "ensemble": "นกฮูกนับโหวต 5 เสียง", "asian_breakout": "แมวรอโผล่จากกล่องเอเชีย",
    "pdhl_breakout": "กบกระโดดข้ามเส้นเมื่อวาน",
}


def mascot(key, state, label, size=72, child=False, delay=0.0, cls=""):
    """A team mascot as one inline <svg role="img">. state: buy | sell | wait | dead."""
    fn = BODIES.get(key, _owl)
    body, (fx, fy), eye = fn(state)
    disc_fill = "#E5E0D8" if state == "dead" else "#FFF1C9"
    dash = ' stroke-dasharray="5 4"' if child else ""
    inner = body + face(fx, fy, state, eye)
    if child:
        inner = f'<g transform="translate(4 6) scale(.88)">{inner}</g>'
    anim = ""
    if state in ("buy", "sell"):
        anim = f' class="bob" style="animation-delay:{delay:.1f}s"'
    zz = ""
    if state == "wait":
        zz = (f'<path class="zz" style="animation-delay:{delay:.1f}s" d="M45,10 h5 l-5,5 h5" fill="none" stroke="{INK}" '
              'stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>')
    egg = ""
    if child:
        egg = (f'<circle cx="12" cy="12" r="9" fill="#F4B400" stroke="{INK}" stroke-width="2"/>'
               f'<path d="M5,12 l3,-3 l3,3 l3,-3 l3,3" fill="none" stroke="{INK}" stroke-width="1.8" stroke-linejoin="round"/>')
    style = ' style="filter:grayscale(1);opacity:.6"' if state == "dead" else ""
    return (f'<svg class="mascot {cls}" width="{size}" height="{size}" viewBox="0 0 64 64" role="img" '
            f'aria-label="{html.escape(label)}: {STATE_WORD[state]}"{style}>'
            f'<circle cx="32" cy="32" r="30.5" fill="{disc_fill}"/>'
            f'<g clip-path="url(#disc)"><g{anim}>{inner}</g></g>'
            f'<circle cx="32" cy="32" r="30.5" fill="none" stroke="{INK}" stroke-width="2.5"{dash}/>'
            + zz + badge(state) + egg + '</svg>')


def host(state="buy", size=96, label="ทองน้อย ผู้ช่วยประจำหน้า", cls=""):
    """ทองน้อย, the gold-bar host mascot (not a team)."""
    body = (f'<path d="M14,48 L50,48 L44,24 L20,24 z" fill="#F4B400" {O}/>'
            f'<path d="M20,24 L44,24 L40,16 L24,16 z" fill="#FFD95A" {O}/>'
            f'<path d="M18,42 l4,-14" stroke="#fff" stroke-width="3" stroke-linecap="round" opacity=".6"/>'
            f'<path d="M14,48 l-4,6 M50,48 l4,6" stroke="{INK}" stroke-width="2.5" stroke-linecap="round"/>')
    return (f'<svg class="mascot host {cls}" width="{size}" height="{size}" viewBox="0 0 64 64" role="img" '
            f'aria-label="{html.escape(label)}"><circle cx="32" cy="32" r="30.5" fill="#FFF1C9" stroke="{INK}" stroke-width="2.5"/>'
            f'<g clip-path="url(#disc)"><g class="{"bob" if state in ("buy", "sell") else ""}">{body}{face(32, 34, state)}</g></g></svg>')
