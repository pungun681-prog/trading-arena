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
        "coin": g["symbol"].replace("USDT", ""), "tf": g["timeframe"],
        "short": g["strategist"]["allow_short"],
        "params": " · ".join(f"{PARAM_TH.get(k, k)} {round(v, 2) if isinstance(v, float) else v}" for k, v in p.items()),
        "filter": FILTER_TH[g["analyst"]["filter"]],
        "trader": f"ไม้ละ {tr['size']:.0%} ของทุน · ตัดขาดทุน {tr['stop_atr']:.1f} ATR · ทำกำไร {tr['tp_atr']:.1f} ATR",
        "train": t["train"], "test": t["test"],
    }


def build(study, title="ผล backtest 10 ทีม"):
    rows = [_row(t) for t in study["teams"]]
    payload = {
        "train": [fmt(x)[:10] for x in study["train"]], "test": [fmt(x)[:10] for x in study["test"]],
        "trials": study["trials"], "rows": rows,
    }
    data = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    return TEMPLATE.replace("__TITLE__", html.escape(title)).replace("__DATA__", data)


TEMPLATE = r"""<!DOCTYPE html>
<html lang="th"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__</title>
<meta name="claude:search" content="รายงานผลทดสอบย้อนหลัง (backtest) ของ 10 ทีมเทรดอัตโนมัติ แต่ละทีมมีสไตล์การเทรดของตัวเอง เรียนรู้จากข้อมูลช่วงแรกแล้วสอบกับข้อมูลที่ไม่เคยเห็น แสดงกำไร ขาดทุนสูงสุด อัตราชนะ และผลรายสัปดาห์เทียบกับกติกายุบทีม เป็นหน้ารายงานแบบบทความพร้อมกราฟแท่งและตาราง">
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
.weeks i{width:16px;height:16px;border-radius:2px;display:block}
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

<h2>ผลสอบจริง: ช่วงที่ทีมไม่เคยเห็นข้อมูลมาก่อน</h2>
<p class="note">แท่งสีคือกำไรหรือขาดทุนของทีม แท่งเทาบางด้านล่างคือผลถ้าแค่ซื้อเหรียญเดียวกันแล้วถือไว้เฉยๆ (buy &amp; hold) เพื่อเทียบว่าทีมทำได้ดีกว่าการไม่ทำอะไรหรือไม่</p>
<div class="bars" id="bars"></div>
<div class="legend"><span><i style="background:var(--pos)"></i>ทีมได้กำไร</span><span><i style="background:var(--neg)"></i>ทีมขาดทุน</span><span><i style="background:var(--mute);opacity:.45"></i>ซื้อแล้วถือ</span></div>

<h2>ถ้าใช้กติกาเดิม: ขาดทุนสัปดาห์เดียวก็ยุบ</h2>
<p class="note">ช่องละ 1 สัปดาห์ในช่วงสอบ สีน้ำเงินคือสัปดาห์ที่ได้กำไร สีแดงคือขาดทุน สีเทาคือไม่มีสถานะหรือเท่าทุน เข้มมากคือขยับมาก</p>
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
<li>คิดค่าธรรมเนียม 0.1% ต่อฝั่ง และ slippage 0.05% แล้ว ไม่ใช้เลเวอเรจ ราคาจาก Binance ทุกแท่งเทียน</li>
<li>ช่วงสอบยาวประมาณ 4 เดือน ยังสั้นเกินกว่าจะสรุปว่าสูตรไหนดีจริงในระยะยาว</li>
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
const byTest = [...R].sort((a, b) => b.test.return - a.test.return);
const winners = R.filter(r => r.test.return > 0);
const beatBH = R.filter(r => r.test.return > r.test.buy_hold);
const best = byTest[0];
const surv = R.map(r => r.test.survive_weeks);
const w50 = R.reduce((s, r) => s + r.test.weeks_50, 0);
const nWeeks = R[0].test.weeks;

$("h").textContent = `${winners.length} ใน 10 ทีมทำกำไรได้ในช่วงสอบ แต่กติกา "ขาดทุนสัปดาห์เดียวยุบ" จะยุบเกือบทุกทีมภายในไม่กี่สัปดาห์`;
$("lede").textContent = `แต่ละทีมเรียนรู้จากข้อมูลจริง ${D.trials} แบบเพื่อหาสูตรที่ดีที่สุดของตัวเอง แล้วนำสูตรนั้นไปสอบกับ ${nWeeks} สัปดาห์ถัดมาที่ไม่เคยเห็น ทีมที่ดีที่สุดคือ "${best.name}" ได้ ${pct(best.test.return)} ส่วนสัปดาห์ที่ได้กำไรถึง +50% ตามเงื่อนไขตั้งทีมใหม่ เกิดขึ้น ${w50} ครั้งจากทั้งหมด ${nWeeks * 10} ทีม-สัปดาห์`;
$("period").textContent = `ช่วงเรียน ${D.train[0]} ถึง ${D.train[1]} · ช่วงสอบ ${D.test[0]} ถึง ${D.test[1]} · ทุนทีมละ 10,000 บาท`;

const med = a => { const s = [...a].sort((x, y) => x - y); return (s[4] + s[5]) / 2; };
$("figs").innerHTML = [
  [`${winners.length}/10`, "ทีมที่กำไรในช่วงสอบ", "acc"],
  [`${beatBH.length}/10`, "ทีมที่ชนะการซื้อแล้วถือ", ""],
  [pct(best.test.return), `ดีที่สุด: ${esc(best.name)}`, ""],
  [`${med(surv)}`, "สัปดาห์ที่รอดได้ก่อนโดนยุบ (ค่ากลาง)", ""],
].map(([v, k, c]) => `<div class="fig"><b class="${c}">${v}</b><span>${k}</span></div>`).join("");

// bars
const mx = Math.max(0.05, ...R.flatMap(r => [Math.abs(r.test.return), Math.abs(r.test.buy_hold)]));
const seg = v => { const w = Math.abs(v) / mx * 50; return v >= 0 ? `left:50%;width:${w}%` : `left:${50 - w}%;width:${w}%`; };
$("bars").innerHTML = byTest.map(r => `<div class="br"><div class="lab">${esc(r.name)}<small>${esc(r.coin)} ${esc(r.tf)}</small></div>
  <div class="track" data-tip="${esc(r.name)}: ทีม ${pct(r.test.return)} · ซื้อแล้วถือ ${pct(r.test.buy_hold)} · ขาดทุนสูงสุด ${pct(-r.test.max_dd)}">
  <div class="mid"></div><div class="bar" style="${seg(r.test.return)};background:var(${r.test.return >= 0 ? "--pos" : "--neg"})"></div>
  <div class="bh" style="${seg(r.test.buy_hold)}"></div></div>
  <div class="v ${cls(r.test.return)}">${pct(r.test.return)}</div></div>`).join("");

// weekly strips
const cell = w => {
  if (Math.abs(w) < 1e-4) return "var(--zero)";
  const a = Math.min(1, 0.3 + Math.abs(w) / 0.08 * 0.7);
  return `color-mix(in srgb, var(${w > 0 ? "--pos" : "--neg"}) ${Math.round(a * 100)}%, var(--zero))`;
};
$("wk").innerHTML = `<tr><th>ทีม</th><th>${nWeeks} สัปดาห์ในช่วงสอบ</th><th class="n">สัปดาห์ขาดทุน</th><th class="n">รอดก่อนยุบ</th><th class="n">สัปดาห์ดีสุด</th></tr>` +
  byTest.map(r => `<tr><td>${esc(r.name)}</td><td><div class="weeks">${r.test.weekly.map((w, i) => `<i data-tip="สัปดาห์ ${i + 1}: ${pct(w, 2)}" style="background:${cell(w)}"></i>`).join("")}</div></td>
  <td class="n">${r.test.neg_weeks}/${r.test.weeks}</td><td class="n">${r.test.survive_weeks} สัปดาห์</td><td class="n ${cls(r.test.best_week)}">${pct(r.test.best_week)}</td></tr>`).join("");

const bestWeek = Math.max(...R.map(r => r.test.best_week));
$("verdict").innerHTML = `<b>สิ่งที่ข้อมูลบอก</b><ul>
<li>ทุกทีมมีสัปดาห์ขาดทุน ค่าเฉลี่ย ${(R.reduce((s, r) => s + r.test.neg_weeks, 0) / 10).toFixed(1)} จาก ${nWeeks} สัปดาห์ แม้แต่ทีมที่จบด้วยกำไร ถ้ายุบทันทีที่ขาดทุน ทีมดีจะถูกยุบพร้อมทีมแย่</li>
<li>สัปดาห์ที่ดีที่สุดของทุกทีมรวมกันอยู่ที่ ${pct(bestWeek)} ห่างจากเกณฑ์ +50% มาก โดยไม่ใช้เลเวอเรจ เงื่อนไขตั้งทีมใหม่แทบจะไม่มีทางเกิด</li>
<li>ข้อเสนอ: วัดผลแบบสะสม 4 สัปดาห์ ยุบเมื่อขาดทุนเกิน −5% และตั้งทีมใหม่เมื่อได้ +5% ขึ้นไป (+10% ตั้ง 2 ทีม) ตัวเลขทั้งหมดแก้ได้ในไฟล์ config.json</li></ul>`;

// team cards
$("teams").innerHTML = R.map((r, i) => `<div class="card"><h3>ทีม ${i + 1} · ${esc(r.name)}</h3><p class="idea">${esc(r.idea)}</p>
  <div class="role"><span>ฝ่ายกลยุทธ์</span><span>${esc(r.params)}${r.short ? " · เปิดชอร์ตได้" : " · ซื้ออย่างเดียว"}</span></div>
  <div class="role"><span>ฝ่ายวิเคราะห์</span><span>${esc(r.coin)} กราฟ ${esc(r.tf)} · ${esc(r.filter)}</span></div>
  <div class="role"><span>ฝ่ายเทรด</span><span>${esc(r.trader)}</span></div>
  <div class="stats"><span>เรียน <b class="${cls(r.train.return)}">${pct(r.train.return)}</b></span><span>สอบ <b class="${cls(r.test.return)}">${pct(r.test.return)}</b></span>
  <span>ขาดทุนสูงสุด <b>${pct(-r.test.max_dd)}</b></span><span>ชนะ <b>${(r.test.winrate * 100).toFixed(0)}%</b> จาก ${r.test.trades} ไม้</span></div></div>`).join("");

$("full").innerHTML = `<tr><th>ทีม</th><th>ตลาด</th><th class="n">เรียน</th><th class="n">สอบ</th><th class="n">ซื้อแล้วถือ</th><th class="n">ขาดทุนสูงสุด</th><th class="n">ไม้</th><th class="n">อัตราชนะ</th><th class="n">Profit factor</th><th class="n">สัปดาห์แย่สุด</th></tr>` +
  byTest.map(r => `<tr><td>${esc(r.name)}</td><td>${esc(r.coin)} ${esc(r.tf)}</td><td class="n ${cls(r.train.return)}">${pct(r.train.return)}</td><td class="n ${cls(r.test.return)}">${pct(r.test.return)}</td>
  <td class="n ${cls(r.test.buy_hold)}">${pct(r.test.buy_hold)}</td><td class="n">${pct(-r.test.max_dd)}</td><td class="n">${r.test.trades}</td><td class="n">${(r.test.winrate * 100).toFixed(0)}%</td>
  <td class="n">${r.test.profit_factor > 20 ? "> 20" : r.test.profit_factor.toFixed(2)}</td><td class="n ${cls(r.test.worst_week)}">${pct(r.test.worst_week)}</td></tr>`).join("");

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
