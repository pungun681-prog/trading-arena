"""Backtest report page for the 10 teams' study + exam."""
import html
import json

from .dashboard import FILTER_TH
from .engine import fmt

PARAM_TH = {
    "fast": "เร็ว", "slow": "ช้า", "adx_min": "ADX ขั้นต่ำ", "rsi_n": "RSI", "rsi_lo": "RSI ต่ำกว่า", "bb_n": "BB",
    "k": "SD", "entry_n": "เข้า", "exit_n": "ออก", "signal": "สัญญาณ", "trend_n": "EMA เทรนด์", "atr_n": "ATR",
    "mult": "ตัวคูณ", "n": "รอบ", "kc_mult": "Keltner", "dip": "ย่อถึง", "take": "ขายที่", "a": "เส้น 1",
    "b": "เส้น 2", "c": "เส้น 3", "k_n": "Stoch", "zone": "โซน", "need": "ต้องเห็นตรงกัน",
}


def _row(t):
    g = t["genome"]
    p = g["strategist"]["params"]
    tr = g["trader"]
    return {
        "name": t["name"], "idea": t["idea"],
        "coin": "XAUUSD" if g.get("market") == "gold" else g["symbol"].replace("USDT", ""), "tf": g["timeframe"],
        "short": g["strategist"]["allow_short"],
        "params": " · ".join(f"{PARAM_TH.get(k, k)} {round(v, 2) if isinstance(v, float) else v}" for k, v in p.items()),
        "filter": FILTER_TH[g["analyst"]["filter"]],
        "trader": (f"เสี่ยง {tr['risk_pct']:.1%} ของเงินต่อไม้ (0.01–0.05 lot)" if "risk_pct" in tr else f"ไม้ละ {tr['size']:.0%} ของทุน")
                  + f" · ตัดขาดทุน {tr['stop_atr']:.1f} ATR · ทำกำไร {tr['tp_atr']:.1f} ATR",
        "train": t["train"], "test": t["test"],
    }


def build(study, title="ผล backtest 10 ทีมเทรดทอง"):
    rows = [_row(t) for t in study["teams"]]
    payload = {
        "train": [fmt(x)[:10] for x in study["train"]], "test": [fmt(x)[:10] for x in study["test"]],
        "trials": study["trials"], "rows": rows,
        "gold": study.get("market") == "gold",
        "cap": study.get("capital", 10_000), "cur": "USD" if study.get("market") == "gold" else "บาท",
        "bust": 40 if study.get("market") == "gold" else study.get("capital", 10_000) / 10,
    }
    data = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    return TEMPLATE.replace("__TITLE__", html.escape(title)).replace("__DATA__", data)


