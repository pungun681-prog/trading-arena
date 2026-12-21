"""Builds a single static HTML dashboard from the arena state."""
import html
import json

from . import toon_style
from .engine import fmt
from .library import CREDITS, LIBRARY
from .learning import FILTER_TH as LEARN_FILTER_TH
from .playbooks import PLAYBOOKS
from .summary_art import icon, mascot

STRAT_TH = {
    "ema_cross": "EMA ตัดกัน", "rsi_reversion": "RSI กลับตัว", "bollinger_reversion": "Bollinger กลับตัว",
    "donchian_breakout": "Donchian เบรกเอาต์", "macd": "MACD", "momentum": "โมเมนตัม",
}
FILTER_TH = {
    "none": "ไม่กรอง", "trend_ema200": "ตามเทรนด์ EMA200", "adx_trending": "เทรดเฉพาะตลาดมีเทรนด์",
    "adx_ranging": "เทรดเฉพาะตลาดไซด์เวย์", "volatility_band": "กรองความผันผวน",
}


def team_row(t, cap):
    g = t["genome"]
    pos = t.get("position")
    st = "dead" if "died" in t else ("buy" if pos["dir"] > 0 else "sell") if pos else "wait"
    return {
        "key": g["strategist"]["strategy"], "state": st,
        # toon mascot (trusted SVG made here, not data): face follows the team's state, egg badge for child teams
        "m": mascot(g["strategist"]["strategy"], st, t["id"], 64, child=t["generation"] >= 2),
        "id": t["id"], "parent": t["parent"], "gen": t["generation"], "born": fmt(t["born"]),
        "symbol": "XAUUSD" if g.get("market") == "gold" else g["symbol"].replace("USDT", ""), "tf": g["timeframe"],
        "strategist": (PLAYBOOKS[g["strategist"]["strategy"]]["name"] if g["strategist"]["strategy"] in PLAYBOOKS else STRAT_TH[g["strategist"]["strategy"]]) + (" (ชอร์ตได้)" if g["strategist"]["allow_short"] else ""),
        "params": g["strategist"]["params"],
        "analyst": LEARN_FILTER_TH[g["analyst"]["filter"]],
        "trader": (f"เสี่ยง {g['trader']['risk_pct']:.1%}/ไม้ (สูงสุด 0.05 lot)" if "risk_pct" in g["trader"] else f"ไม้ละ {g['trader']['size']:.0%}")
                  + f" · SL {g['trader']['stop_atr']:.1f} ATR · TP {g['trader']['tp_atr']:.1f} ATR",
        "equity": round(t["equity"], 2), "total": round(t["equity"] / cap - 1, 4),
        "week": round(t["equity"] / t["period_start_equity"] - 1, 4) if "died" not in t else None,
        "trades": t["n_trades"], "winrate": round(t["wins"] / t["n_trades"], 3) if t["n_trades"] else None,
        "open": ({"dir": t["position"]["dir"], "entry": t["position"]["entry"], "lots": t["position"].get("lots")} if t.get("position") else None),
        "died_week": t.get("died_week"), "cause": t.get("cause"), "weekly": t["weekly"],
        "last_trades": t["trades"][-5:],
        "confirm": (lambda c: f"{PLAYBOOKS[c['strategy']]['name']} ({PLAYBOOKS[c['strategy']].get('by', '')})" if c else None)(g["strategist"].get("confirm")),
        "trail": g["trader"].get("trail_atr"),
        "learned": t.get("learned", 0),
        "journal": [{"t": fmt(e["t"])[:10], "adopted": e["adopted"], "inherited": e.get("inherited_from"),
                     "base": [e["base_recent"], e["base_long"]],
                     "tested": [{"role": x["role"], "source": x["source"], "what": x["what"], "recent": x["recent"],
                                 "long": x["long"], "passed": x["passed"]} for x in e["tested"]]}
                    for e in t.get("journal", [])[-7:]][::-1],
    }


