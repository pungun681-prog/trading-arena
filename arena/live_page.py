"""Builds the LIVE page docs/index.html once (static file on GitHub Pages; rebuild only when the look changes).

The page itself is plain HTML + JS: it fetches live.json every 60 s and the gold price from Binance every 5 s,
and works out each open position's floating P&L in the browser. The toon art (icon sprite, team mascots in every
state, host mascot) is generated here from arena/summary_art.py and embedded as a JS map, so nothing remote is loaded.

    python3 -m arena.live_page          # writes docs/index.html
"""
import json
import os

from . import toon_style
from .playbooks import PLAYBOOKS
from .summary_art import BODIES, NICK, host, icon, mascot

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATES = ("buy", "sell", "wait", "dead")
LABEL = "@@L@@"   # replaced by the (escaped) team name in the browser


def art():
    m = {}
    for k in BODIES:
        m[k] = {}
        for st in STATES:
            m[k][st] = mascot(k, st, LABEL, 72)
            m[k][st + "_c"] = mascot(k, st, LABEL, 72, child=True)
    h = {st: host(st, 72) for st in ("buy", "sell", "wait")}
    return m, h


CSS = """.tvbox{padding:8px}.tvc{height:420px;margin-top:8px}@media(max-width:600px){.tvc{height:320px}}

.hero h1{font-size:clamp(28px,4.2vw,42px)}
.price .pxinfo{display:block;font-size:14px;color:#6B5A45;line-height:1.4;margin-top:2px}
.price b{transition:color .3s}
.grid{display:grid;gap:16px;grid-template-columns:minmax(0,1fr)}
@media(min-width:600px){.grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(min-width:1024px){.grid{grid-template-columns:repeat(3,minmax(0,1fr))}}
.team .meta2{margin:8px 0 0;color:var(--mute);font-size:14px;line-height:1.5}
.wkline{margin:2px 0 0;font-size:14px;color:var(--mute)}.wkline b{font-weight:600}
.kid{display:inline-flex;align-items:center;gap:4px;border:2px solid var(--gold-text);color:var(--gold-text);background:var(--gold-soft);border-radius:999px;padding:0 10px 0 6px;font-weight:600;font-size:14px;line-height:1.6;white-space:nowrap}
.kid .i{width:18px;height:18px}
.ttrades{list-style:none;margin:8px 0 0;padding:0}.ttrades li{display:flex;justify-content:space-between;gap:8px;padding:6px 0;border-top:2px dashed var(--dash);font-size:14px;line-height:1.5}
.ttrades li b{font-variant-numeric:tabular-nums;white-space:nowrap}
.ev{list-style:none;margin:0;padding:4px 16px}.ev li{display:grid;grid-template-columns:24px minmax(0,1fr);gap:10px;padding:10px 0;line-height:1.6}
.ev li+li{border-top:2px dashed var(--dash)}.ev .i{width:24px;height:24px;margin-top:2px;color:var(--mute)}.ev small{display:block;color:var(--mute);font-size:14px}
.lib{display:grid;gap:12px;grid-template-columns:minmax(0,1fr)}@media(min-width:600px){.lib{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(min-width:1024px){.lib{grid-template-columns:repeat(3,minmax(0,1fr))}}
.lib .card{padding:14px 16px}.lib h3{font-size:18px}.lib p{margin:4px 0 0;font-size:15px;line-height:1.6}.lib .by{color:var(--mute);font-size:14px;overflow-wrap:anywhere}
.empty{display:flex;gap:16px;align-items:center}.empty p{margin:0;max-width:44ch}
.foot-note{font-size:14px;line-height:1.6;color:var(--mute);margin:24px 0 0;max-width:80ch}
"""

