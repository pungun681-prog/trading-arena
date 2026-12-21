"""One-page summary (docs/summary.html): arena status now, rules, schedule, what the manager thinks
of each team, the backtest, and the methods learned from GitHub. Self-contained snapshot.

Look: "toon" cards with one cartoon mascot per team (art lives in arena/summary_art.py); spec in
design/summary_design.md. No tables, no JS; details sit behind <details>.
"""
import html
import json
import os
from datetime import datetime, timedelta, timezone

from .summary_art import NICK, host, icon, mascot, sprite

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BKK = timezone(timedelta(hours=7))
TH_DAY = ["จ.", "อ.", "พ.", "พฤ.", "ศ.", "ส.", "อา."]
TH_MON = ["ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.", "พ.ค.", "มิ.ย.", "ก.ค.", "ส.ค.", "ก.ย.", "ต.ค.", "พ.ย.", "ธ.ค."]
CAUSE_TH = {"bust": "เงินหมด", "losing_weeks": "ขาดทุนติดกันหลายสัปดาห์", "disband": "ถูกยุบทีม"}
VERDICTS = [("คงไว้", "keep", "i-keep", "คงไว้"), ("เฝ้าดู", "watch", "i-watch", "เฝ้าดู"),
            ("ส่งไปเรียนใหม่", "retrain", "i-retrain", "เรียนใหม่")]
LINKS = [("https://claude.ai/artifact/Bv947prPH5R3cAPrj3SRqP", "ผล backtest เต็ม"),
         ("https://claude.ai/artifact/NcW2CMQ3MzypqENZw85g74", "รายงานหัวหน้า"),
         ("https://claude.ai/artifact/P6eHhCRrZRVKNq75Ypwgip", "ย้อนหลัง 3 เดือน")]