def build(st, title="สนามแข่ง 10 ทีมเทรดทอง"):
    cap = st["config"]["capital"]
    payload = {
        "title": title, "updated": fmt(st["clock"]), "week": st["week"], "next_review": fmt(st["next_review"]),
        "config": st["config"],
        "alive": [team_row(t, cap) for t in st["teams"]],
        "dead": [team_row(t, cap) for t in st["graveyard"]],
        "reviews": [{"week": r["week"], "bust": r.get("bust", []), "t": fmt(r["t"]), "rows": r["rows"], "disbanded": r["disbanded"],
                     "spawned": r["spawned"], "refill": r.get("refill", []), "alive_after": r["alive_after"]}
                    for r in st["reviews"]],
        "events": [{"t": fmt(e["t"]), "msg": e["msg"]} for e in st["events"][-40:]][::-1],
        "simulated": st.get("simulated", False),
        "library": [{"name": v["name"], "by": v["by"], "source": v["source"], "idea": v["idea"]} for v in LIBRARY.values()]
                   + [{"name": PLAYBOOKS[k]["name"], "by": by, "source": src, "idea": PLAYBOOKS[k]["idea"]} for k, (by, src) in CREDITS.items()],
        "ic": {k: icon("i-" + k) for k in ("buy", "sell", "wait", "idea", "chart", "trade", "book", "retrain", "team", "ghost",
                                            "wallet", "trophy", "warn", "bell", "egg", "chev")},
    }
    data = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    I = icon
    active = "replay.html" if st.get("simulated") else "arena.html"
    body = f"""
<header class="hero"><div class="w">
 <span class="sim">{I("i-warn")}บัญชีจำลอง · ไม่ใช่เงินจริง</span>
 <h1 id="title"></h1>
 <p class="sub" id="sub"></p>
 <div id="banner"></div>
 <div class="figs2" id="tiles"></div>
</div></header>
<main class="w">
<section><div class="sechead">{I("i-cal")}<h2>ผลตอบแทนรายสัปดาห์ของแต่ละทีม</h2></div>
<div class="card"><div class="weeksel"><label for="wk">สัปดาห์</label> <select id="wk"></select></div><p class="sub" id="wkinfo"></p><div id="chart"></div></div></section>

<section><div class="sechead">{I("i-team")}<h2>ทีมที่ยังอยู่ (เรียงตามผลตอบแทนรวม)</h2></div>
<div class="grid" id="alive"></div></section>

<section><div class="sechead">{I("i-retrain")}<h2>สมุดการเรียนรู้ของแต่ละทีม</h2></div>
<p class="lead">ทุกวันหลังตลาดนิวยอร์กปิด (05:30 น. เวลาไทย) ทั้ง 3 ฝ่ายของทุกทีมนำไอเดียใหม่มาทดสอบ ไอเดียจะถูกนำไปใช้ก็ต่อเมื่อดีขึ้นใน 3 เดือนล่าสุด และไม่แย่ลงในรอบ 1 ปี</p>
<div class="card journal" id="journal"></div></section>

<section><div class="sechead">{I("i-book")}<h2>ห้องสมุดความรู้</h2></div>
<p class="lead">วิธีเทรดที่นักเทรดชื่อดังเผยแพร่ไว้ในหนังสือ ทีมหยิบไปทดลองได้ทุกวัน (ไม่ใช่การลอกออเดอร์จริงของคนเหล่านี้)</p>
<div class="lib" id="lib"></div></section>

<section><div class="sechead">{I("i-bell")}<h2>บันทึกเหตุการณ์</h2></div>
<ul class="card ev" id="events"></ul><div id="evmore"></div></section>

<section><div class="sechead">{I("i-ghost")}<h2>ทีมที่เจ๊ง / ถูกยุบ</h2></div>
<div class="grid" id="dead"></div></section>

<section><div class="sechead">{I("i-trophy")}<h2>กติกา</h2></div>
<div class="card"><ul class="rules" id="rules"></ul></div></section>
<div id="tip"></div>
</main>
{toon_style.footer("บัญชีจำลอง (paper trade) ไม่ได้ส่งคำสั่งไปโบรกเกอร์ใดๆ ไม่ใช่คำแนะนำการลงทุน", active)}"""
    desc = ("แดชบอร์ดสนามแข่งทีมเทรดทองแบบจำลอง สไตล์การ์ตูน: ผลตอบแทนรายสัปดาห์ การ์ดทีมพร้อมมาสคอตตามสถานะ "
            "สมุดการเรียนรู้ ห้องสมุดความรู้ บันทึกเหตุการณ์ ทีมที่ถูกยุบ และกติกา")
    return toon_style.page(title, desc, body, CSS, SCRIPT.replace("__DATA__", data), active)