BODY = """
<header class="hero"><div class="w">
 <div class="top">
  <div><span class="sim">__WARN__บัญชีจำลอง · ไม่ใช่เงินจริง</span>
  <h1 id="head">กำลังโหลดสนามแข่ง…</h1>
  <p class="sub" id="sub">กำลังโหลด…</p>
  <div class="pills" id="pills"></div></div>
  <div class="price"><span id="hostm"></span>
   <span class="lab">__GOLD__ราคาทองตอนนี้ (XAUUSD)</span><b id="px">–</b><small>USD ต่อออนซ์ · อ้างอิงราคา PAXG</small><span class="pxinfo" id="pxinfo"></span></div>
 </div>
 <div class="figs2" id="figs"></div>
</div></header>

<main class="w">
<div id="banner"></div>
<section id="tvchart" hidden><div class="sechead">__GOLD__<h2>กราฟทองสด XAUUSD</h2></div>
<p class="lead">ราคาจริงจาก TradingView ขยับตลอดเวลา (ส่วนกำไรขาดทุนของทีมยังคำนวณจากราคา PAXG ที่ระบบใช้)</p>
<div class="card tvbox"><div class="tradingview-widget-container" id="tvq"></div><div class="tradingview-widget-container tvc" id="tvc"></div></div>
</section>
<section id="teams"><div class="sechead">__TEAM__<h2 id="teams-h">ทีมทั้งหมด</h2></div>
<p class="lead">เงิน = เงินในบัญชีรวมกำไร/ขาดทุนลอยของไม้ที่ยังถือ (คำนวณสดจากราคาล่าสุด)</p>
<div class="seg" role="group" aria-label="ตัวกรองทีม">
  <button data-f="all" aria-pressed="true">__TEAMI__ทั้งหมด</button>
  <button data-f="open" aria-pressed="false">__BUYI__ถือไม้อยู่</button>
  <button data-f="flat" aria-pressed="false">__WAITI__ไม่มีไม้</button>
  <button data-f="dead" aria-pressed="false">__GHOSTI__ตายแล้ว</button>
</div>
<div class="grid" id="grid"></div>
</section>

<section id="trades"><div class="sechead">__ENTRY__<h2 id="trades-h">ไม้ล่าสุดของทุกทีม</h2></div>
<p class="lead">ไม้ที่ปิดแล้ว เรียงจากใหม่ไปเก่า (40 ไม้ล่าสุด)</p>
<div id="tradelist"></div>
</section>

<section id="events"><div class="sechead">__BELL__<h2>บันทึกเหตุการณ์</h2></div>
<p class="lead">ทุกอย่างที่เกิดในสนาม: เปิด/ปิดไม้ เรียนรู้ สรุปสัปดาห์ แตกทีม</p>
<ul class="card ev" id="evlist"></ul>
<div id="evmore"></div>
</section>

<section id="lib"><div class="sechead">__BOOK__<h2>ห้องสมุดความรู้</h2></div>
<p class="lead">วิธีเทรดที่นักเทรดชื่อดังเผยแพร่ไว้ ทีมหยิบไปทดลองได้ทุกวัน (ไม่ใช่การลอกออเดอร์จริงของคนเหล่านี้)</p>
<div class="lib" id="liblist"></div>
<p class="foot-note">เทรดกระดาษ (paper trade) ไม่ใช่เงินจริง · ราคาจาก PAXG/USDT บน Binance ซึ่งผูกกับทอง 1 ออนซ์ · ทีมตัดสินใจทุกชั่วโมงเมื่อแท่งเทียนปิด ส่วนกำไร/ขาดทุนลอยบนหน้านี้คำนวณสดจากราคาล่าสุด</p>
</section>
</main>
"""