TEMPLATE = r"""<!DOCTYPE html>
<html lang="th"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__</title>
<meta name="claude:search" content="รายงานผลทดสอบย้อนหลัง (backtest) ของ 10 ทีมเทรดทองคำ XAUUSD อัตโนมัติ แต่ละทีมมีสไตล์การเทรดของตัวเอง เรียนรู้จากข้อมูลช่วงแรกแล้วสอบกับข้อมูลที่ไม่เคยเห็น แสดงกำไร ขาดทุนสูงสุด อัตราชนะ ผลรายเดือนตลอด 2 ปี และกราฟเงินของแต่ละทีมเทียบกับเส้นเจ๊ง เป็นหน้ารายงานแบบบทความพร้อมกราฟแท่งและตาราง">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Spectral:wght@500;600&family=Inter:wght@400;500;600&family=Noto+Sans+Thai:wght@400;500;600&family=Noto+Serif+Thai:wght@500;600&display=swap" rel="stylesheet">
<style>
:root{color-scheme:light dark;--bg:light-dark(#ffffff,#0d0e18);--ink:light-dark(#14110f,#ecebf2);--mute:light-dark(#5f6370,#9ea1b3);
--rule:light-dark(#e3e4ea,#262838);--acc:light-dark(#1d2bd8,#8f99ff);--pos:light-dark(#257de0,#338ced);--neg:light-dark(#ec4647,#eb6263);
--zero:light-dark(#efefef,#383838);--band:light-dark(#f4f5fb,#141626)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 Inter,"Noto Sans Thai",system-ui,sans-serif;overflow-x:clip}
main{max-width:1240px;margin:0 auto;padding:40px 20px 80px}
h1{font:600 clamp(30px,4.6vw,50px)/1.12 Spectral,"Noto Serif Thai",serif;margin:0 0 14px;max-width:22ch}
h2{font:600 26px/1.2 Spectral,"Noto Serif Thai",serif;margin:56px 0 6px}
.lede{font-size:18px;max-width:68ch;color:var(--ink);margin:0}
.note{color:var(--mute);font-size:14px;max-width:70ch}
.figs{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,200px),1fr));gap:0;margin:32px 0 0;border-top:2px solid var(--ink)}
.fig{padding:16px 16px 16px 0;border-bottom:1px solid var(--rule)}
.fig b{display:block;font:600 40px/1.1 Spectral,"Noto Serif Thai",serif;font-variant-numeric:tabular-nums}
.fig span{color:var(--mute);font-size:14px}
.fig b.acc{color:var(--acc)}
.bars{margin-top:18px}
.br{display:grid;grid-template-columns:minmax(0,11em) minmax(0,1fr) 5.5em;align-items:center;gap:10px;padding:5px 0;border-bottom:1px solid var(--rule)}
.br .lab{font-weight:500;font-size:15px}.br .lab small{display:block;color:var(--mute);font-weight:400;font-size:13px}
.track{position:relative;height:30px}
.track .mid{position:absolute;left:50%;top:-5px;bottom:-5px;border-left:1px solid var(--mute)}
.track .bar{position:absolute;top:4px;height:11px;border-radius:3px}
.track .bh{position:absolute;top:18px;height:7px;border-radius:2px;background:var(--mute);opacity:.45}
.br .v{text-align:right;font-variant-numeric:tabular-nums;font-weight:600}
.legend{display:flex;gap:18px;flex-wrap:wrap;color:var(--mute);font-size:13px;margin-top:10px}
.legend i{display:inline-block;width:14px;height:9px;border-radius:2px;margin-right:6px;vertical-align:middle}
.scroll{overflow-x:auto}
table{border-collapse:collapse;width:100%;font-size:14px;margin-top:14px}
th{text-align:left;font-weight:500;color:var(--mute);padding:8px 10px;border-bottom:2px solid var(--ink);white-space:nowrap}
td{padding:9px 10px;border-bottom:1px solid var(--rule);vertical-align:top}
td.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.up{color:var(--pos)}.down{color:var(--neg)}
.team{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,340px),1fr));gap:0 32px;margin-top:10px}
.card{border-top:1px solid var(--rule);padding:18px 0}
.card h3{font:600 20px/1.3 Spectral,"Noto Serif Thai",serif;margin:0}
.card .idea{color:var(--mute);font-size:14px;margin:2px 0 10px}
.role{display:grid;grid-template-columns:7.2em minmax(0,1fr);gap:8px;font-size:14px;padding:3px 0}
.role span:first-child{color:var(--mute)}
.weeks{display:flex;gap:2px;margin-top:10px;flex-wrap:wrap}
.weeks i{width:18px;height:18px;border-radius:2px;display:block}
.weeks i.mark{outline:2px solid var(--ink);outline-offset:-2px}
.multi{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,220px),1fr));gap:18px 24px;margin-top:14px}
.sm h4{margin:0;font-size:14px;font-weight:600}.sm .sub{color:var(--mute);font-size:13px}
.sm svg{display:block;width:100%;height:110px;margin-top:4px}
.stats{display:flex;flex-wrap:wrap;gap:4px 16px;font-size:14px;margin-top:10px}
.stats b{font-variant-numeric:tabular-nums}
.callout{background:var(--band);padding:22px 24px;margin-top:20px;max-width:900px}
.callout li{margin:6px 0}
#tip{position:fixed;pointer-events:none;background:var(--bg);color:var(--ink);border:1px solid var(--rule);padding:6px 10px;font-size:13px;display:none;z-index:9;box-shadow:0 4px 14px rgba(0,0,0,.15)}
@media(max-width:600px){table{font-size:13px}.br{grid-template-columns:minmax(0,7.5em) minmax(0,1fr) 4.6em}}
</style></head><body>
<main>
<h1 id="h"></h1>
<p class="lede" id="lede"></p>
<p class="note" id="period"></p>
<div class="figs" id="figs"></div>

<h2>ผลสอบ 2 ปี: ช่วงที่ทีมไม่เคยเห็นข้อมูลมาก่อน</h2>
<p class="note">แท่งสีคือกำไรหรือขาดทุนของทีม แท่งเทาบางด้านล่างคือผลถ้าแค่ซื้อเหรียญเดียวกันแล้วถือไว้เฉยๆ (buy &amp; hold) เพื่อเทียบว่าทีมทำได้ดีกว่าการไม่ทำอะไรหรือไม่</p>
<div class="bars" id="bars"></div>
<div class="legend"><span><i style="background:var(--pos)"></i>ทีมได้กำไร</span><span><i style="background:var(--neg)"></i>ทีมขาดทุน</span><span><i style="background:var(--mute);opacity:.45"></i>ซื้อแล้วถือ</span></div>

<h2>เงินของแต่ละทีมตลอด 2 ปี</h2>
<p class="note" id="smnote"></p>
<div class="multi" id="multi"></div>

<h2>ผลรายเดือน</h2>
<p class="note">ช่องละ 1 เดือนในช่วงสอบ สีน้ำเงินคือเดือนที่ได้กำไร สีแดงคือขาดทุน สีเทาคือเท่าทุน เข้มมากคือขยับมาก ขอบดำคือเดือนที่ขาดทุนติดกันครบ 2 เดือนเป็นครั้งแรก</p>
<div class="scroll"><table id="wk"></table></div>
<div class="callout" id="verdict"></div>

<h2>ทีมทั้ง 10 และสูตรที่แต่ละทีมเลือก</h2>
<p class="note">ฝ่ายกลยุทธ์เลือกค่าของสูตร ฝ่ายวิเคราะห์เลือกเหรียญ กรอบเวลา และตัวกรองตลาด ฝ่ายเทรดเลือกขนาดไม้ จุดตัดขาดทุน และจุดทำกำไร ทั้งหมดได้จากช่วงเรียนเท่านั้น</p>
<div class="team" id="teams"></div>

<h2>ตารางเต็ม</h2>
<div class="scroll"><table id="full"></table></div>

<h2>ข้อควรรู้ก่อนเชื่อตัวเลข</h2>
<div class="callout"><ul>
<li>ตัวเลขช่วง <b>เรียน</b> ดูดีเกินจริงเสมอ เพราะทีมเลือกสูตรที่บังเอิญเข้ากับข้อมูลชุดนั้นที่สุด ให้ดูช่วง <b>สอบ</b> เป็นหลัก</li>
<li id="costs"></li>
<li>ช่วงสอบ 2 ปีผ่านทั้งขาขึ้นและขาลง จึงน่าเชื่อกว่าการทดสอบสั้นๆ แต่ยังเป็นแค่ 1 เส้นทางของตลาด</li>
<li>ผลในอดีตไม่รับประกันอนาคต นี่คือการเทรดกระดาษ ยังไม่ใช่คำแนะนำให้ลงเงินจริง</li>
</ul></div>
<div id="tip"></div>
</main>
<script>
{
const D = __DATA__;
const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const pct = (v, d = 1) => { const a = Math.abs(v * 100).toFixed(d); return (+a === 0 ? "" : v >= 0 ? "+" : "−") + a + "%"; };
const cls = v => v > 0 ? "up" : v < 0 ? "down" : "";
const R = D.rows;
const money = v => Math.round(v).toLocaleString() + " " + D.cur;
const byTest = [...R].sort((a, b) => b.test.return - a.test.return);
const winners = R.filter(r => r.test.return > 0);
const beatBH = R.filter(r => r.test.return > r.test.buy_hold);
const best = byTest[0];
const bust = R.filter(r => r.test.bust);
const nM = R[0].test.months;
const two = R.filter(r => r.test.two_losing_at != null);
const m50 = R.reduce((s, r) => s + r.test.months_50, 0);
const avgTrain = R.reduce((s, r) => s + r.train.return, 0) / 10, avgTest = R.reduce((s, r) => s + r.test.return, 0) / 10;

const market = D.gold ? "ทองคำ (XAUUSD) แบบบัญชี forex ไม้ไม่เกิน 0.05 lot" : "คริปโต";
$("h").textContent = D.gold
  ? `${winners.length} ใน 10 ทีมทำกำไรจากทองใน 2 ปี${bust.length ? ` และ ${bust.length} ทีมเงินหมด` : " ไม่มีทีมไหนเงินหมด"} แต่ทีมที่ชนะเกือบทั้งหมดคือทีมที่ซื้ออย่างเดียวในช่วงทองขาขึ้น`
  : `ช่วงเรียนทุกทีมดูเก่ง แต่พอสอบจริง 2 ปี มีแค่ ${winners.length} ทีมที่ยังมีกำไร และ${bust.length ? ` ${bust.length} ทีมเจ๊ง` : "ไม่มีทีมไหนเจ๊ง"}`;
$("lede").textContent = `ตลาด: ${market} · แต่ละทีมเรียนจากข้อมูลปี ${D.train[0].slice(0, 4)} โดยลอง ${D.trials} แบบ แล้วเก็บแบบที่ดีที่สุดไว้ ช่วงเรียนได้กำไรเฉลี่ย ${pct(avgTrain)} เมื่อนำสูตรเดิมไปเทรดต่อ ${nM} เดือนที่ไม่เคยเห็น ผลเฉลี่ย ${pct(avgTest)} ทีมที่ดีที่สุดคือ "${best.name}" จาก ${money(D.cap)} เป็น ${money(best.test.equity)} (${pct(best.test.return, 0)}) เทียบกับซื้อทองแล้วถือ ${pct(best.test.buy_hold)}`;
$("period").textContent = `ช่วงเรียน ${D.train[0]} ถึง ${D.train[1]} · ช่วงสอบ ${D.test[0]} ถึง ${D.test[1]} · ทุนทีมละ ${money(D.cap)} · ${D.gold ? "เงินไม่พอวาง margin ไม้ 0.01 lot (ประมาณ 40 USD) = เงินหมด ออกจากการแข่ง" : `เงินเหลือต่ำกว่า ${money(D.bust)} ถือว่าเจ๊ง`}`;
$("smnote").textContent = `เส้นประเทาคือทุนเริ่มต้น ${money(D.cap)} เส้นประแดงคือเส้นเงินหมด (${money(D.bust)}) ทุกกราฟใช้สเกลเดียวกัน`;

$("figs").innerHTML = [
  [`${winners.length}/10`, "ทีมที่ยังกำไรหลัง 2 ปี", "acc"],
  [`${bust.length}/10`, "ทีมที่เงินหมด", ""],
  [`${pct(avgTrain, 0)} → ${pct(avgTest, 0)}`, "กำไรเฉลี่ย: ช่วงเรียน → ช่วงสอบ", ""],
  [`${two.length}/10`, "ทีมที่เคยขาดทุน 2 เดือนติดกัน", ""],
].map(([v, k, c]) => `<div class="fig"><b class="${c}">${v}</b><span>${k}</span></div>`).join("");

// bars
const mx = Math.max(0.05, ...R.flatMap(r => [Math.abs(r.test.return), Math.abs(r.test.buy_hold)]));
const seg = v => { const w = Math.abs(v) / mx * 50; return v >= 0 ? `left:50%;width:${w}%` : `left:${50 - w}%;width:${w}%`; };
$("bars").innerHTML = byTest.map(r => `<div class="br"><div class="lab">${esc(r.name)}<small>${esc(r.coin)} ${esc(r.tf)}</small></div>
  <div class="track" data-tip="${esc(r.name)}: ทีม ${pct(r.test.return)} · ซื้อแล้วถือ ${pct(r.test.buy_hold)} · ขาดทุนสูงสุด ${pct(-r.test.max_dd)}">
  <div class="mid"></div><div class="bar" style="${seg(r.test.return)};background:var(${r.test.return >= 0 ? "--pos" : "--neg"})"></div>
  <div class="bh" style="${seg(r.test.buy_hold)}"></div></div>
  <div class="v ${cls(r.test.return)}">${pct(r.test.return)}</div></div>`).join("");

// equity small multiples
const yMax = Math.max(D.cap, ...R.flatMap(r => r.test.curve.map(p => p[1]))) * 1.05;
const t0 = R[0].test.curve[0][0], t1 = R[0].test.curve.at(-1)[0];
$("multi").innerHTML = byTest.map((r, i) => `<div class="sm"><h4>${esc(r.name)}</h4><div class="sub">${esc(r.coin)} ${esc(r.tf)} · จบที่ ${money(r.test.equity)} · ต่ำสุด ${Math.round(r.test.low).toLocaleString()}</div><svg data-i="${i}"></svg></div>`).join("");
function drawSm() {
  document.querySelectorAll(".sm svg").forEach(svg => {
    const r = byTest[+svg.dataset.i], W = svg.clientWidth || 220, H = 110;
    const x = t => (t - t0) / (t1 - t0) * W, y = v => H - 4 - v / yMax * (H - 8);
    const d = r.test.curve.map((p, j) => (j ? "L" : "M") + x(p[0]).toFixed(1) + " " + y(p[1]).toFixed(1)).join("");
    const col = r.test.return >= 0 ? "var(--pos)" : "var(--neg)";
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    svg.innerHTML = `<line x1="0" x2="${W}" y1="${y(D.cap)}" y2="${y(D.cap)}" stroke="var(--mute)" stroke-dasharray="3 3"/>
      <line x1="0" x2="${W}" y1="${y(D.bust)}" y2="${y(D.bust)}" stroke="var(--neg)" stroke-dasharray="3 3" opacity=".6"/>
      <path d="${d}" fill="none" stroke="${col}" stroke-width="2" stroke-linejoin="round"/>`;
  });
}
const ro = new ResizeObserver(drawSm); ro.observe($("multi"));

// monthly strips
const cell = w => {
  if (Math.abs(w) < 1e-4) return "var(--zero)";
  const a = Math.min(1, 0.3 + Math.abs(w) / 0.15 * 0.7);
  return `color-mix(in srgb, var(${w > 0 ? "--pos" : "--neg"}) ${Math.round(a * 100)}%, var(--zero))`;
};
$("wk").innerHTML = `<tr><th>ทีม</th><th>${nM} เดือนในช่วงสอบ</th><th class="n">เดือนขาดทุน</th><th class="n">ขาดทุนติดกันนานสุด</th><th class="n">เดือนดีสุด</th><th class="n">เดือนแย่สุด</th></tr>` +
  byTest.map(r => `<tr><td>${esc(r.name)}</td><td><div class="weeks">${r.test.monthly.map((w, i) => `<i class="${i === r.test.two_losing_at ? "mark" : ""}" data-tip="${r.test.labels[i]}: ${pct(w, 1)}" style="background:${cell(w)}"></i>`).join("")}</div></td>
  <td class="n">${r.test.neg_months}/${r.test.months}</td><td class="n">${r.test.worst_streak} เดือน</td><td class="n ${cls(r.test.best_month)}">${pct(r.test.best_month)}</td><td class="n ${cls(r.test.worst_month)}">${pct(r.test.worst_month)}</td></tr>`).join("");

const bestM = Math.max(...R.map(r => r.test.best_month));
const minLow = Math.min(...R.map(r => r.test.low));
const longOnlyWin = winners.filter(r => !r.short).length;
$("verdict").innerHTML = D.gold ? `<b>สิ่งที่ข้อมูลบอก</b><ul>
<li><b>ทองขึ้นแรงตลอด 2 ปี:</b> ซื้อแล้วถือได้ ${pct(R[0].test.buy_hold)} ทีมที่ชนะ ${longOnlyWin} ใน ${winners.length} ทีมเป็นทีมที่ซื้ออย่างเดียว ถ้าทองเปลี่ยนเป็นขาลงหรือไซด์เวย์ สูตรเหล่านี้อาจขาดทุนหนัก</li>
<li><b>ไม้ 0.05 lot กับทุน 1,000 USD ใหญ่มาก:</b> ทองราคา 4,000 ดอลลาร์ 0.05 lot เท่ากับถือทองมูลค่า 20,000 ดอลลาร์ หรือประมาณ 20 เท่าของทุน กำไรจึงพุ่งได้หลายร้อยเปอร์เซ็นต์ และขาดทุนก็หนักได้เร็วพอกัน</li>
<li><b>ไม่มีทีมไหนเงินหมด แต่มีทีมเฉียด:</b> เงินต่ำสุดของทีมที่แย่ที่สุดคือ ${money(minLow)} ทุกทีมเคยติดลบจากทุนก่อนจะกำไร</li>
<li><b>ตั้งทีมใหม่:</b> เดือนที่ได้ +50% เกิดขึ้น ${m50} ครั้ง จาก ${nM * 10} ทีม-เดือน (เดือนที่ดีที่สุด ${pct(Math.max(...R.map(r => r.test.best_month)))})</li></ul>`
: `<b>สิ่งที่ข้อมูลบอก</b><ul>
<li><b>เรียนเก่ง แต่สอบตก:</b> สูตรที่เลือกจากปีเดียวเข้ากับปีนั้นพอดี (overfitting) พอตลาดเปลี่ยน กำไรก็หายไป</li>
<li><b>ไม่มีใครเจ๊ง:</b> ทีมที่แย่ที่สุดเหลือต่ำสุด ${money(minLow)}</li>
<li><b>ถ้าใช้กติกาขาดทุน 2 เดือนติด:</b> ${two.length} ใน 10 ทีมจะโดนยุบ</li>
<li><b>ตั้งทีมใหม่:</b> เดือนที่ได้ +50% เกิดขึ้น ${m50} ครั้ง จาก ${nM * 10} ทีม-เดือน</li></ul>`;

// team cards
$("teams").innerHTML = R.map((r, i) => `<div class="card"><h3>ทีม ${i + 1} · ${esc(r.name)}</h3><p class="idea">${esc(r.idea)}</p>
  <div class="role"><span>ฝ่ายกลยุทธ์</span><span>${esc(r.params)}${r.short ? " · เปิดชอร์ตได้" : " · ซื้ออย่างเดียว"}</span></div>
  <div class="role"><span>ฝ่ายวิเคราะห์</span><span>${esc(r.coin)} กราฟ ${esc(r.tf)} · ${esc(r.filter)}</span></div>
  <div class="role"><span>ฝ่ายเทรด</span><span>${esc(r.trader)}</span></div>
  <div class="stats"><span>เรียน <b class="${cls(r.train.return)}">${pct(r.train.return)}</b></span><span>สอบ <b class="${cls(r.test.return)}">${pct(r.test.return)}</b></span>
  <span>ขาดทุนสูงสุด <b>${pct(-r.test.max_dd)}</b></span><span>ชนะ <b>${(r.test.winrate * 100).toFixed(0)}%</b> จาก ${r.test.trades} ไม้</span></div></div>`).join("");

$("full").innerHTML = `<tr><th>ทีม</th><th>ตลาด</th><th class="n">เรียน</th><th class="n">สอบ</th><th class="n">ซื้อแล้วถือ</th><th class="n">ขาดทุนสูงสุด</th><th class="n">ไม้</th><th class="n">อัตราชนะ</th><th class="n">Profit factor</th><th class="n">เงินต่ำสุด</th></tr>` +
  byTest.map(r => `<tr><td>${esc(r.name)}</td><td>${esc(r.coin)} ${esc(r.tf)}</td><td class="n ${cls(r.train.return)}">${pct(r.train.return)}</td><td class="n ${cls(r.test.return)}">${pct(r.test.return)}</td>
  <td class="n ${cls(r.test.buy_hold)}">${pct(r.test.buy_hold)}</td><td class="n">${pct(-r.test.max_dd)}</td><td class="n">${r.test.trades}</td><td class="n">${(r.test.winrate * 100).toFixed(0)}%</td>
  <td class="n">${r.test.profit_factor > 20 ? "> 20" : r.test.profit_factor.toFixed(2)}</td><td class="n">${Math.round(r.test.low).toLocaleString()}</td></tr>`).join("");

$("costs").innerHTML = D.gold
  ? "ราคาทองจาก PAXG/USDT (เหรียญที่ผูกกับทอง 1 ออนซ์) ตัดช่วงเสาร์-อาทิตย์ออกเหมือนตลาด forex · คิด spread 0.30 ดอลลาร์ slippage 0.05 ดอลลาร์ต่อฝั่ง swap −6 ดอลลาร์ต่อ lot ต่อคืน · margin 1:100 โบรกปิดสถานะเมื่อ margin level ต่ำกว่า 50%"
  : "คิดค่าธรรมเนียม 0.1% ต่อฝั่ง และ slippage 0.05% แล้ว ไม่ใช้เลเวอเรจ ราคาจาก Binance ทุกแท่งเทียน";
const tip = $("tip");
document.addEventListener("mousemove", e => {
  const t = e.target.closest("[data-tip]");
  if (!t) { tip.style.display = "none"; return; }
  tip.textContent = t.dataset.tip; tip.style.display = "block";
  tip.style.left = Math.min(e.clientX + 12, innerWidth - 260) + "px"; tip.style.top = e.clientY + 14 + "px";
});
}
</script></body></html>
"""