CSS = """
.hero h1{font-size:clamp(28px,4.2vw,42px)}
.hero .banner{margin-top:12px;color:var(--ink)}
.weeksel{display:flex;flex-wrap:wrap;align-items:center;gap:8px 12px;font-weight:600}
#chart{margin-top:8px;overflow-x:auto}
#chart svg text{fill:var(--mute);font-size:13px;font-family:"Noto Sans Thai Looped",sans-serif}
.grid{display:grid;gap:16px;grid-template-columns:minmax(0,1fr)}
@media(min-width:600px){.grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(min-width:1024px){.grid{grid-template-columns:repeat(3,minmax(0,1fr))}}
.team .th{grid-template-columns:64px minmax(0,1fr);min-height:64px}
.kid{display:inline-flex;align-items:center;gap:4px;border:2px solid var(--gold-text);color:var(--gold-text);background:var(--gold-soft);border-radius:999px;padding:0 10px 0 6px;font-weight:600;font-size:14px;line-height:1.6;white-space:nowrap}
.kid .i{width:18px;height:18px}
.chipp{font-family:ui-monospace,monospace;font-size:13px;background:var(--bg);border:1.5px dashed var(--dash);border-radius:8px;padding:0 6px;overflow-wrap:anywhere}
.journal{padding:4px 16px}.journal>details{margin:0;padding:0}.journal>details+details{border-top:2px dashed var(--dash)}
.journal summary{color:var(--ink);font-weight:600;line-height:1.5;padding:8px 0}
.jr{margin:0 0 12px 30px}
.lib{display:grid;gap:12px;grid-template-columns:minmax(0,1fr)}@media(min-width:600px){.lib{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(min-width:1024px){.lib{grid-template-columns:repeat(3,minmax(0,1fr))}}
.lib .card{padding:14px 16px}.lib h3{font-size:18px}.lib p{margin:4px 0 0;font-size:15px;line-height:1.6}.lib .by{color:var(--mute);font-size:14px;overflow-wrap:anywhere}
.ev{list-style:none;margin:0;padding:4px 16px}.ev li{display:grid;grid-template-columns:24px minmax(0,1fr);gap:10px;padding:10px 0;line-height:1.6}
.ev li+li{border-top:2px dashed var(--dash)}.ev .i{width:24px;height:24px;margin-top:2px;color:var(--mute)}.ev small{display:block;color:var(--mute);font-size:14px}
.rules{margin:0;padding-left:20px}.rules li{margin:6px 0;line-height:1.6}
.empty{color:var(--mute)}
"""