SCRIPT = r"""<script>
{
const ART = __ART__, HOST = __HOST__, NICK = __NICK__, KEY = __KEY__, IC = __IC__;
const $ = id => document.getElementById(id);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const num = (v, d = 2) => Number(v).toLocaleString("en-US", {minimumFractionDigits: d, maximumFractionDigits: d});
const pct = (v, d = 1) => { if (v == null || !isFinite(v)) return "–"; const a = Math.abs(v * 100).toFixed(d); return (+a === 0 ? "" : v > 0 ? "+" : "−") + a + "%"; };
const sgn = (v, d = 2) => (v > 0 ? "+" : v < 0 ? "−" : "") + num(Math.abs(v), d);
const cls = v => v > 0.004 ? "up" : v < -0.004 ? "dn" : "flat";
const tone = v => v > 0.00005 ? "up" : v < -0.00005 ? "dn" : "flat";
const tz = {timeZone: "Asia/Bangkok"};
const when = ms => new Date(ms).toLocaleString("th-TH", {...tz, day: "numeric", month: "short", hour: "2-digit", minute: "2-digit"});
const ago = ms => { const m = Math.round((Date.now() - ms) / 60000); return m < 1 ? "เมื่อสักครู่" : m < 60 ? `${m} นาทีที่แล้ว` : m < 1440 ? `${Math.floor(m / 60)} ชม. ${m % 60} นาทีที่แล้ว` : `${Math.floor(m / 1440)} วันที่แล้ว`; };
const tfTh = tf => String(tf || "-").replace("h", " ชม.").replace("d", " วัน");
const ROLE = {strategist: "กลยุทธ์", analyst: "วิเคราะห์", trader: "เทรด"};
const CAUSE = {bust: "เงินหมด", losing_weeks: "ขาดทุนติดกันหลายสัปดาห์", disband: "ถูกยุบทีม"};

let D = null, price = null, prevPrice = null, filter = "all", sig = "";
const open = new Set();

function marketOpen(ms) {
  const d = new Date(ms), wd = d.getUTCDay(), h = d.getUTCHours();
  if (wd === 6) return false;
  if (wd === 5 && h >= 22) return false;
  if (wd === 0 && h < 22) return false;
  return true;
}
function floating(t, px) {
  const p = t.pos; if (!p || px == null) return 0;
  const g = D.gold, exit = px - p.dir * (g.spread / 2 + g.slippage);
  return (exit - p.entry) * p.dir * p.lots * g.oz_per_lot + p.swap;
}
function keyOf(t) {
  if (t.key && ART[t.key]) return t.key;
  if (KEY[t.name]) return KEY[t.name];
  const par = D.teams.find(x => x.id === t.parent);
  return par ? keyOf(par) : "ensemble";
}
const stateOf = t => !t.alive ? "dead" : t.pos ? (t.pos.dir > 0 ? "buy" : "sell") : "wait";
function face(t, st, i = 0, still = false, size = 72) {
  const k = keyOf(t), child = (t.gen || 1) >= 2;
  let s = ART[k][st + (child ? "_c" : "")].replaceAll("@@L@@", esc(t.name)).replaceAll("animation-delay:0.0s", `animation-delay:${(i * 0.2).toFixed(1)}s`);
  s = s.replace(/width="72" height="72"/, `width="${size}" height="${size}"`);
  return still ? s.replace('class="mascot ', 'class="mascot still ') : s;
}
const pill = (st, html) => `<p class="pill s-${st}">${IC[st]}<span>${html}</span></p>`;

function spark(curve, nowEq) {
  const pts = curve.map(p => p[1]).concat(nowEq == null ? [] : [nowEq]);
  if (pts.length < 2) return "";
  const lo = Math.min(...pts, D.capital), hi = Math.max(...pts, D.capital), W = 300, H = 44;
  const x = i => i / (pts.length - 1) * W, y = v => H - 4 - (v - lo) / ((hi - lo) || 1) * (H - 8);
  const col = pts.at(-1) >= D.capital ? "var(--buy)" : "var(--sell)";
  return `<line x1="0" x2="${W}" y1="${y(D.capital)}" y2="${y(D.capital)}" stroke="var(--mute)" stroke-dasharray="4 4" vector-effect="non-scaling-stroke"/>
    <path d="${pts.map((v, i) => (i ? "L" : "M") + x(i).toFixed(1) + " " + y(v).toFixed(1)).join("")}" fill="none" stroke="${col}" stroke-width="2.5" stroke-linejoin="round" vector-effect="non-scaling-stroke"/>`;
}

function rulerPos(p, px) {
  const span = (p.tp - p.sl) || 1;
  const c = v => Math.max(0, Math.min(100, v));
  return {ent: c((p.entry - p.sl) / span * 100), now: c(((px ?? p.entry) - p.sl) / span * 100)};
}

function posHtml(t, st, px) {
  if (st === "dead") return pill("dead", `ตายแล้ว · ${esc(CAUSE[t.cause] || t.cause || "")}${t.died ? " เมื่อ " + esc(when(t.died)) : ""}`);
  if (st === "wait") return pill("wait", "รอจังหวะ · ยังไม่มีไม้");
  const p = t.pos, r = rulerPos(p, px);
  return pill(st, `ถือ ${p.dir > 0 ? "Buy" : "Sell"} ${p.lots.toFixed(2)} lot · ตอนนี้ <b class="flv ${cls(t.fl / 100)}">${sgn(t.fl)} ${esc(D.currency)}</b>`) +
    `<div class="ruler" aria-label="ราคาตอนนี้เทียบกับจุดตัดขาดทุนและจุดทำกำไร"><div class="track"><i class="lo" style="width:${r.ent.toFixed(1)}%"></i><i class="hi"></i>
     <b class="ent" style="left:${r.ent.toFixed(1)}%"></b><span class="now" style="left:${r.now.toFixed(1)}%"></span></div>
     <div class="rl"><span>${IC.sl}SL ${num(p.sl)}</span><span>TP ${num(p.tp)}${IC.tp}</span></div>
     <div class="rc">${IC.entry}<span>เข้า ${num(p.entry)} · ตอนนี้ <span class="pxnow">${px == null ? "–" : num(px)}</span> · เปิดเมื่อ ${esc(when(p.since))}</span></div></div>`;
}

function card(t, i, px) {
  const st = stateOf(t), child = (t.gen || 1) >= 2;
  const tot = t.eqNow / D.capital - 1, wk = t.alive ? t.eqNow / t.week_start - 1 : null;
  const par = child ? D.teams.find(x => x.id === t.parent) : null;
  const nick = child ? `ทีมลูกของ ${esc(par ? par.name : t.parent || "-")}` : esc(NICK[keyOf(t)] || t.idea);
  const last = t.trades.at(-1);
  const kid = child ? `<span class="kid">${IC.egg}รุ่น ${esc(t.gen)}</span>` : "";
  return `<article class="card team t-${st}" data-id="${esc(t.id)}">
   <div class="th">${face(t, st, i)}<div class="tn"><h3>${esc(t.id)} · ${esc(t.name)}</h3><p class="nick"><span>${nick}</span>${kid}</p></div></div>
   <p class="meta2">กราฟ ${esc(tfTh(t.tf))} · ${t.short ? "Buy และ Sell" : "Buy อย่างเดียว"} · เรียนรู้แล้ว ${esc(t.learned)} ครั้ง</p>
   <div class="money${st === "dead" ? " dead" : ""}"><b><span class="eqv">${num(t.eqNow)}</span> <small>${esc(D.currency)}</small></b><span class="chip c-${tone(tot)} tot">${pct(tot)}</span></div>
   <p class="wkline">สัปดาห์นี้ <b class="wk ${wk == null ? "flat" : tone(wk)}">${pct(wk)}</b> · ทุนเริ่ม ${num(D.capital, 0)}</p>
   ${posHtml(t, st, px)}
   <svg class="spark" viewBox="0 0 300 44" preserveAspectRatio="none" aria-hidden="true">${spark(t.curve, t.alive ? t.eqNow : null)}</svg>
   <dl class="kv"><div><dt>ปิดไม้แล้ว</dt><dd>${esc(t.n_trades)}</dd></div><div><dt>อัตราชนะ</dt><dd>${t.n_trades ? Math.round(t.wins / t.n_trades * 100) + "%" : "–"}</dd></div>
    <div><dt>ไม้ล่าสุด</dt><dd class="${last ? cls(last.pnl / 100) : ""}">${last ? sgn(last.pnl) : "–"}</dd></div></dl>
   <details data-id="${esc(t.id)}" ${open.has(t.id) ? "open" : ""}><summary>${IC.chev}ดูสมาชิก 3 ฝ่าย ไม้ล่าสุด และสมุดการเรียนรู้</summary>
    <ul class="roles">
     <li>${IC.idea}<span><b>กลยุทธ์:</b> ${esc(t.idea)}${t.confirm ? ` · ใช้ยืนยัน: ${esc(t.confirm)}` : ""}</span></li>
     <li>${IC.chart}<span><b>วิเคราะห์:</b> ${esc(t.filter)}</span></li>
     <li>${IC.trade}<span><b>เทรด:</b> เสี่ยง ${t.risk != null ? (t.risk * 100).toFixed(1) + "%" : "–"} ต่อไม้ · SL ${Number(t.sl).toFixed(1)} ATR · TP ${Number(t.tp).toFixed(1)} ATR${t.trail ? ` · trailing ${esc(t.trail)} ATR` : ""} · สูงสุด ${esc(D.gold.max_lot)} lot</span></li>
    </ul>
    ${t.trades.length ? `<ul class="ttrades">${t.trades.slice(-8).reverse().map(x => `<li><span>${esc(when(x.close))} · ${x.dir > 0 ? "Buy" : "Sell"} ${x.lots ? x.lots.toFixed(2) : ""} · ${num(x.entry)} → ${num(x.exit)} · ${esc(x.why)}</span><b class="${cls(x.pnl / 100)}">${sgn(x.pnl)}</b></li>`).join("")}</ul>` : ""}
    ${t.journal.map(e => `<div class="jr"><b>${esc(when(e.t))}</b> ${e.adopted ? `<span class="ok">นำไปใช้: ${esc(e.adopted)}</span>` : `<span class="no">ยังไม่มีไอเดียไหนดีพอ</span>`}
      <ul>${e.tested.map(x => `<li>${esc(ROLE[x.role] || x.role)} · <i>${esc(x.source)}</i> · ${esc(x.what)} → 3 เดือน ${pct(x.recent)} / 1 ปี ${pct(x.long)} ${x.passed ? "<span class=ok>ผ่าน</span>" : ""}</li>`).join("")}</ul></div>`).join("")}
   </details></article>`;
}

function render() {
  if (!D) return;
  const px = price ?? D.gold.last_price;
  const teams = D.teams.map(t => { const fl = t.alive ? floating(t, px) : 0; return {...t, fl, eqNow: t.alive ? t.balance + fl : t.equity}; });
  const alive = teams.filter(t => t.alive), dead = teams.filter(t => !t.alive);
  const openPos = alive.filter(t => t.pos), waiting = alive.filter(t => !t.pos);
  const nBuy = openPos.filter(t => t.pos.dir > 0).length, nSell = openPos.length - nBuy;
  const total = alive.reduce((s, t) => s + t.eqNow, 0);
  const totalFl = openPos.reduce((s, t) => s + t.fl, 0);
  const totRet = alive.length ? total / (D.capital * alive.length) - 1 : 0;
  const cur = esc(D.currency);
  const mOpen = marketOpen(Date.now());

  $("head").textContent = openPos.length ? `${openPos.length} ทีมถือไม้อยู่ · เงินรวม ${pct(totRet)}`
    : mOpen ? `ตลาดเปิด ทั้ง ${alive.length} ทีมยังรอจังหวะ` : `ตลาดปิด ทุกทีมพักรอตลาดเปิด`;
  $("sub").textContent = `${D.simulated ? "ข้อมูลจำลอง · " : ""}เริ่มแข่ง ${when(D.started)} · สัปดาห์ที่ ${D.week} · ระบบอัปเดตล่าสุด ${ago(D.updated)}`;
  $("pills").innerHTML = `<span class="hp ${mOpen ? "on" : "off"}"><span class="dot"></span><span>${mOpen ? "ตลาดทองเปิด" : "ตลาดทองปิด"}</span></span>
    <span class="hp">${IC.book}เรียนรู้ครั้งถัดไป ${esc(when(D.next_learn))}</span><span class="hp">${IC.cal}สรุปสัปดาห์ ${esc(when(D.next_review))}</span>`;
  $("px").textContent = px == null ? "–" : num(px);
  const hs = totRet > 0.0005 ? "buy" : totRet < -0.0005 ? "sell" : "wait";
  if ($("hostm").dataset.s !== hs) { $("hostm").innerHTML = HOST[hs]; $("hostm").dataset.s = hs; }
  const stale = Date.now() - D.updated > 2.5 * 3600e3 && mOpen;
  $("banner").innerHTML = stale ? `<div class="card note banner">${IC.warn}<p>ระบบยังไม่อัปเดตเกิน 2 ชั่วโมง ตัวเลขไม้ที่เปิดยังคำนวณจากราคาสด แต่ไม้ใหม่ ๆ อาจยังไม่แสดง</p></div>` : "";

  $("figs").innerHTML = [
    ["team", "ทีมที่ยังอยู่", `${alive.length}/${teams.length}`, `ตายแล้ว ${dead.length} ทีม`],
    ["wallet", "เงินรวมตอนนี้", `${num(total, 0)}`, `${cur} · ทุน ${num(D.capital * alive.length, 0)}`],
    [totalFl < 0 ? "sell" : "buy", "กำไร/ขาดทุนลอย", `<span class="${cls(totalFl / 100)}">${sgn(totalFl)}</span>`, cur],
    [nSell > nBuy ? "sell" : "buy", "ทีมที่ถือไม้อยู่", `${openPos.length}`, `Buy ${nBuy} · Sell ${nSell} · รอ ${waiting.length}`],
  ].map(([ic, k, v, s]) => `<div class="card"><span class="ic">${IC[ic]}${k}</span><b>${v}</b><small>${s}</small></div>`).join("");

  // team cards: rebuild only when the data or filter changes, otherwise just move the numbers (keeps mascots animating)
  const shown = teams.filter(t => filter === "all" ? t.alive : filter === "open" ? t.alive && t.pos : filter === "flat" ? t.alive && !t.pos : !t.alive)
    .sort((a, b) => b.eqNow - a.eqNow);
  const s = filter + "|" + D.updated + "|" + shown.map(t => t.id).join(",");
  const best = alive.length ? alive.reduce((a, b) => (b.eqNow > a.eqNow ? b : a)) : null;
  $("teams-h").textContent = best && Math.abs(best.eqNow / D.capital - 1) > 0.0005 ? `ทีมทั้งหมด · ${best.name} นำ ${pct(best.eqNow / D.capital - 1)}` : "ทีมทั้งหมด";
  if (s !== sig) {
    sig = s;
    $("grid").innerHTML = shown.map((t, i) => card(t, i, px)).join("") ||
      `<div class="card empty">${HOST.wait}<p>ไม่มีทีมในกลุ่มนี้</p></div>`;
    document.querySelectorAll("#grid details").forEach(d => d.addEventListener("toggle", () => d.open ? open.add(d.dataset.id) : open.delete(d.dataset.id)));
  } else {
    shown.forEach(t => {
      const el = document.querySelector(`#grid article[data-id="${CSS.escape(t.id)}"]`); if (!el) return;
      const tot = t.eqNow / D.capital - 1;
      el.querySelector(".eqv").textContent = num(t.eqNow);
      const c = el.querySelector(".tot"); c.textContent = pct(tot); c.className = `chip c-${tone(tot)} tot`;
      if (t.alive) { const w = el.querySelector(".wk"), wk = t.eqNow / t.week_start - 1; w.textContent = pct(wk); w.className = `wk ${tone(wk)}`; }
      el.querySelector(".spark").innerHTML = spark(t.curve, t.alive ? t.eqNow : null);
      if (t.alive && t.pos) {
        const f = el.querySelector(".flv"); f.textContent = `${sgn(t.fl)} ${D.currency}`; f.className = `flv ${cls(t.fl / 100)}`;
        el.querySelector(".now").style.left = rulerPos(t.pos, px).now.toFixed(1) + "%";
        el.querySelector(".pxnow").textContent = px == null ? "–" : num(px);
      }
    });
  }
}

function renderLists() {
  const teams = D.teams;
  const all = teams.flatMap(t => t.trades.map(x => ({...x, t}))).sort((a, b) => b.close - a.close);
  const n = teams.reduce((s, t) => s + t.n_trades, 0), w = teams.reduce((s, t) => s + t.wins, 0);
  $("trades-h").textContent = n ? `ไม้ที่ปิดแล้ว ${n.toLocaleString()} ไม้ · ได้ ${w.toLocaleString()} เสีย ${(n - w).toLocaleString()}` : "ไม้ล่าสุดของทุกทีม";
  const row = x => {
      const st = x.pnl > 0 ? "buy" : x.pnl < 0 ? "sell" : "wait";
      return `<li class="trow">${face(x.t, st, 0, true, 40)}<div class="tx"><b>${esc(x.t.id)} · ${esc(x.t.name)}</b>
        <small>${x.dir > 0 ? "Buy" : "Sell"} ${x.lots ? x.lots.toFixed(2) + " lot" : ""} · ${num(x.entry)} → ${num(x.exit)} · ${esc(x.why)} · ${esc(when(x.close))}</small></div>
        <span class="pv ${cls(x.pnl / 100)}">${sgn(x.pnl)}<small>${esc(D.currency)}</small></span></li>`; };
  const top = all.slice(0, 10), rest = all.slice(10, 40);
  $("tradelist").innerHTML = all.length ? `<ul class="card trades">${top.map(row).join("")}</ul>` +
      (rest.length ? `<details class="more"${open.has("_trades") ? " open" : ""} data-id="_trades"><summary>${IC.chev}ดูอีก ${rest.length} ไม้</summary><ul class="card trades">${rest.map(row).join("")}</ul></details>` : "")
    : `<div class="card empty">${HOST.wait}<p>ยังไม่มีไม้ที่ปิด ทีมจะออกไม้เองเมื่อสัญญาณของสูตรครบ ไม่ต้องทำอะไร</p></div>`;
  const ev = e => `<li>${IC.bell}<span>${esc(e.msg)}<small>${esc(when(e.t))}</small></span></li>`;
  $("evlist").innerHTML = D.events.slice(0, 8).map(ev).join("") || `<li>${IC.bell}<span>ยังไม่มีเหตุการณ์</span></li>`;
  $("evmore").innerHTML = D.events.length > 8 ? `<details class="more"${open.has("_ev") ? " open" : ""} data-id="_ev"><summary>${IC.chev}ดูเหตุการณ์ก่อนหน้า ${D.events.length - 8} รายการ</summary><ul class="card ev">${D.events.slice(8).map(ev).join("")}</ul></details>` : "";
  document.querySelectorAll("details.more").forEach(d => d.addEventListener("toggle", () => d.open ? open.add(d.dataset.id) : open.delete(d.dataset.id)));
  $("liblist").innerHTML = D.library.map(l => `<article class="card"><h3>${esc(l.name)}</h3><p class="by">${esc(l.by)} · ${esc(l.source)}</p><p>${esc(l.idea)}</p></article>`).join("");
}

document.querySelectorAll(".seg button").forEach(b => b.addEventListener("click", () => {
  filter = b.dataset.f;
  document.querySelectorAll(".seg button").forEach(x => x.setAttribute("aria-pressed", x === b));
  render();
}));

async function loadState() {
  try {
    const r = await fetch("live.json?ts=" + Date.now(), {cache: "no-store"});
    if (r.ok) { D = await r.json(); sig = ""; render(); renderLists(); }
  } catch (e) { if (!D) $("sub").textContent = "โหลดข้อมูลสนามไม่ได้ ลองรีเฟรชอีกครั้ง"; }
}
let priceFails = 0;
async function loadPrice() {
  if (priceFails >= 2) return;   // live price blocked here (e.g. inside claude.ai): stop asking, use the system's last price
  try {
    const sym = D?.gold.symbol || "PAXGUSDT";
    const r = await fetch(`https://data-api.binance.vision/api/v3/ticker/price?symbol=${sym}`, {cache: "no-store"});
    const j = await r.json(); if (!isFinite(+j.price)) throw new Error("no price");
    priceFails = 0; prevPrice = price; price = +j.price;
    $("pxinfo").textContent = `ราคาสด อัปเดต ${new Date().toLocaleTimeString("th-TH", tz)}`;
    if (prevPrice != null && price !== prevPrice) { $("px").style.color = price > prevPrice ? "#1A7A40" : "#B42F25"; setTimeout(() => $("px").style.color = "", 600); }
    render();
  } catch (e) { priceFails++; $("pxinfo").textContent = "ดึงราคาสดไม่ได้ ใช้ราคาล่าสุดของระบบ"; render(); }
}
loadState().then(loadPrice);
// TradingView's own embed widgets (free, official). They load only where the page may load outside scripts
// (GitHub Pages); inside claude.ai the script is refused and the section stays hidden.
(function tv() {
  const dark = document.documentElement.dataset.theme === "dark" ||
    (!document.documentElement.dataset.theme && matchMedia("(prefers-color-scheme: dark)").matches);
  const add = (box, file, cfg, cb) => {
    const w = document.createElement("div"); w.className = "tradingview-widget-container__widget"; box.appendChild(w);
    const sc = document.createElement("script"); sc.async = true;
    sc.src = "https://s3.tradingview.com/external-embedding/" + file; sc.textContent = JSON.stringify(cfg);
    if (cb) { sc.onload = cb; }
    box.appendChild(sc);
  };
  const theme = dark ? "dark" : "light";
  add($("tvq"), "embed-widget-single-quote.js",
      {symbol: "OANDA:XAUUSD", width: "100%", isTransparent: true, colorTheme: theme, locale: "th_TH"},
      () => { $("tvchart").hidden = false; });
  add($("tvc"), "embed-widget-advanced-chart.js",
      {autosize: true, symbol: "OANDA:XAUUSD", interval: "60", timezone: "Asia/Bangkok", theme, style: "1",
       locale: "th_TH", allow_symbol_change: false, hide_side_toolbar: true, calendar: false, isTransparent: true});
})();
setInterval(loadState, 60000);
setInterval(() => { if (!document.hidden) loadPrice(); }, 5000);
document.addEventListener("visibilitychange", () => { if (!document.hidden) { loadState(); loadPrice(); } });
}
</script>"""