def _j(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as fh:
        return json.load(fh)


def e(x):
    return html.escape(str(x))


def when(ms, day=True):
    d = datetime.fromtimestamp(ms / 1000, BKK)
    s = f"{d.day} {TH_MON[d.month - 1]} {d:%H:%M}"
    return f"{TH_DAY[d.weekday()]} {s}" if day else s


def day(ms):
    d = datetime.fromtimestamp(ms / 1000, BKK)
    return f"{d.day} {TH_MON[d.month - 1]}"


def pct(x, d=0):
    s = f"{x * 100:+,.{d}f}%"
    return s.replace("-", "−")


def usd(x, sign=False):
    s = f"{x:+,.2f}" if sign else f"{x:,.2f}"
    return s.replace("-", "−")


def nw(x):
    """Escape a short name and keep each word on one line (Thai has no spaces inside words)."""
    return " ".join(f'<span class="nw">{e(w)}</span>' for w in str(x).split())


def tone(x):
    return "up" if x > 0.00005 else "dn" if x < -0.00005 else "flat"


def tf_th(tf):
    return tf.replace("h", " ชม.").replace("d", " วัน") if tf else "-"


def state_of(t):
    if not t["alive"]:
        return "dead"
    if t["pos"]:
        return "buy" if t["pos"]["dir"] == 1 else "sell"
    return "wait"


def pill(st, text, cls="pill"):
    ic = {"buy": "i-buy", "sell": "i-sell", "wait": "i-wait", "dead": "i-ghost"}[st]
    return f'<p class="{cls} s-{st}">{icon(ic)}<span>{text}</span></p>'


# ---------------------------------------------------------------- page pieces
def team_card(t, i, ctx):
    live, price = ctx["live"], ctx["price"]
    k = ctx["key_by_name"].get(t["name"])
    parent = ctx["by_id"].get(t.get("parent"))
    mkey = k or (ctx["key_by_name"].get(parent["name"]) if parent else None)
    st = state_of(t)
    child = (t.get("gen") or 1) >= 2
    note = ctx["notes"]["teams"].get(k, {}) if k else {}
    m = ctx["mg"].get(k, {}) if k else {}
    ret = t["equity"] / live["capital"] - 1

    if child:
        pname = parent["name"] if parent else t.get("parent") or "-"
        nick = f'ทีมลูกของ {e(pname)} · รุ่น {e(t["gen"])}'
    else:
        nick = e(NICK.get(k, t["idea"]))
    chip = ""
    if note.get("verdict") and not child:
        for full, cls, ic, short in VERDICTS:
            if note["verdict"] == full:
                chip = f'<span class="vchip v-{cls}">{icon(ic)}{e(short)}</span>'

    if st == "dead":
        cause = CAUSE_TH.get(t.get("cause"), t.get("cause") or "")
        died = f' เมื่อ {e(day(t["died"]))}' if t.get("died") else ""
        state = pill("dead", f'ตายแล้ว · {e(cause)}{died}')
    elif st == "wait":
        state = pill("wait", "รอจังหวะ · ยังไม่มีไม้")
    else:
        p = t["pos"]
        flt = t["equity"] - t["balance"]
        side = "Buy" if st == "buy" else "Sell"
        state = pill(st, f'ถือ {side} {p["lots"]:.2f} lot · ตอนนี้ <b class="{tone(flt)}">{usd(flt, True)} USD</b>')

    ruler = ""
    if st in ("buy", "sell"):
        p = t["pos"]
        span = (p["tp"] - p["sl"]) or 1
        ent = max(0, min(100, (p["entry"] - p["sl"]) / span * 100))
        now = max(0, min(100, (price - p["sl"]) / span * 100))
        ruler = (f'<div class="ruler" aria-label="ราคาตอนนี้เทียบกับจุดตัดขาดทุนและจุดทำกำไร">'
                 f'<div class="track"><i class="lo" style="width:{ent:.1f}%"></i><i class="hi"></i>'
                 f'<b class="ent" style="left:{ent:.1f}%"></b><span class="now" style="left:{now:.1f}%"></span></div>'
                 f'<div class="rl"><span>{icon("i-sl")}SL {p["sl"]:,.2f}</span><span>TP {p["tp"]:,.2f}{icon("i-tp")}</span></div>'
                 f'<div class="rc">{icon("i-entry")}เข้า {p["entry"]:,.2f} · ตอนนี้ {price:,.2f}</div></div>')

    det = [f'<li>{e(t["idea"])}</li>',
           f'<li>กรอบเวลา {e(tf_th(t["tf"]))} · {"Buy และ Sell" if t["short"] else "Buy อย่างเดียว"}</li>']
    if t.get("risk") is not None:
        det.append(f'<li>เสี่ยงต่อไม้ {t["risk"] * 100:.1f}% ของเงิน</li>')
    if note.get("note"):
        det.append(f'<li>หัวหน้าว่า: {e(note["note"])}</li>')
    if m:
        det.append(f'<li>ความเสี่ยง{e(m.get("risk", "-"))} · โอกาสเงินหมด {m.get("mc", {}).get("p_bust", 0) * 100:.0f}%</li>')
    det.append(f'<li>เทรดแล้ว {t["n_trades"]} ไม้ · ชนะ {t["wins"]}</li>')

    money_cls = "money dead" if st == "dead" else "money"
    return (f'<article class="card team t-{st}">'
            f'<div class="th">{mascot(mkey, st, t["name"], 72, child, i * 0.2)}'
            f'<div class="tn"><h3>{e(t["id"])} · {nw(t["name"])}</h3><p class="nick"><span>{nick}</span>{chip}</p></div></div>'
            f'<div class="{money_cls}"><b>{usd(t["equity"])} <small>USD</small></b>'
            f'<span class="chip c-{tone(ret)}">{pct(ret, 1)}</span></div>'
            f'{state}{ruler}'
            f'<details><summary>{icon("i-chev", "i chev")}ดูสูตรและความเสี่ยง</summary><ul class="dl">{"".join(det)}</ul></details>'
            f'</article>')


def build():
    live = _j("docs/live.json")
    study = _j("state/study.json")
    mg = {t["key"]: t for t in _j("state/manager.json")["teams"]}
    notes = _j("state/manager_notes.json")
    gh = _j("state/github_study.json")["results"]
    gold = live["gold"]
    price = gold["last_price"]
    teams = live["teams"]
    cap = live["capital"]
    alive = [t for t in teams if t["alive"]]
    dead = [t for t in teams if not t["alive"]]
    open_ = [t for t in alive if t["pos"]]
    n_buy = sum(1 for t in open_ if t["pos"]["dir"] == 1)
    n_sell = len(open_) - n_buy
    waiting = [t for t in alive if not t["pos"]]
    total = sum(t["equity"] for t in alive)
    start_total = cap * len(teams)
    trades = sorted([dict(x, team=t) for t in teams for x in t["trades"]], key=lambda x: -x.get("close", 0))
    key_by_name = {s["name"]: s["key"] for s in study["teams"]}
    by_id = {t["id"]: t for t in teams}
    ctx = {"live": live, "price": price, "key_by_name": key_by_name, "by_id": by_id, "notes": notes, "mg": mg}

    def mkey(t):
        k = key_by_name.get(t["name"])
        if not k and by_id.get(t.get("parent")):
            k = key_by_name.get(by_id[t["parent"]]["name"])
        return k

    # ---------------- hero
    n_tr = sum(t["n_trades"] for t in teams)
    n_win = sum(t["wins"] for t in teams)
    tot_ret = total / start_total - 1
    if not open_ and not n_tr:
        head = f"ตลาดเปิดแล้ว ทั้ง {len(alive)} ทีมยังรอจังหวะ"
    elif open_:
        head = f"{len(open_)} ทีมถือไม้อยู่ · เงินรวม {pct(tot_ret, 1)}"
    else:
        head = f"ยังไม่มีทีมถือไม้ · เงินรวม {pct(tot_ret, 1)}"
    week_start = live["next_review"] - 7 * 86400000
    died_now = [t for t in dead if (t.get("died") or 0) >= week_start]
    if died_now:
        head = f"{len(died_now)} ทีมตายแล้ว · " + head

    # ---------------- teams
    def sort_key(t):
        st = state_of(t)
        if st == "dead":
            return (3, -t["equity"])
        if st in ("buy", "sell"):
            return (0, -abs(t["equity"] - t["balance"]))
        return (2 if (t.get("gen") or 1) >= 2 else 1, -t["equity"])
    ordered = sorted(teams, key=sort_key)
    cards = "".join(team_card(t, i, ctx) for i, t in enumerate(ordered))
    rets = [(t["equity"] / cap - 1, t) for t in alive]
    if not rets or all(abs(r) < 0.0005 for r, _ in rets):
        teams_h2 = f"ยังไม่มีใครได้หรือเสีย ทุกทีมยังมี {cap:,.0f} USD เท่ากัน"
    else:
        best = max(rets, key=lambda x: x[0])
        worst = min(rets, key=lambda x: x[0])
        teams_h2 = f"ใครได้ ใครเสีย: {e(best[1]['name'])} นำ {pct(best[0], 1)}"
        if worst[1] is not best[1]:
            teams_h2 += f" · {e(worst[1]['name'])} {pct(worst[0], 1)}"
    counts = (f'<div class="counts">{pill("buy", f"ถือ Buy {n_buy}", "pill sm")}{pill("sell", f"ถือ Sell {n_sell}", "pill sm")}'
              f'{pill("wait", f"รอ {len(waiting)}", "pill sm")}{pill("dead", f"ตาย {len(dead)}", "pill sm")}</div>')

    # ---------------- recent trades
    if trades:
        rows = []
        for x in trades[:8]:
            t = x["team"]
            pnl = x.get("pnl", 0)
            side = "Buy" if x.get("dir", 1) == 1 else "Sell"
            rows.append(
                f'<li class="trow">{mascot(mkey(t), "buy" if pnl > 0 else "sell" if pnl < 0 else "wait", t["name"], 40, (t.get("gen") or 1) >= 2, cls="still")}'
                f'<div class="tx"><b>{nw(t["name"])}</b>'
                f'<small>{side} {x.get("lots") or 0:.2f} lot · {e(x.get("why", ""))} · {e(when(x["close"], False))} น.</small></div>'
                f'<span class="pv {tone(pnl)}">{usd(pnl, True)} USD</span></li>')
        recent_h2 = f"ไม้ที่ปิดแล้ว {n_tr:,} ไม้ · ได้ {n_win:,} เสีย {n_tr - n_win:,}"
        recent = f'<ul class="card trades">{"".join(rows)}</ul>'
        if n_tr > 8:
            recent += f'<p class="meta">แสดง 8 ไม้ล่าสุด จากทั้งหมด {n_tr:,} ไม้</p>'
    else:
        recent_h2 = "ยังไม่มีไม้ที่ปิด"
        recent = (f'<div class="card empty">{host("wait", 96, "ทองน้อย กำลังรอ")}'
                  '<p>ยังไม่มีไม้ที่ปิด ทีมจะออกไม้เองเมื่อสัญญาณของสูตรครบ ไม่ต้องทำอะไร</p></div>')

    # ---------------- rules
    spawn = sorted(live.get("rules", {}).get("spawn", []), key=lambda r: r["min_return"])
    spawn_txt = " · ".join(f'{pct(r["min_return"])} ได้ {r["new_teams"]} ทีม' for r in spawn) or "+50% ได้ 1 ทีม · +100% ได้ 2 ทีม"
    first_spawn = pct(spawn[0]["min_return"]) if spawn else "+50%"
    parent_demo = (f'<div class="spawn" aria-hidden="true">{mascot("turtle", "buy", "เต่าทะเล", 48, cls="still")}'
                   f'<svg class="arrow" viewBox="0 0 40 16"><path d="M2,8 h32 m-6,-6 l6,6 -6,6" fill="none" stroke="currentColor" '
                   f'stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/></svg>'
                   f'{mascot("turtle", "wait", "ทีมลูก", 40, True, cls="still")}{mascot("turtle", "wait", "ทีมลูก", 40, True, cls="still")}</div>')

    # ---------------- manager
    lanes, lane_n = [], {}
    gen1 = {key_by_name.get(t["name"]): t for t in teams if (t.get("gen") or 1) == 1}
    name_by_key = {s["key"]: s["name"] for s in study["teams"]}
    for full, cls, ic, short in VERDICTS:
        ks = [k for k, v in notes["teams"].items() if v.get("verdict") == full]
        lane_n[cls] = len(ks)
        figs = "".join(
            f'<figure>{mascot(k, state_of(gen1[k]) if k in gen1 else "wait", name_by_key.get(k, k), 40, cls="still")}'
            f'<figcaption>{nw(name_by_key.get(k, k))}</figcaption></figure>' for k in ks)
        lanes.append(f'<div class="card lane l-{cls}"><h3>{icon(ic)}{e(full)} <span class="n">{len(ks)} ทีม</span></h3>'
                     f'<div class="figs">{figs or "<p>ไม่มี</p>"}</div></div>')
    summ = notes.get("summary", [])
    bubble = "".join(f"<li>{e(s)}</li>" for s in summ[:2])
    more = ""
    if len(summ) > 2:
        more = (f'<details><summary>{icon("i-chev", "i chev")}อ่านที่หัวหน้าเขียนทั้งหมด ({len(summ)} ข้อ)</summary>'
                f'<ul class="dl">{"".join(f"<li>{e(s)}</li>" for s in summ[2:])}</ul></details>')
    mgr_h2 = (f'หัวหน้าว่า: เก็บไว้ {lane_n["keep"]} ทีม เฝ้าดู {lane_n["watch"]} ทีม '
              f'ส่งเรียนใหม่ {lane_n["retrain"]} ทีม')

    # ---------------- backtest
    bt = sorted(study["teams"], key=lambda s: -s["test"]["return"])
    bh = bt[0]["test"]["buy_hold"] if bt else 0
    n_beat = sum(1 for s in bt if s["test"]["return"] > s["test"]["buy_hold"])
    hi = max([s["test"]["return"] for s in bt] + [bh, 0])
    lo = min([s["test"]["return"] for s in bt] + [0])
    rng = (hi - lo) or 1
    z = -lo / rng * 100
    ref = (bh - lo) / rng * 100
    bt_rows = []
    for s in bt:
        v = s["test"]["return"]
        w = abs(v) / rng * 100
        left = z if v >= 0 else z - w
        bt_rows.append(
            f'<li class="brow">{mascot(s["key"], "buy" if v > bh else "wait" if v >= 0 else "sell", s["name"], 40, cls="still")}'
            f'<div class="bn"><b>{nw(s["name"])}</b></div>'
            f'<div class="btrack"><i class="{"neg" if v < 0 else "pos"}" style="left:{left:.1f}%;width:{max(w, .8):.1f}%"></i>'
            f'<span class="zero" style="left:{z:.1f}%"></span><span class="ref" style="left:{ref:.1f}%"></span></div>'
            f'<span class="bv"><b class="{tone(v)}">{pct(v)}</b><small>ลดลงหนักสุด {s["test"]["max_dd"] * 100:.0f}%</small></span></li>')
    bt_legend = (f'<div class="blegend"><span class="spacer"></span><div class="lt"><span style="left:{ref:.1f}%">'
                 f'<i></i>ถือทองเฉยๆ {pct(bh)}</span></div></div>')

    # ---------------- github
    n_pass = sum(1 for r in gh if r["passed"])
    gh_cards, gh_fail = [], []
    for r in sorted(gh, key=lambda r: -r["test"]["return"]):
        ok = r["passed"]
        stamp = ('<span class="stamp ok">ผ่าน · เข้าห้องสมุด</span>' if ok else '<span class="stamp no">ตกรอบ</span>')
        (gh_cards if ok else gh_fail).append(
            f'<article class="card gh"><div class="ghh"><h3>{nw(r["name"])}</h3>{stamp}</div>'
            f'<a class="src" href="{e(r["source"])}">{icon("i-gh")}<span>{e(r["by"])}</span></a>'
            f'<dl class="stats"><div><dt>สอบ 2 ปี</dt><dd class="{tone(r["test"]["return"])}">{pct(r["test"]["return"])}</dd></div>'
            f'<div><dt>ลดลงหนักสุด</dt><dd>{r["test"]["max_dd"] * 100:.0f}%</dd></div>'
            f'<div><dt>ตอนทองร่วง</dt><dd class="{tone(r["down_return"])}">{pct(r["down_return"])}</dd></div></dl></article>')

    updated = when(live["updated"])
    nav = [("teams", "i-team", "ทีม"), ("trades", "i-entry", "ไม้ล่าสุด"), ("rules", "i-trophy", "กติกา"),
           ("schedule", "i-clock", "เวลา"), ("manager", "i-watch", "หัวหน้า"), ("backtest", "i-cal", "ย้อนหลัง"),
           ("github", "i-gh", "GitHub")]
    nav_html = "".join(f'<a href="#{a}">{icon(ic)}{t}</a>' for a, ic, t in nav)
    hold_icon = "i-sell" if n_sell > n_buy else "i-buy"

    return f"""<!DOCTYPE html>
<html lang="th"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>สรุปสนามแข่งเทรดทอง</title>
<meta name="claude:search" content="หน้าสรุปสนามแข่งทีมเทรดทองแบบจำลอง สไตล์การ์ตูน: แต่ละทีมมีมาสคอตของตัวเอง (เหยี่ยว ปลา เต่า ฮีโร่ จรวด แพะ นาก นกฮูก แมว กบ) ที่เปลี่ยนหน้าตาตามสถานะ ถือ Buy ถือ Sell รอจังหวะ หรือตาย. การ์ดทีมบอกเงิน กำไรขาดทุน และแถบราคาเทียบ SL/TP ตามด้วยกติกา ตารางเวลา คำตัดสินของหัวหน้า ผล backtest 2 ปีแบบแถบ และวิธีที่เรียนจาก GitHub. พื้นกระดาษครีม แถบทองด้านบน การ์ดขอบหมึกหนาเงาทึบ ไม่มีตาราง.">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Mitr:wght@400;500;600&family=Noto+Sans+Thai+Looped:wght@400;600&display=swap" rel="stylesheet">
<style>
:root{{color-scheme:light dark;
--bg:light-dark(#FFF8E7,#1E1A14);--card:light-dark(#FFFFFF,#2A241B);--ink:light-dark(#2B2118,#FFF3DC);--mute:light-dark(#6B5A45,#C9B99E);
--line:light-dark(#2B2118,#0E0B07);--shadow:light-dark(#2B2118,#0E0B07);--hl:light-dark(#0000,#FFFFFF14);
--gold:light-dark(#F4B400,#F6C343);--gold-soft:light-dark(#FFE9A8,#3A3020);--gold-text:light-dark(#8A5A00,#F6C343);
--buy:light-dark(#1A7A40,#6BD495);--buy-bg:light-dark(#DDF3E3,#1F3A28);--sell:light-dark(#B42F25,#FF8F80);--sell-bg:light-dark(#FFE1DB,#45231F);
--wait:light-dark(#2E6DA4,#86BEEB);--wait-bg:light-dark(#DDEBF7,#1E2E3D);--dead:light-dark(#6E665B,#A89F92);--dead-bg:light-dark(#EFEBE4,#332D25);
--dash:color-mix(in srgb,var(--ink) 25%,transparent);--disp:"Mitr",system-ui,sans-serif;--pad:16px}}
:root[data-theme=light]{{color-scheme:light}}:root[data-theme=dark]{{color-scheme:dark}}
*{{box-sizing:border-box;min-width:0}}.nw{{white-space:nowrap}}
html{{scroll-padding-top:84px;-webkit-text-size-adjust:100%}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.7 "Noto Sans Thai Looped",system-ui,sans-serif;overflow-x:clip}}
@media(min-width:900px){{body{{font-size:17px}}:root{{--pad:24px}}}}
.sprite{{position:absolute;width:0;height:0;overflow:hidden}}
.i{{width:20px;height:20px;flex:none;vertical-align:-4px}}
a{{color:inherit}}
:focus-visible{{outline:3px solid var(--wait);outline-offset:3px;border-radius:8px}}
.w{{max-width:1200px;margin:0 auto;padding:0 var(--pad)}}
h1,h2,h3,.disp{{font-family:var(--disp);font-weight:600}}
h2{{font-size:24px;line-height:1.4;margin:0 0 4px}}h3{{font-size:19px;line-height:1.4;margin:0;font-weight:500}}
@media(min-width:900px){{h2{{font-size:30px}}h3{{font-size:20px}}}}
.lead{{color:var(--mute);margin:0 0 20px;max-width:65ch;font-size:17px}}@media(min-width:900px){{.lead{{font-size:18px}}}}
.meta{{color:var(--mute);font-size:14px;line-height:1.5;margin:10px 0 0}}
.up{{color:var(--buy)}}.dn{{color:var(--sell)}}.flat{{color:var(--mute)}}
.num,.money,.bv,.pv,dd,.stat b{{font-variant-numeric:tabular-nums}}
.card{{background:var(--card);border:2.5px solid var(--line);border-radius:20px;box-shadow:4px 4px 0 var(--shadow),inset 0 0 0 1px var(--hl);padding:16px}}
section{{padding-top:48px}}@media(min-width:900px){{section{{padding-top:64px}}}}
.sechead{{display:flex;gap:12px;align-items:flex-start;margin-bottom:8px}}.sechead .i{{width:32px;height:32px;margin-top:4px}}

/* nav */
nav.top{{position:sticky;top:0;z-index:5;background:var(--bg);border-bottom:2px dashed var(--dash)}}
nav.top .w{{display:flex;gap:8px;overflow-x:auto;padding-top:8px;padding-bottom:8px;scrollbar-width:thin}}
nav.top a{{flex:none;display:inline-flex;align-items:center;gap:6px;min-height:48px;padding:0 16px;border:2px solid var(--line);border-radius:999px;
background:var(--card);text-decoration:none;font-weight:600;font-size:15px;line-height:1.2}}
nav.top a:hover{{background:var(--gold-soft)}}

/* hero */
.hero{{background:var(--gold);color:#2B2118;border-bottom:2.5px solid #2B2118;padding:20px 0 28px}}
.hero .top{{display:grid;gap:20px}}
.sim,.price{{--gold-soft:#FFE9A8}}.sim{{display:inline-flex;align-items:center;gap:6px;border:2px solid #2B2118;border-radius:999px;padding:4px 14px;font-weight:600;font-size:15px;line-height:1.4;background:#FFF8E7}}
.hero h1{{font-size:clamp(30px,4.5vw,44px);line-height:1.3;margin:12px 0 6px}}
.hero .sub{{font-size:14px;line-height:1.5;margin:0}}
.price{{position:relative;background:#fff;color:#2B2118;border:2.5px solid #2B2118;border-radius:20px;box-shadow:4px 4px 0 #2B2118;padding:16px 96px 16px 18px}}
.price .lab{{display:flex;align-items:center;gap:8px;font-weight:600}}.price .lab .i{{width:24px;height:24px}}
.price b{{display:block;font:600 40px/1.15 var(--disp);margin:4px 0}}.price small{{font-size:14px;color:#6B5A45}}
.price .host{{position:absolute;right:-6px;top:-22px}}
.score{{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin-top:20px}}
.score .card{{padding:12px 14px;border-radius:16px;color:var(--ink)}}
.score .ic{{display:flex;align-items:center;gap:8px;color:var(--mute);font-size:14px;line-height:1.4}}.score .ic .i{{width:24px;height:24px;color:var(--ink)}}
.score .v{{display:flex;align-items:baseline;flex-wrap:wrap;gap:4px 8px;margin-top:2px}}.score b{{font:600 30px/1.2 var(--disp)}}.score small{{font-size:14px;color:var(--mute);line-height:1.4}}.score .chip{{padding:2px 8px;font-size:14px}}
@media(min-width:900px){{.hero{{padding:32px 0 36px}}.hero .top{{grid-template-columns:minmax(0,3fr) minmax(0,2fr);align-items:end}}
.price b{{font-size:56px}}.price{{padding-right:140px}}.price .host{{width:120px;height:120px;top:-34px;right:-10px}}.score{{grid-template-columns:repeat(4,minmax(0,1fr))}}}}

/* chips & pills */
.chip{{display:inline-flex;align-items:center;font:600 15px/1.2 "Noto Sans Thai Looped",sans-serif;border:2px solid currentColor;border-radius:999px;padding:5px 12px;white-space:nowrap}}
.c-up{{color:var(--buy);background:var(--buy-bg)}}.c-dn{{color:var(--sell);background:var(--sell-bg)}}.c-flat{{color:var(--mute);background:var(--bg)}}
.pill{{display:flex;align-items:center;gap:8px;min-height:40px;margin:8px 0 0;padding:6px 14px;border:2px solid currentColor;border-radius:999px;font-weight:600;font-size:15px;line-height:1.4}}
.pill .i{{width:24px;height:24px}}.pill span{{color:var(--ink)}}.pill b{{font-weight:600}}
.s-buy{{color:var(--buy);background:var(--buy-bg)}}.s-sell{{color:var(--sell);background:var(--sell-bg)}}
.s-wait{{color:var(--wait);background:var(--wait-bg)}}.s-dead{{color:var(--dead);background:var(--dead-bg)}}
.counts{{display:flex;flex-wrap:wrap;gap:8px;margin:0 0 16px}}.counts .pill{{margin:0;min-height:36px;padding:4px 12px}}
.vchip{{display:inline-flex;align-items:center;gap:4px;flex:none;border:2px solid currentColor;border-radius:999px;padding:1px 10px 1px 6px;font-weight:600;font-size:14px;line-height:1.4;white-space:nowrap}}
.v-keep{{color:var(--buy);background:var(--buy-bg)}}.v-watch{{color:var(--gold-text);background:var(--gold-soft)}}.v-retrain{{color:var(--sell);background:var(--sell-bg)}}

/* team cards */
.grid{{display:grid;gap:16px;grid-template-columns:minmax(0,1fr)}}
@media(min-width:600px){{.grid{{grid-template-columns:repeat(2,minmax(0,1fr))}}}}
@media(min-width:1024px){{.grid.g3{{grid-template-columns:repeat(3,minmax(0,1fr))}}}}
.team{{display:flex;flex-direction:column}}
.th{{display:grid;grid-template-columns:72px minmax(0,1fr);gap:12px;align-items:center;min-height:72px}}
.nick{{display:flex;flex-wrap:wrap;align-items:center;gap:4px 8px;margin:2px 0 0;color:var(--mute);font-size:15px;line-height:1.5}}
.money{{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;margin-top:10px}}
.money b{{font:600 30px/1.2 var(--disp)}}.money small{{font-size:16px;font-family:"Noto Sans Thai Looped",sans-serif;color:var(--mute);font-weight:400}}
@media(min-width:900px){{.money b{{font-size:32px}}}}
.money.dead b{{text-decoration:line-through;text-decoration-thickness:2px;color:var(--dead)}}
.t-dead{{background:var(--dead-bg)}}
details{{margin-top:auto;padding-top:4px}}
summary{{display:flex;align-items:center;gap:8px;min-height:48px;cursor:pointer;font-weight:600;color:var(--mute);list-style:none;border-radius:12px}}
summary::-webkit-details-marker{{display:none}}summary:hover{{color:var(--ink)}}
.chev{{transition:transform .2s}}details[open]>summary .chev{{transform:rotate(180deg)}}
.dl{{margin:0;padding:0 0 4px 20px;font-size:15px;line-height:1.6}}.dl li{{margin:4px 0}}

/* ruler */
.ruler{{margin-top:14px;padding-top:12px}}
.track{{position:relative;display:flex;height:12px;border:2px solid var(--line);border-radius:999px;margin:0 2px}}
.track i{{display:block;height:100%}}.track .lo{{background:var(--sell-bg);border-radius:999px 0 0 999px}}.track .hi{{flex:1;background:var(--buy-bg);border-radius:0 999px 999px 0}}
.track .ent{{position:absolute;top:-4px;bottom:-4px;width:3px;margin-left:-1.5px;background:var(--ink);border-radius:2px}}
.track .now{{position:absolute;top:-15px;width:0;height:0;margin-left:-8px;border:8px solid transparent;border-top:10px solid var(--ink);border-bottom:0}}
.rl{{display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap;margin-top:6px;font-size:14px;line-height:1.5;font-variant-numeric:tabular-nums}}
.rl span,.rc{{display:inline-flex;align-items:center;gap:4px}}.rc{{display:flex;justify-content:center;font-size:14px;line-height:1.5;color:var(--mute);font-variant-numeric:tabular-nums}}

/* mascots */
.mascot{{flex:none;overflow:visible}}
.bob{{animation:bob 2.4s ease-in-out infinite}}@keyframes bob{{50%{{transform:translateY(-3px)}}}}
.zz{{animation:zz 3s ease-in-out infinite;opacity:0}}@keyframes zz{{50%{{opacity:1;transform:translateY(-2px)}}}}
.still .bob,.still .zz{{animation:none}}.still .zz{{display:none}}

/* trades */
.trades{{list-style:none;margin:0;padding:4px 16px}}
.trow{{display:grid;grid-template-columns:40px minmax(0,1fr) auto;gap:12px;align-items:center;min-height:56px;padding:8px 0}}
.trow+.trow{{border-top:2px dashed var(--dash)}}
.tx b{{display:block;font-weight:600;line-height:1.4}}.tx small{{display:block;color:var(--mute);font-size:14px;line-height:1.5}}
.pv{{font:600 17px/1.3 var(--disp);text-align:right;white-space:nowrap}}
.empty{{display:flex;gap:16px;align-items:center}}.empty p{{margin:0;max-width:40ch}}

/* rules */
.rules{{display:grid;gap:16px;grid-template-columns:minmax(0,1fr)}}
@media(min-width:600px){{.rules{{grid-template-columns:repeat(2,minmax(0,1fr))}}}}@media(min-width:1024px){{.rules{{grid-template-columns:repeat(4,minmax(0,1fr))}}}}
.rule{{display:grid;grid-template-columns:56px minmax(0,1fr);gap:4px 14px;align-content:start}}.rule>*:not(.ic){{grid-column:2}}.rule .ic{{grid-row:span 2;display:grid;place-items:center;width:56px;height:56px;border-radius:50%;background:var(--gold-soft);border:2px solid var(--line)}}
@media(min-width:1024px){{.rule{{grid-template-columns:minmax(0,1fr)}}.rule>*:not(.ic){{grid-column:1}}.rule .ic{{grid-row:auto;margin-bottom:6px}}}}
.rule .ic .i{{width:32px;height:32px}}.rule p{{margin:0;color:var(--mute);font-size:15px;line-height:1.6}}
.spawn{{display:flex;align-items:center;gap:6px;margin-top:12px}}.spawn .arrow{{width:32px;height:16px;flex:none}}
.more{{margin-top:12px}}

/* schedule */
.steps{{list-style:none;margin:0;padding:0;display:grid;gap:12px;position:relative}}
.steps::before{{content:"";position:absolute;left:18px;top:20px;bottom:20px;width:4px;background:var(--gold);border-radius:2px}}
.step{{position:relative;display:grid;grid-template-columns:40px minmax(0,1fr);gap:12px;align-items:start;padding:10px 12px 10px 0;border-radius:16px}}
.step .node{{--gold-soft:#FFE9A8;display:grid;place-items:center;width:40px;height:40px;border-radius:50%;background:var(--gold);color:#2B2118;border:2.5px solid var(--line)}}
.step .node .i{{width:22px;height:22px}}
.step b{{display:block;font:500 19px/1.4 var(--disp)}}.step p{{margin:2px 0 0;font-size:15px;line-height:1.6;color:var(--mute)}}
.step.next{{background:var(--gold-soft)}}.nb{{display:inline-block;font:600 14px/1.4 "Noto Sans Thai Looped",sans-serif;border:2px solid var(--gold-text);color:var(--gold-text);border-radius:999px;padding:0 8px;margin-left:6px;vertical-align:3px}}
@media(min-width:900px){{.steps{{grid-template-columns:repeat(4,minmax(0,1fr));gap:16px}}.steps::before{{left:20px;right:20px;top:30px;bottom:auto;width:auto;height:4px}}
.step{{grid-template-columns:minmax(0,1fr);padding:10px 14px 14px}}}}

/* manager */
.lanes{{display:grid;gap:16px;grid-template-columns:minmax(0,1fr)}}@media(min-width:900px){{.lanes{{grid-template-columns:repeat(3,minmax(0,1fr))}}}}
.lane{{padding:0;overflow:hidden}}.lane h3{{display:flex;align-items:center;gap:8px;padding:10px 16px;border-bottom:2.5px solid var(--line)}}
.lane h3 .i{{width:24px;height:24px}}.lane .n{{margin-left:auto;font-size:16px}}
.l-keep h3{{background:var(--buy-bg);color:var(--buy)}}.l-watch h3{{background:var(--gold-soft);color:var(--gold-text)}}.l-retrain h3{{background:var(--sell-bg);color:var(--sell)}}
.lane h3 span{{color:var(--ink)}}
.figs{{display:flex;flex-wrap:wrap;gap:10px 4px;padding:10px 8px}}
figure{{margin:0;min-width:72px;max-width:9em;padding:0 4px;text-align:center}}figure .mascot{{display:block;margin:0 auto}}
figcaption{{font-size:14px;line-height:1.4;margin-top:4px}}
.boss{{display:grid;grid-template-columns:56px minmax(0,1fr);gap:16px;align-items:start;margin-top:24px}}
.bubble{{position:relative;border-radius:20px}}
.bubble::before{{content:"";position:absolute;left:-14px;top:18px;border:10px solid transparent;border-right:14px solid var(--line);border-left:0}}
.bubble::after{{content:"";position:absolute;left:-9px;top:21px;border:7px solid transparent;border-right:10px solid var(--card);border-left:0}}
.bubble h3{{margin-bottom:6px}}.bubble ul{{margin:0;padding-left:20px}}.bubble li{{margin:6px 0}}
@media(min-width:900px){{.boss{{grid-template-columns:96px minmax(0,1fr)}}}}

/* backtest */
.bars{{list-style:none;margin:0;padding:8px 16px}}
.brow{{display:grid;grid-template-columns:40px minmax(0,1fr) auto;grid-template-rows:auto auto;gap:2px 12px;align-items:center;padding:8px 0}}.brow .mascot{{grid-row:span 2}}.brow .bv{{grid-row:span 2}}
.brow+.brow{{border-top:2px dashed var(--dash)}}
.bn b{{display:block;font-weight:600;line-height:1.4}}.bn small{{display:block;font-size:14px;color:var(--mute);line-height:1.4}}
.btrack{{grid-column:2;grid-row:2;position:relative;height:16px;margin-bottom:4px}}
.btrack i{{position:absolute;top:0;height:14px;border:2px solid var(--line);border-radius:4px;box-shadow:3px 3px 0 var(--shadow)}}
.btrack .pos{{background:var(--gold)}}.btrack .neg{{background:var(--sell-bg)}}
.btrack .zero{{position:absolute;top:-3px;bottom:-1px;width:2px;background:var(--ink)}}
.btrack .ref{{position:absolute;top:-3px;bottom:-1px;border-left:2px dashed var(--wait)}}
.bv{{text-align:right;white-space:nowrap}}.bv b{{display:block;font:600 18px/1.3 var(--disp)}}.bv small{{display:block;font-size:14px;line-height:1.4;color:var(--mute)}}
.blegend{{display:grid;grid-template-columns:40px minmax(0,1fr);gap:12px;padding:12px 16px 0}}
.blegend .lt{{position:relative;height:24px}}.blegend .lt span{{position:absolute;top:0;white-space:nowrap;font-size:14px;line-height:1.5;color:var(--wait);font-weight:600;display:flex;align-items:center;gap:6px}}
.blegend .lt i{{display:block;width:0;height:18px;border-left:2px dashed var(--wait)}}
@media(min-width:900px){{.brow{{grid-template-columns:40px 15em minmax(0,1fr) 9em;grid-template-rows:auto}}.brow .mascot,.brow .bv{{grid-row:auto}}.btrack{{grid-column:auto;grid-row:auto;margin:0}}
.blegend{{grid-template-columns:40px 15em minmax(0,1fr) 9em}}.blegend .spacer{{grid-column:span 1}}.blegend .lt{{grid-column:3}}}}
.note{{display:flex;gap:12px;align-items:flex-start;background:var(--gold-soft);margin-top:20px}}.note .i{{width:32px;height:32px;margin-top:2px}}
.note ul{{margin:0;padding-left:20px}}.note li{{margin:2px 0}}.note details{{padding-top:4px}}.note p{{margin:0}}

/* github */
.gh{{display:flex;flex-direction:column;gap:2px;padding:14px 16px}}.fails{{margin-top:12px}}.fails .grid{{padding:4px 0 8px}}
.ghh{{display:flex;justify-content:space-between;align-items:flex-start;gap:12px}}
.stamp{{flex:none;transform:rotate(-8deg);border:2.5px solid currentColor;border-radius:10px;padding:2px 10px;font-weight:600;font-size:14px;line-height:1.5;margin:6px 4px 0 0;white-space:nowrap}}
.stamp.ok{{color:var(--buy);background:var(--buy-bg)}}.stamp.no{{color:var(--sell);background:var(--sell-bg)}}
.src{{display:flex;align-items:center;gap:6px;min-height:48px;color:var(--mute);font-size:14px;line-height:1.4;overflow-wrap:anywhere;text-underline-offset:3px}}
.src:hover{{color:var(--ink)}}
.stats{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin:0;padding-top:8px;border-top:2px dashed var(--dash)}}
.stats dt{{font-size:14px;color:var(--mute);line-height:1.4}}.stats dd{{margin:0;font:600 18px/1.3 var(--disp)}}

/* footer */
footer{{margin-top:64px;background:var(--gold-soft);border-top:2.5px solid var(--line);padding:32px 0 40px}}
.nextcard{{display:grid;grid-template-columns:64px minmax(0,1fr);gap:16px;align-items:start}}
.nextcard ul{{margin:4px 0 0;padding-left:20px}}
.links{{display:flex;flex-wrap:wrap;gap:8px;margin:20px 0}}
.links a{{display:inline-flex;align-items:center;gap:6px;min-height:48px;padding:0 16px;border:2px solid var(--line);border-radius:999px;background:var(--card);font-weight:600;text-decoration:none;box-shadow:3px 3px 0 var(--shadow)}}
.links a:active,nav.top a:active{{transform:translate(2px,2px);box-shadow:1px 1px 0 var(--shadow)}}
.disc{{font-size:14px;line-height:1.5;color:var(--mute);margin:0}}

@media(prefers-reduced-motion:reduce){{*,*::before,*::after{{animation:none!important;transition:none!important}}.zz{{opacity:1}}}}
</style></head><body>
{sprite()}
<nav class="top" aria-label="ไปที่หัวข้อ"><div class="w">{nav_html}</div></nav>

<header class="hero"><div class="w">
 <div class="top">
  <div><span class="sim">{icon("i-warn")}บัญชีจำลอง · ไม่ใช่เงินจริง</span>
  <h1>{nw(head)}</h1>
  <p class="sub">สนามแข่ง {len(teams)} ทีม · สัปดาห์ที่ {e(live["week"])} · อัปเดต {e(updated)} น. · เริ่มแข่ง {e(when(live["started"], False))}</p></div>
  <div class="price">{host("buy" if tot_ret >= 0 else "sell", 72)}
   <span class="lab">{icon("i-gold")}ราคาทองตอนนี้</span><b>{price:,.2f}</b><small>USD ต่อออนซ์ · อ้างอิงราคา PAXG</small></div>
 </div>
 <div class="score">
  <div class="card"><span class="ic">{icon("i-team")}ทีมยังรอด</span><span class="v"><b>{len(alive)}/{len(teams)}</b></span></div>
  <div class="card"><span class="ic">{icon("i-wallet")}เงินรวม USD</span><span class="v"><b>{total:,.0f}</b><span class="chip c-{tone(tot_ret)}">{pct(tot_ret, 1)}</span></span></div>
  <div class="card"><span class="ic">{icon(hold_icon)}ทีมถือไม้</span><span class="v"><b>{len(open_)}</b><small>Buy {n_buy} · Sell {n_sell}</small></span></div>
  <div class="card"><span class="ic">{icon("i-wait")}ทีมรอจังหวะ</span><span class="v"><b>{len(waiting)}</b></span></div>
 </div>
</div></header>

<main class="w">
<section id="teams"><h2>{teams_h2}</h2>
<p class="lead">เงิน = เงินในบัญชีรวมกำไร/ขาดทุนของไม้ที่ยังถืออยู่</p>
{counts}
<div class="grid g3">{cards}</div>
</section>

<section id="trades"><h2>{e(recent_h2)}</h2>
<p class="lead">ไม้ล่าสุดที่ปิดแล้ว เรียงจากใหม่ไปเก่า</p>
{recent}
</section>

<section id="rules"><h2>กติกา: ทุนทีมละ {cap:,.0f} USD เงินหมดคือตาย กำไร {first_spawn} ได้แตกทีม</h2>
<p class="lead">ทุกทีมเริ่มเท่ากัน ไม่มีเติมเงิน</p>
<div class="rules">
 <div class="card rule"><span class="ic">{icon("i-team")}</span><h3>ทีมละ 3 ตำแหน่ง</h3><p>คนคิดจังหวะ · คนดูตลาด · คนกดเทรด</p></div>
 <div class="card rule"><span class="ic">{icon("i-wallet")}</span><h3>ทุนทีมละ {cap:,.0f} USD</h3><p>ไม้ละ 0.01–{gold["max_lot"]} lot · เลเวอเรจ 1:{gold["leverage"]}</p>
  <details><summary>{icon("i-chev", "i chev")}ดูตัวเลขบัญชี</summary><ul class="dl"><li>1 lot = {gold["oz_per_lot"]} ออนซ์</li><li>สเปรด ${gold["spread"]:.2f}</li><li>โบรกบังคับปิดเมื่อมาร์จินเหลือ 50% (stop out)</li><li>SL (จุดตัดขาดทุน) · TP (จุดทำกำไร)</li></ul></details></div>
 <div class="card rule"><span class="ic">{icon("i-ghost")}</span><h3>เงินหมด = ตาย</h3><p>เปิดไม้เล็กสุดไม่ได้แล้ว ทีมจบ ไม่เติมเงิน</p></div>
 <div class="card rule"><span class="ic">{icon("i-trophy")}</span><h3>กำไรแรง = แตกทีม</h3><p>สัปดาห์เดียว {e(spawn_txt)} · ทีมลูกได้สูตรของแม่ไป</p>{parent_demo}</div>
</div></section>

<section id="schedule"><h2>ระบบเดินเอง: เช็คทุกชั่วโมง เรียนทุกคืน สรุปทุกเสาร์</h2>
<p class="lead">ไม่ต้องกดอะไร ระบบทำตามเวลานี้เอง</p>
<ol class="steps">
 <li class="step"><span class="node">{icon("i-clock")}</span><div><b>ทุกชั่วโมง</b><p>ทุกทีมดูกราฟใหม่ แล้วตัดสินใจเปิด/ปิดไม้</p></div></li>
 <li class="step next"><span class="node">{icon("i-book")}</span><div><b>{e(when(live["next_learn"]))} <span class="nb">ครั้งถัดไป</span></b><p>เรียนรู้ประจำวัน: ลองปรับสูตร เก็บเฉพาะที่ทดสอบแล้วดีขึ้น</p></div></li>
 <li class="step next"><span class="node">{icon("i-cal")}</span><div><b>{e(when(live["next_review"]))} <span class="nb">ครั้งถัดไป</span></b><p>สรุปสัปดาห์ที่ {e(live["week"])}: นับกำไร แตกทีม เก็บทีมที่ตาย</p></div></li>
 <li class="step"><span class="node">{icon("i-gh")}</span><div><b>ทุกเสาร์</b><p>หัวหน้ารีวิว และหาวิธีใหม่จาก GitHub มาสอบ</p></div></li>
</ol></section>

<section id="manager"><h2>{e(mgr_h2)}</h2>
<p class="lead">คำตัดสินจากรีวิวของหัวหน้าก่อนเริ่มแข่ง</p>
<div class="lanes">{"".join(lanes)}</div>
<div class="boss">{host("buy", 96, "ทองน้อย ผู้ช่วยหัวหน้า", "bossm")}<div class="card bubble"><h3>หัวหน้าสรุป</h3><ul>{bubble}</ul>{more}</div></div>
</section>

<section id="backtest"><h2>ย้อนหลัง 2 ปี: {n_beat} จาก {len(bt)} ทีมชนะการถือทองเฉยๆ</h2>
<p class="lead">ทดสอบกับช่วงที่ทีมไม่เคยเห็นตอนเรียน · ทุน {cap:,.0f} USD · ถือทองเฉยๆ ได้ {pct(bh)}</p>
<div class="card" style="padding:0">{bt_legend}<ul class="bars">{"".join(bt_rows)}</ul></div>
<div class="card note">{icon("i-warn")}<div><ul><li>ช่วงนั้นทองขึ้นแรง ตัวเลขจึงดูดีกว่าที่ควรหวัง</li>
<li>ตอนทองร่วง (ก.ย.–พ.ย. 2026) ทีมเทรนด์ชั้นนำขาดทุน 38–40%</li></ul>
<details><summary>{icon("i-chev", "i chev")}อ่านเพิ่ม</summary><p>ไม้ 0.05 lot บนทุน 1,000 USD เท่ากับใช้เลเวอเรจจริงราว 20 เท่า</p></details></div></div>
</section>

<section id="github"><h2>เรียนจาก GitHub: ผ่านการสอบ {n_pass} จาก {len(gh)} วิธี</h2>
<p class="lead">อ่านโค้ดที่คนแชร์ไว้ (ไม่รันโค้ดของใคร) แล้วเขียนใหม่ในระบบเรา สอบแบบเดียวกับทีมหลัก</p>
<div class="grid g3">{"".join(gh_cards)}</div>
{f'<details class="fails"><summary>{icon("i-chev", "i chev")}ดูวิธีที่ตกรอบ ({len(gh_fail)} วิธี)</summary><div class="grid g3">{"".join(gh_fail)}</div></details>' if gh_fail else ""}
<div class="card note">{icon("i-warn")}<ul><li>ระบบความผันผวนเป็นวิธีเดียวที่ทำกำไรได้ตอนทองร่วง (+31%) ซึ่งเป็นจุดอ่อนของทีมชั้นนำตอนนี้</li>
<li>ข้าม repo ที่ดูเป็นมัลแวร์ (อ้างว่าเป็น "official" แต่ไม่มีโค้ดจริง)</li></ul></div>
</section>
</main>

<footer><div class="w">
 <div class="card nextcard">{host("wait", 64, "ทองน้อย")}<div><h3>ต่อจากนี้</h3><ul>
  <li>ตอนนี้ระบบเดินจากเครื่องของ Claude</li>
  <li>สร้าง repo trading-arena บน GitHub (Public) แล้วจะมีหน้าเว็บสดที่ขยับทุก 5 วินาที</li></ul></div></div>
 <div class="links" role="navigation" aria-label="รายงานอื่น">{"".join(f'<a href="{u}">{icon("i-link")}{t}</a>' for u, t in LINKS)}</div>
 <p class="disc">บัญชีจำลอง ไม่ได้ส่งคำสั่งไปโบรกเกอร์ใดๆ ไม่ใช่คำแนะนำการลงทุน · หน้านี้เป็นภาพ ณ {e(updated)} น.</p>
</div></footer>
</body></html>"""


def write(path=os.path.join(HERE, "docs", "summary.html")):
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(build())
    return path


if __name__ == "__main__":
    print(write())
