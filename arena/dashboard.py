"""Builds a single static HTML dashboard from the arena state."""
import html
import json

from .engine import fmt
from .library import CREDITS, LIBRARY
from .learning import FILTER_TH as LEARN_FILTER_TH
from .playbooks import PLAYBOOKS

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
    return {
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
    }
    data = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    return TEMPLATE.replace("__TITLE__", html.escape(title)).replace("__DATA__", data)


TEMPLATE = r"""<!DOCTYPE html>
<html lang="th"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__</title>
<style>
.viz-root{color-scheme:light;--surface-0:#f7f7f5;--surface-1:#ffffff;--border:#e4e4e0;--text-primary:#191919;--text-secondary:#666666;
--pos:#257de0;--neg:#ec4647;--grid:#ececec;--good:#0aac23;--critical:#dc3c3d;--chip:#f0f0ee}
@media (prefers-color-scheme:dark){:root:where(:not([data-theme="light"])) .viz-root{color-scheme:dark;--surface-0:#111;--surface-1:#191919;--border:#2c2c2c;
--text-primary:#efefef;--text-secondary:#9c9c9c;--pos:#338ced;--neg:#eb6263;--grid:#2a2a2a;--chip:#242424}}
*{box-sizing:border-box}body{margin:0}
.viz-root{font:14px/1.5 system-ui,-apple-system,"Noto Sans Thai","Segoe UI",sans-serif;background:var(--surface-0);color:var(--text-primary);min-height:100vh;padding:24px}
.wrap{max-width:1180px;margin:0 auto}
h1{font-size:22px;margin:0 0 4px}h2{font-size:16px;margin:28px 0 10px}
.sub{color:var(--text-secondary);font-size:13px}
.banner{background:var(--chip);border:1px solid var(--border);border-radius:8px;padding:8px 12px;margin:12px 0;font-size:13px}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin-top:16px}
.tile{background:var(--surface-1);border:1px solid var(--border);border-radius:10px;padding:14px 16px}
.tile .k{color:var(--text-secondary);font-size:12px}.tile .v{font-size:26px;font-weight:650;font-variant-numeric:tabular-nums}
.card{background:var(--surface-1);border:1px solid var(--border);border-radius:10px;padding:16px;overflow-x:auto}
table{border-collapse:collapse;width:100%;font-size:13px}
th{text-align:left;color:var(--text-secondary);font-weight:500;padding:6px 8px;border-bottom:1px solid var(--border);white-space:nowrap}
td{padding:7px 8px;border-bottom:1px solid var(--grid);vertical-align:top}
td.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.up{color:var(--good)}.down{color:var(--critical)}
.role{display:block;font-size:12px;color:var(--text-secondary)}.role b{color:var(--text-primary);font-weight:500}
.chip{display:inline-block;background:var(--chip);border-radius:6px;padding:1px 6px;font-size:12px}
.rules li{margin:2px 0}
svg text{fill:var(--text-secondary);font-size:11px}
#tip{position:fixed;pointer-events:none;background:var(--surface-1);border:1px solid var(--border);border-radius:8px;padding:6px 10px;font-size:12px;box-shadow:0 4px 14px rgba(0,0,0,.12);display:none;z-index:9}
details{border-bottom:1px solid var(--grid);padding:8px 0}summary{cursor:pointer;font-weight:500}
.jr{font-size:13px;margin:6px 0 0 14px}.jr li{margin:2px 0}.ok{color:var(--good);font-weight:600}.no{color:var(--text-secondary)}
.weeksel{margin-bottom:8px}select{font:inherit;padding:3px 6px;border-radius:6px;border:1px solid var(--border);background:var(--surface-1);color:var(--text-primary)}
</style></head>
<body><div class="viz-root"><div class="wrap">
<h1 id="title"></h1><div class="sub" id="sub"></div>
<div id="banner"></div>
<div class="tiles" id="tiles"></div>

<h2>ผลตอบแทนรายสัปดาห์ของแต่ละทีม</h2>
<div class="card"><div class="weeksel">สัปดาห์: <select id="wk"></select> <span class="sub" id="wkinfo"></span></div><div id="chart"></div></div>

<h2>ทีมที่ยังอยู่ (เรียงตามผลตอบแทนรวม)</h2>
<div class="card"><table id="alive"></table></div>

<h2>สมุดการเรียนรู้ของแต่ละทีม</h2>
<p class="sub">ทุกวันหลังตลาดนิวยอร์กปิด (05:30 น. เวลาไทย) ทั้ง 3 ฝ่ายของทุกทีมนำไอเดียใหม่มาทดสอบ ไอเดียจะถูกนำไปใช้ก็ต่อเมื่อดีขึ้นใน 3 เดือนล่าสุด และไม่แย่ลงในรอบ 1 ปี</p>
<div id="journal"></div>

<h2>ห้องสมุดความรู้</h2>
<p class="sub">วิธีเทรดที่นักเทรดชื่อดังเผยแพร่ไว้ในหนังสือ ทีมหยิบไปทดลองได้ทุกวัน (ไม่ใช่การลอกออเดอร์จริงของคนเหล่านี้)</p>
<div class="card"><table id="lib"></table></div>

<h2>บันทึกเหตุการณ์</h2>
<div class="card"><table id="events"></table></div>

<h2>ทีมที่เจ๊ง / ถูกยุบ</h2>
<div class="card"><table id="dead"></table></div>

<h2>กติกา</h2>
<div class="card"><ul class="rules" id="rules"></ul></div>
<div id="tip"></div>
</div></div>
<script>
const D = __DATA__;
const $ = id => document.getElementById(id);
const pct = v => v == null ? "–" : (v >= 0 ? "+" : "") + (v * 100).toFixed(2) + "%";
const CUR = D.config.market === "gold" ? " USD" : " ฿";
const thb = v => v.toLocaleString("th-TH", {maximumFractionDigits: 0}) + CUR;
const cls = v => v == null ? "" : v > 0 ? "up" : v < 0 ? "down" : "";
const esc = s => String(s).replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));

$("title").textContent = D.title;
$("sub").textContent = `อัปเดต ${D.updated} (เวลาไทย) · สัปดาห์ที่ ${D.week} · สรุปผลครั้งถัดไป ${D.next_review}`;
if (D.simulated) $("banner").innerHTML = `<div class="banner">⚠️ ข้อมูลชุดนี้เป็น<b>การจำลองย้อนหลัง</b> (replay) ไม่ใช่ forward test จริง</div>`;

const alive = [...D.alive].sort((a, b) => b.total - a.total);
const total = alive.reduce((s, t) => s + t.equity, 0);
const best = alive[0];
$("tiles").innerHTML = [
  ["ทีมที่ยังอยู่", alive.length],
  ["ถูกยุบไปแล้ว", D.dead.length],
  ["เงินรวมของทีมที่อยู่", thb(total)],
  ["ทีมนำ", best ? `${best.id} <span class="${cls(best.total)}" style="font-size:15px">${pct(best.total)}</span>` : "–"],
].map(([k, v]) => `<div class="tile"><div class="k">${k}</div><div class="v">${v}</div></div>`).join("");

function roles(t) {
  return `<span class="role">🧠 กลยุทธ์: <b>${esc(t.strategist)}</b> <span class="chip">${esc(Object.entries(t.params).map(([k,v])=>k+"="+v).join(" "))}</span></span>
  <span class="role">📊 วิเคราะห์: <b>${esc(t.analyst)}</b></span>
  ${t.confirm ? `<span class="role">📚 ใช้วิธียืนยัน: <b>${esc(t.confirm)}</b></span>` : ""}
  <span class="role">💹 เทรด: <b>${esc(t.trader)}${t.trail ? " · trailing " + t.trail + " ATR" : ""}</b></span>
  <span class="role">🎓 เรียนรู้แล้วนำมาใช้: <b>${t.learned} ครั้ง</b></span>`;
}
const pos = t => t.open ? `<span class="chip">${t.open.dir > 0 ? "Buy" : "Sell"} ${t.open.lots ? t.open.lots.toFixed(2) + " lot " : ""}@ ${t.open.entry.toPrecision(6)}</span>` : `<span class="sub">ไม่มีสถานะ</span>`;

$("alive").innerHTML = `<tr><th>ทีม</th><th>ตลาด</th><th>สมาชิก 3 ฝ่าย</th><th>สถานะ</th><th class="n">เงิน</th><th class="n">สัปดาห์นี้</th><th class="n">รวม</th><th class="n">ไม้ / ชนะ</th></tr>` +
  alive.map(t => `<tr><td><b>${t.id}</b><div class="sub">รุ่น ${t.gen}${t.parent ? " · ลูกของ " + t.parent : ""}</div></td>
  <td>${t.symbol}<div class="sub">${t.tf}</div></td><td>${roles(t)}</td><td>${pos(t)}</td>
  <td class="n">${thb(t.equity)}</td><td class="n ${cls(t.week)}">${pct(t.week)}</td><td class="n ${cls(t.total)}">${pct(t.total)}</td>
  <td class="n">${t.trades} / ${t.winrate == null ? "–" : (t.winrate * 100).toFixed(0) + "%"}</td></tr>`).join("") ||
  `<tr><td colspan="8" class="sub">ไม่มีทีมเหลือแล้ว</td></tr>`;

$("dead").innerHTML = `<tr><th>ทีม</th><th>ตลาด</th><th>สมาชิก 3 ฝ่าย</th><th class="n">ออกสัปดาห์ที่</th><th class="n">เงินตอนยุบ</th><th class="n">รวม</th></tr>` +
  [...D.dead].reverse().map(t => `<tr><td><b>${t.id}</b><div class="sub">รุ่น ${t.gen}${t.parent ? " · ลูกของ " + t.parent : ""}</div></td>
  <td>${t.symbol} ${t.tf}</td><td>${roles(t)}</td><td class="n">${t.died_week} <span class="sub">${t.cause === "bust" ? "เจ๊ง" : "ยุบ"}</span></td><td class="n">${thb(t.equity)}</td><td class="n ${cls(t.total)}">${pct(t.total)}</td></tr>`).join("") ||
  `<tr><td colspan="6" class="sub">ยังไม่มีทีมถูกยุบ</td></tr>`;

const ROLE = {strategist: "🧠 กลยุทธ์", analyst: "📊 วิเคราะห์", trader: "💹 เทรด"};
$("journal").innerHTML = `<div class="card">` + alive.map(t => `<details><summary>${t.id} · ${esc(t.strategist)} — เรียนรู้แล้วนำมาใช้ ${t.learned} ครั้ง${t.journal[0]?.adopted ? ` · ล่าสุด: ${esc(t.journal[0].adopted)}` : ""}</summary>
  ${t.journal.map(e => `<div class="jr"><b>${e.t}</b>${e.inherited ? ` (สืบทอดจากทีม ${e.inherited})` : ""} ${e.adopted ? `<span class="ok">นำไปใช้: ${esc(e.adopted)}</span>` : `<span class="no">ยังไม่มีไอเดียไหนดีพอ</span>`} <span class="no">(สูตรปัจจุบัน: 3 เดือน ${pct(e.base[0])} / 1 ปี ${pct(e.base[1])})</span>
  <ul>${e.tested.map(x => `<li>${ROLE[x.role]} · <i>${esc(x.source)}</i> · ${esc(x.what)} → 3 เดือน ${pct(x.recent)} / 1 ปี ${pct(x.long)} ${x.passed ? "<span class=ok>ผ่าน</span>" : "<span class=no>ไม่ผ่าน</span>"}</li>`).join("")}</ul></div>`).join("") || `<div class="jr sub">ยังไม่มีบันทึก</div>`}</details>`).join("") + `</div>`;
$("lib").innerHTML = `<tr><th>วิธี</th><th>ของใคร</th><th>แนวคิด</th><th>ที่มา</th></tr>` + D.library.map(l => `<tr><td><b>${esc(l.name)}</b></td><td>${esc(l.by)}</td><td>${esc(l.idea)}</td><td class="sub">${esc(l.source)}</td></tr>`).join("");
$("events").innerHTML = D.events.map(e => `<tr><td class="sub" style="white-space:nowrap">${e.t}</td><td>${esc(e.msg)}</td></tr>`).join("");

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
function showTip(e, h) { tip.innerHTML = h; tip.style.display = "block"; tip.style.left = Math.min(e.clientX + 12, innerWidth - 220) + "px"; tip.style.top = (e.clientY + 12) + "px"; }
function hideTip() { tip.style.display = "none"; }
const wk = $("wk");
wk.innerHTML = D.reviews.map((r, i) => `<option value="${i}">สัปดาห์ที่ ${r.week} (${r.t})</option>`).reverse().join("") + `<option value="live">สัปดาห์นี้ (ยังไม่จบ)</option>`;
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
  const W = Math.max(Math.min($("chart").clientWidth || 900, 1100), 360), rowH = 22, padL = 48, padR = 70, H = rows.length * rowH + 28;
  const mx = Math.max(0.01, ...rows.map(r => Math.abs(r.return)));
  const x = v => padL + (W - padL - padR) / 2 + v / mx * (W - padL - padR) / 2;
  const x0 = x(0);
  let s = `<svg width="${W}" height="${H}" role="img" aria-label="ผลตอบแทนรายสัปดาห์">`;
  [-1, -0.5, 0.5, 1].forEach(f => s += `<line x1="${x(f*mx)}" x2="${x(f*mx)}" y1="0" y2="${H-20}" stroke="var(--grid)"/><text x="${x(f*mx)}" y="${H-6}" text-anchor="middle">${pct(f*mx)}</text>`);
  rows.forEach((r, i) => {
    const y = i * rowH + 3, w = Math.abs(x(r.return) - x0), bx = Math.min(x0, x(r.return));
    const col = r.return >= 0 ? "var(--pos)" : "var(--neg)";
    s += `<g class="bar" data-i="${i}"><rect x="0" y="${y-2}" width="${W}" height="${rowH}" fill="transparent"/>
      <text x="${padL-8}" y="${y+13}" text-anchor="end" style="fill:var(--text-primary)">${r.id}</text>
      <rect x="${bx}" y="${y+2}" width="${Math.max(w,1)}" height="${rowH-8}" rx="3" fill="${col}"/>
      <text x="${r.return >= 0 ? x(r.return)+6 : x0+6}" y="${y+13}">${pct(r.return)}</text></g>`;
  });
  s += `<line x1="${x0}" x2="${x0}" y1="0" y2="${H-20}" stroke="var(--text-secondary)"/></svg>`;
  $("chart").innerHTML = s;
  $("chart").querySelectorAll(".bar").forEach(g => {
    const r = rows[+g.dataset.i];
    g.addEventListener("mousemove", e => showTip(e, `<b>${r.id}</b><br>ผลตอบแทน ${pct(r.return)}<br>เงิน ${thb(r.equity)}`));
    g.addEventListener("mouseleave", hideTip);
  });
}
wk.onchange = draw; draw(); addEventListener("resize", draw);
</script></body></html>
"""