SCRIPT = r"""<script>
{
const D = __DATA__;
const IC = D.ic;
const $ = id => document.getElementById(id);
const pct = v => v == null ? "–" : (v > 0 ? "+" : v < 0 ? "−" : "") + Math.abs(v * 100).toFixed(2) + "%";
const CUR = D.config.market === "gold" ? " USD" : " ฿";
const thb = v => v.toLocaleString("th-TH", {maximumFractionDigits: 0}) + CUR;
const cls = v => v == null ? "flat" : v > 0 ? "up" : v < 0 ? "dn" : "flat";
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const small = s => s.replace('width="64" height="64"', 'width="40" height="40"').replace('class="mascot ', 'class="mascot still ');

$("title").textContent = D.title;
$("sub").textContent = `อัปเดต ${D.updated} (เวลาไทย) · สัปดาห์ที่ ${D.week} · สรุปผลครั้งถัดไป ${D.next_review}`;
if (D.simulated) $("banner").innerHTML = `<div class="card note banner">${IC.warn}<p>ข้อมูลชุดนี้เป็น<b>การจำลองย้อนหลัง</b> (replay) ไม่ใช่ forward test จริง</p></div>`;

const alive = [...D.alive].sort((a, b) => b.total - a.total);
const total = alive.reduce((s, t) => s + t.equity, 0);
const best = alive[0];
$("tiles").innerHTML = [
  ["team", "ทีมที่ยังอยู่", alive.length, ""],
  ["ghost", "ถูกยุบไปแล้ว", D.dead.length, ""],
  ["wallet", "เงินรวมของทีมที่อยู่", thb(total), ""],
  ["trophy", "ทีมนำ", best ? esc(best.id) : "–", best ? `<span class="${cls(best.total)}">${pct(best.total)}</span>` : ""],
].map(([ic, k, v, s]) => `<div class="card"><span class="ic">${IC[ic]}${k}</span><b>${v}</b>${s ? `<small>${s}</small>` : ""}</div>`).join("");

function roles(t) {
  return `<ul class="roles">
  <li>${IC.idea}<span><b>กลยุทธ์:</b> ${esc(t.strategist)} <span class="chipp">${esc(Object.entries(t.params).map(([k,v])=>k+"="+v).join(" "))}</span></span></li>
  <li>${IC.chart}<span><b>วิเคราะห์:</b> ${esc(t.analyst)}</span></li>
  ${t.confirm ? `<li>${IC.book}<span><b>ใช้วิธียืนยัน:</b> ${esc(t.confirm)}</span></li>` : ""}
  <li>${IC.trade}<span><b>เทรด:</b> ${esc(t.trader)}${t.trail ? " · trailing " + esc(t.trail) + " ATR" : ""}</span></li>
  <li>${IC.retrain}<span><b>เรียนรู้แล้วนำมาใช้:</b> ${esc(t.learned)} ครั้ง</span></li></ul>`;
}
const posPill = t => t.open
  ? `<p class="pill s-${t.open.dir > 0 ? "buy" : "sell"}">${IC[t.open.dir > 0 ? "buy" : "sell"]}<span>ถือ ${t.open.dir > 0 ? "Buy" : "Sell"} ${t.open.lots ? t.open.lots.toFixed(2) + " lot " : ""}@ ${t.open.entry.toPrecision(6)}</span></p>`
  : `<p class="pill s-wait">${IC.wait}<span>ไม่มีสถานะ · รอจังหวะ</span></p>`;
const head = t => `<div class="th">${t.m}<div class="tn"><h3>${esc(t.id)} · ${esc(t.strategist)}</h3>
  <p class="nick"><span>${esc(t.symbol)} ${esc(t.tf)} · รุ่น ${esc(t.gen)}${t.parent ? " · ลูกของ " + esc(t.parent) : ""}</span>${t.gen > 1 ? `<span class="kid">${IC.egg}ทีมลูก</span>` : ""}</p></div></div>`;

$("alive").innerHTML = alive.map(t => `<article class="card team t-${t.state}">${head(t)}
  <div class="money"><b>${thb(t.equity).replace(CUR, "")} <small>${CUR.trim()}</small></b><span class="chip c-${cls(t.total)}">${pct(t.total)}</span></div>
  <p class="sub" style="margin:2px 0 0">สัปดาห์นี้ <b class="${cls(t.week)}">${pct(t.week)}</b> · ไม้ / ชนะ ${esc(t.trades)} / ${t.winrate == null ? "–" : (t.winrate * 100).toFixed(0) + "%"}</p>
  ${posPill(t)}
  <details><summary>${IC.chev}ดูสมาชิก 3 ฝ่าย</summary>${roles(t)}</details></article>`).join("") ||
  `<p class="empty">ไม่มีทีมเหลือแล้ว</p>`;

$("dead").innerHTML = [...D.dead].reverse().map(t => `<article class="card team t-dead">${head(t)}
  <div class="money dead"><b>${thb(t.equity).replace(CUR, "")} <small>${CUR.trim()}</small></b><span class="chip c-${cls(t.total)}">${pct(t.total)}</span></div>
  <p class="pill s-dead">${IC.ghost}<span>ออกสัปดาห์ที่ ${esc(t.died_week)} · ${t.cause === "bust" ? "เจ๊ง" : "ยุบ"}</span></p>
  <details><summary>${IC.chev}ดูสมาชิก 3 ฝ่าย</summary>${roles(t)}</details></article>`).join("") ||
  `<p class="empty">ยังไม่มีทีมถูกยุบ</p>`;

const ROLE = {strategist: "กลยุทธ์", analyst: "วิเคราะห์", trader: "เทรด"};
$("journal").innerHTML = alive.map(t => `<details><summary>${IC.chev}${small(t.m)}<span>${esc(t.id)} · ${esc(t.strategist)} — เรียนรู้แล้วนำมาใช้ ${esc(t.learned)} ครั้ง${t.journal[0]?.adopted ? ` · ล่าสุด: ${esc(t.journal[0].adopted)}` : ""}</span></summary>
  ${t.journal.map(e => `<div class="jr"><b>${esc(e.t)}</b>${e.inherited ? ` (สืบทอดจากทีม ${esc(e.inherited)})` : ""} ${e.adopted ? `<span class="ok">นำไปใช้: ${esc(e.adopted)}</span>` : `<span class="no">ยังไม่มีไอเดียไหนดีพอ</span>`} <span class="no">(สูตรปัจจุบัน: 3 เดือน ${pct(e.base[0])} / 1 ปี ${pct(e.base[1])})</span>
  <ul>${e.tested.map(x => `<li>${esc(ROLE[x.role] || x.role)} · <i>${esc(x.source)}</i> · ${esc(x.what)} → 3 เดือน ${pct(x.recent)} / 1 ปี ${pct(x.long)} ${x.passed ? "<span class=ok>ผ่าน</span>" : "<span class=no>ไม่ผ่าน</span>"}</li>`).join("")}</ul></div>`).join("") || `<div class="jr sub">ยังไม่มีบันทึก</div>`}</details>`).join("");
$("lib").innerHTML = D.library.map(l => `<article class="card"><h3>${esc(l.name)}</h3><p class="by">${esc(l.by)} · ${esc(l.source)}</p><p>${esc(l.idea)}</p></article>`).join("");
const ev = e => `<li>${IC.bell}<span>${esc(e.msg)}<small>${esc(e.t)}</small></span></li>`;
$("events").innerHTML = D.events.slice(0, 8).map(ev).join("") || `<li>${IC.bell}<span>ยังไม่มีเหตุการณ์</span></li>`;
if (D.events.length > 8) $("evmore").innerHTML = `<details class="more"><summary>${IC.chev}ดูเหตุการณ์ก่อนหน้า ${D.events.length - 8} รายการ</summary><ul class="card ev">${D.events.slice(8).map(ev).join("")}</ul></details>`;

const c = D.config;
$("rules").innerHTML = [
  `เริ่ม ${c.initial_teams} ทีม ทีมละ 3 ฝ่าย (กลยุทธ์ · วิเคราะห์ข้อมูล · เทรด) ได้ทุนทีมละ ${thb(c.capital)}`,
  c.market === "gold" ? `เทรดทองคำ XAUUSD แบบบัญชี forex ไม้ 0.01–0.05 lot · margin 1:100 · เงินไม่พอวาง margin 0.01 lot = เงินหมด ออกจากการแข่งทันที`
                      : `เงินของทีมเหลือต่ำกว่า ${thb(c.bust_below_thb)} เมื่อไหร่ = เจ๊ง ออกจากการแข่งทันที`,
  `สรุปผลทุกสัปดาห์ตอนตลาดทองปิด: เสาร์ 05:00 น. เวลาไทย (ศุกร์ 22:00 UTC)`,
  `เรียนรู้ทุกวันจันทร์–ศุกร์ 05:30 น. เวลาไทย: ทั้ง 3 ฝ่ายเสนอไอเดียใหม่ (ปรับสูตร · ยืมวิธีจากห้องสมุดนักเทรดชื่อดัง · ตัวกรองตลาด · บริหารเงิน · เรียนจากทีมที่นำ) นำไปใช้เมื่อผ่านเกณฑ์ ทีมละไม่เกิน 1 เรื่องต่อวัน`,
  ...(c.disband_after_losing_weeks ? [`ขาดทุนติดต่อกัน ${c.disband_after_losing_weeks} สัปดาห์ → ยุบทีม`] : []),
  ...c.spawn_rules.map(r => `ผลตอบแทนสัปดาห์ ≥ ${pct(r.min_return)} → ตั้งทีมใหม่ ${r.new_teams} ทีม (ทีมลูกได้สูตรของทีมแม่ที่ปรับเล็กน้อย และได้ทุนใหม่ ${thb(c.capital)})`),
  c.min_teams ? `ถ้าเหลือน้อยกว่า ${c.min_teams} ทีม จะตั้งทีมสุ่มใหม่เติมให้ครบ` : `ไม่มีการเติมทีมอัตโนมัติ (ยุบหมดคือจบ)`,
  c.market === "gold" ? `spread 0.30 + slippage 0.05 ดอลลาร์ต่อฝั่ง · swap ทุกคืน · เป็นการเทรดกระดาษ (paper trade) ไม่มีเงินจริง`
                      : `ค่าธรรมเนียม 0.1% ต่อฝั่ง + slippage 0.05% · ไม่ใช้เลเวอเรจ · เป็นการเทรดกระดาษ (paper trade) ไม่มีเงินจริง`,
].map(x => `<li>${x}</li>`).join("");

// ---- weekly diverging bar chart
const tip = $("tip");
function showTip(e, h) { tip.innerHTML = h; tip.style.display = "block"; tip.style.left = Math.min(e.clientX + 12, innerWidth - 270) + "px"; tip.style.top = (e.clientY + 12) + "px"; }
function hideTip() { tip.style.display = "none"; }
const wk = $("wk");
wk.innerHTML = D.reviews.map((r, i) => `<option value="${i}">สัปดาห์ที่ ${r.week} (${esc(r.t)})</option>`).reverse().join("") + `<option value="live">สัปดาห์นี้ (ยังไม่จบ)</option>`;
function draw() {
  let rows, info = "";
  if (wk.value === "live") rows = D.alive.map(t => ({id: t.id, return: t.week, equity: t.equity}));
  else {
    const r = D.reviews[+wk.value]; rows = r.rows;
    info = `เจ๊ง: ${r.bust.join(", ") || "–"} · ยุบ: ${r.disbanded.join(", ") || "–"} · ตั้งใหม่: ${r.spawned.join(", ") || "–"}`;
  }
  $("wkinfo").textContent = info;
  rows = [...rows].sort((a, b) => b.return - a.return);
  if (!rows.length) { $("chart").innerHTML = `<div class="sub">ยังไม่มีข้อมูล</div>`; return; }
  const W = Math.max(Math.min($("chart").clientWidth || 900, 1100), 280), rowH = 30, padL = 48, padR = 70, H = rows.length * rowH + 30;
  const mx = Math.max(0.01, ...rows.map(r => Math.abs(r.return)));
  const x = v => padL + (W - padL - padR) / 2 + v / mx * (W - padL - padR) / 2;
  const x0 = x(0);
  let s = `<svg width="${W}" height="${H}" role="img" aria-label="ผลตอบแทนรายสัปดาห์">`;
  (W < 520 ? [-1, 1] : [-1, -0.5, 0.5, 1]).forEach(f => s += `<line x1="${x(f*mx)}" x2="${x(f*mx)}" y1="0" y2="${H-22}" stroke="var(--dash)" stroke-dasharray="4 4"/><text x="${x(f*mx)}" y="${H-6}" text-anchor="middle">${pct(f*mx)}</text>`);
  rows.forEach((r, i) => {
    const y = i * rowH + 3, w = Math.abs(x(r.return) - x0), bx = Math.min(x0, x(r.return));
    const col = r.return >= 0 ? "var(--buy)" : "var(--sell)";
    s += `<g class="bar" data-i="${i}"><rect x="0" y="${y-2}" width="${W}" height="${rowH}" fill="transparent"/>
      <text x="${padL-8}" y="${y+16}" text-anchor="end" style="fill:var(--ink);font-weight:600">${esc(r.id)}</text>
      <rect x="${bx}" y="${y+3}" width="${Math.max(w,1)}" height="${rowH-10}" rx="4" fill="${col}" stroke="var(--line)" stroke-width="2"/>
      <text x="${r.return >= 0 ? x(r.return)+6 : x0+6}" y="${y+16}">${pct(r.return)}</text></g>`;
  });
  s += `<line x1="${x0}" x2="${x0}" y1="0" y2="${H-22}" stroke="var(--ink)" stroke-width="2"/></svg>`;
  $("chart").innerHTML = s;
  $("chart").querySelectorAll(".bar").forEach(g => {
    const r = rows[+g.dataset.i];
    g.addEventListener("mousemove", e => showTip(e, `<b>${esc(r.id)}</b><br>ผลตอบแทน ${pct(r.return)}<br>เงิน ${thb(r.equity)}`));
    g.addEventListener("mouseleave", hideTip);
  });
}
wk.onchange = draw; draw(); addEventListener("resize", draw);
}
</script>"""