def _js(o):
    return json.dumps(o, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")


def build():
    m, h = art()
    ic = {k: icon("i-" + k) for k in ("buy", "sell", "wait", "sl", "tp", "entry", "book", "cal", "warn", "team", "wallet",
                                       "idea", "chart", "trade", "bell", "egg")}
    ic["dead"] = icon("i-ghost")
    ic["chev"] = icon("i-chev", "i chev")
    key = {PLAYBOOKS[k]["name"]: k for k in BODIES if k in PLAYBOOKS}
    body = BODY
    for a, b in {"__WARN__": icon("i-warn"), "__GOLD__": icon("i-gold"), "__TEAM__": icon("i-team"), "__ENTRY__": icon("i-entry"),
                 "__BELL__": icon("i-bell"), "__BOOK__": icon("i-book"), "__TEAMI__": icon("i-team"), "__BUYI__": icon("i-buy"),
                 "__WAITI__": icon("i-wait"), "__GHOSTI__": icon("i-ghost")}.items():
        body = body.replace(a, b)
    body += toon_style.footer("บัญชีจำลอง (paper trade) ไม่ได้ส่งคำสั่งไปโบรกเกอร์ใดๆ ไม่ใช่คำแนะนำการลงทุน · "
                              "ราคา PAXG แทน XAUUSD · ระบบเดินทุกชั่วโมง ราคาบนหน้านี้ดึงสดทุก 5 วินาที", "index.html")
    script = (SCRIPT.replace("__ART__", _js(m)).replace("__HOST__", _js(h)).replace("__NICK__", _js(NICK))
              .replace("__KEY__", _js(key)).replace("__IC__", _js(ic)))
    return toon_style.page("สนามแข่ง 10 ทีมเทรดทอง · สด", "ดูสดว่าแต่ละทีมเทรดทองกำลังถือไม้อะไร กำไรขาดทุนเท่าไหร่",
                           body, CSS, script, "index.html")


def write(path=os.path.join(HERE, "docs", "index.html")):
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(build())
    return path


if __name__ == "__main__":
    print(write())
