"""Backtest report page for the 10 teams' study + exam."""
import html
import json

from . import toon_style
from .dashboard import FILTER_TH
from .engine import fmt
from .summary_art import icon, mascot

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
    v, bh = t["test"]["return"], t["test"]["buy_hold"]
    st = "buy" if v > bh else "wait" if v >= 0 else "sell"
    return {
        "key": t.get("key"), "name": t["name"], "idea": t["idea"],
        "coin": "XAUUSD" if g.get("market") == "gold" else g["symbol"].replace("USDT", ""), "tf": g["timeframe"],
        "short": g["strategist"]["allow_short"],
        "params": " · ".join(f"{PARAM_TH.get(k, k)} {round(v, 2) if isinstance(v, float) else v}" for k, v in p.items()),
        "filter": FILTER_TH[g["analyst"]["filter"]],
        "trader": (f"เสี่ยง {tr['risk_pct']:.1%} ของเงินต่อไม้ (0.01–0.05 lot)" if "risk_pct" in tr else f"ไม้ละ {tr['size']:.0%} ของทุน")
                  + f" · ตัดขาดทุน {tr['stop_atr']:.1f} ATR · ทำกำไร {tr['tp_atr']:.1f} ATR",
        "train": t["train"], "test": t["test"],
        # toon mascots (trusted SVG made here): face = beat buy & hold / still up / lost money
        "m40": mascot(t.get("key"), st, t["name"], 40, cls="still"), "m64": mascot(t.get("key"), st, t["name"], 64),
    }


CSS = """
.bars{list-style:none;margin:0;padding:8px 16px}
.br{display:grid;grid-template-columns:40px minmax(0,1fr) auto;grid-template-rows:auto auto;gap:2px 12px;align-items:center;padding:10px 0}
.br .mascot{grid-row:span 2}.br .v{grid-row:1;grid-column:3}.br+.br{border-top:2px dashed var(--dash)}
.br .lab b{display:block;font-weight:600;line-height:1.4}.br .lab small{display:block;color:var(--mute);font-size:14px;line-height:1.4}
.btr{grid-column:2/4;grid-row:2;position:relative;height:30px}
.btr .mid{position:absolute;left:50%;top:-3px;bottom:-3px;width:2px;background:var(--ink)}
.btr .bar{position:absolute;top:2px;height:14px;border:2px solid var(--line);border-radius:4px;box-shadow:2px 2px 0 var(--shadow)}
.btr .bh{position:absolute;top:21px;height:7px;border-radius:2px;background:var(--wait);opacity:.7}
.br .v{text-align:right;white-space:nowrap;font:600 18px/1.3 var(--disp);font-variant-numeric:tabular-nums}
@media(min-width:900px){.br{grid-template-columns:40px 14em minmax(0,1fr) 6em;grid-template-rows:auto}.br .mascot,.br .v{grid-row:auto}.br .v{grid-column:auto}.btr{grid-column:auto;grid-row:auto}}
.legend{display:flex;gap:8px 18px;flex-wrap:wrap;color:var(--mute);font-size:14px;margin-top:12px}
.legend i{display:inline-block;width:16px;height:10px;border-radius:3px;margin-right:6px;vertical-align:middle;border:2px solid var(--line)}
.multi{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,240px),1fr));gap:16px}
.sm{padding:12px 14px}.sm .smh{display:flex;gap:10px;align-items:center}.sm h4{margin:0;font:500 17px/1.4 var(--disp)}.sm .sub{margin-top:2px}
.sm svg.eq{display:block;width:100%;height:110px;margin-top:6px}
.weeks{display:flex;gap:3px;flex-wrap:wrap;min-width:180px}
.weeks i{width:18px;height:18px;border-radius:4px;display:block;border:1.5px solid var(--line)}
.weeks i.mark{outline:3px solid var(--ink);outline-offset:1px}
.tcards{display:grid;grid-template-columns:minmax(0,1fr);gap:16px}@media(min-width:900px){.tcards{grid-template-columns:repeat(2,minmax(0,1fr))}}
.tc .th{grid-template-columns:64px minmax(0,1fr);min-height:64px}.tc .idea{color:var(--mute);font-size:15px;margin:2px 0 0;line-height:1.5}
.stats{display:flex;flex-wrap:wrap;gap:6px 18px;font-size:15px;margin-top:12px;padding-top:10px;border-top:2px dashed var(--dash)}
.stats b{font-variant-numeric:tabular-nums}
.callout{background:var(--gold-soft)}.callout ul{margin:6px 0 0;padding-left:20px}.callout li{margin:6px 0}
"""


def build(study, title="ผล backtest 10 ทีมเทรดทอง"):
    rows = [_row(t) for t in study["teams"]]
    payload = {
        "train": [fmt(x)[:10] for x in study["train"]], "test": [fmt(x)[:10] for x in study["test"]],
        "trials": study["trials"], "rows": rows,
        "gold": study.get("market") == "gold",
        "cap": study.get("capital", 10_000), "cur": "USD" if study.get("market") == "gold" else "บาท",
        "bust": 40 if study.get("market") == "gold" else study.get("capital", 10_000) / 10,
        "ic": {"idea": icon("i-idea"), "chart": icon("i-chart"), "trade": icon("i-trade"), "team": icon("i-team"),
               "trophy": icon("i-trophy"), "wallet": icon("i-wallet"), "warn": icon("i-warn"), "cal": icon("i-cal")},
    }
    data = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    I = icon
    body = f"""
<header class="hero"><div class="w">
 <span class="sim">{I("i-warn")}ทดสอบย้อนหลัง · บัญชีจำลอง · ไม่ใช่เงินจริง</span>
 <h1 id="h"></h1>
 <p class="lede" id="lede"></p>
 <p class="sub" id="period"></p>
 <div class="figs2" id="figs"></div>
</div></header>
<main class="w">
<section><div class="sechead">{I("i-trophy")}<h2>ผลสอบ 2 ปี: ช่วงที่ทีมไม่เคยเห็นข้อมูลมาก่อน</h2></div>
<p class="lead">แท่งหนาคือกำไรหรือขาดทุนของทีม แท่งฟ้าบางด้านล่างคือผลถ้าแค่ซื้อแล้วถือไว้เฉยๆ (buy &amp; hold) เพื่อเทียบว่าทีมทำได้ดีกว่าการไม่ทำอะไรหรือไม่ · หน้ามาสคอตยิ้ม = ชนะถือเฉยๆ</p>
<div class="card" style="padding:0"><div class="bars" id="bars"></div></div>
<div class="legend"><span><i style="background:var(--buy)"></i>ทีมได้กำไร</span><span><i style="background:var(--sell)"></i>ทีมขาดทุน</span><span><i style="background:var(--wait);border-color:var(--wait)"></i>ซื้อแล้วถือ</span></div>
</section>

<section><div class="sechead">{I("i-wallet")}<h2>เงินของแต่ละทีมตลอด 2 ปี</h2></div>
<p class="lead" id="smnote"></p>
<div class="multi" id="multi"></div>
</section>

<section><div class="sechead">{I("i-cal")}<h2>ผลรายเดือน</h2></div>
<p class="lead">ช่องละ 1 เดือนในช่วงสอบ สีเขียวคือเดือนที่ได้กำไร สีแดงคือขาดทุน สีเทาคือเท่าทุน เข้มมากคือขยับมาก กรอบหนาคือเดือนที่ขาดทุนติดกันครบ 2 เดือนเป็นครั้งแรก</p>
<div class="card tbl"><table id="wk"></table></div>
<div class="card callout note" id="verdict"></div>
</section>

<section><div class="sechead">{I("i-team")}<h2>ทีมทั้ง 10 และสูตรที่แต่ละทีมเลือก</h2></div>
<p class="lead">ฝ่ายกลยุทธ์เลือกค่าของสูตร ฝ่ายวิเคราะห์เลือกตลาด กรอบเวลา และตัวกรองตลาด ฝ่ายเทรดเลือกขนาดไม้ จุดตัดขาดทุน และจุดทำกำไร ทั้งหมดได้จากช่วงเรียนเท่านั้น</p>
<div class="tcards" id="teams"></div>
</section>

<section><div class="sechead">{I("i-list")}<h2>ตารางเต็ม</h2></div>
<div class="card tbl"><table id="full"></table></div>
</section>

<section><div class="sechead">{I("i-warn")}<h2>ข้อควรรู้ก่อนเชื่อตัวเลข</h2></div>
<div class="card callout note">{I("i-warn")}<ul>
<li>ตัวเลขช่วง <b>เรียน</b> ดูดีเกินจริงเสมอ เพราะทีมเลือกสูตรที่บังเอิญเข้ากับข้อมูลชุดนั้นที่สุด ให้ดูช่วง <b>สอบ</b> เป็นหลัก</li>
<li id="costs"></li>
<li>ช่วงสอบ 2 ปีผ่านทั้งขาขึ้นและขาลง จึงน่าเชื่อกว่าการทดสอบสั้นๆ แต่ยังเป็นแค่ 1 เส้นทางของตลาด</li>
<li>ผลในอดีตไม่รับประกันอนาคต นี่คือการเทรดกระดาษ ยังไม่ใช่คำแนะนำให้ลงเงินจริง</li>
</ul></div>
</section>
<div id="tip"></div>
</main>
{toon_style.footer("ทดสอบย้อนหลังด้วยบัญชีจำลอง ไม่ได้ส่งคำสั่งไปโบรกเกอร์ใดๆ ไม่ใช่คำแนะนำการลงทุน", "backtest.html")}"""
    desc = ("รายงานผลทดสอบย้อนหลัง (backtest) ของ 10 ทีมเทรดทองคำ XAUUSD อัตโนมัติ สไตล์การ์ตูน แต่ละทีมมีมาสคอตของตัวเอง "
            "เรียนรู้จากข้อมูลช่วงแรกแล้วสอบกับข้อมูลที่ไม่เคยเห็น แสดงกำไร ขาดทุนสูงสุด อัตราชนะ ผลรายเดือนตลอด 2 ปี "
            "และกราฟเงินของแต่ละทีมเทียบกับเส้นเจ๊ง")
    return toon_style.page(title, desc, body, CSS, SCRIPT.replace("__DATA__", data), "backtest.html")


SCRIPT = r"""<script>
{
const D = __DATA__;
const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const pct = (v, d = 1) => { const a = Math.abs(v * 100).toFixed(d); return (+a === 0 ? "" : v >= 0 ? "+" : "−") + a + "%"; };
const cls = v => v > 0 ? "up" : v < 0 ? "dn" : "flat";
const IC = D.ic;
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
  [`${winners.length}/10`, "ทีมที่ยังกำไรหลัง 2 ปี", "trophy"],
  [`${bust.length}/10`, "ทีมที่เงินหมด", "warn"],
  [`${pct(avgTrain, 0)} → ${pct(avgTest, 0)}`, "กำไรเฉลี่ย: ช่วงเรียน → ช่วงสอบ", "wallet"],
  [`${two.length}/10`, "ทีมที่เคยขาดทุน 2 เดือนติดกัน", "cal"],
].map(([v, k, ic]) => `<div class="card"><span class="ic">${IC[ic]}${k}</span><b>${v}</b></div>`).join("");

// bars
const mx = Math.max(0.05, ...R.flatMap(r => [Math.abs(r.test.return), Math.abs(r.test.buy_hold)]));
const seg = v => { const w = Math.abs(v) / mx * 50; return v >= 0 ? `left:50%;width:${w}%` : `left:${50 - w}%;width:${w}%`; };
$("bars").innerHTML = byTest.map(r => `<div class="br">${r.m40}<div class="lab"><b>${esc(r.name)}</b><small>${esc(r.coin)} ${esc(r.tf)}</small></div>
  <div class="btr" data-tip="${esc(r.name)}: ทีม ${pct(r.test.return)} · ซื้อแล้วถือ ${pct(r.test.buy_hold)} · ขาดทุนสูงสุด ${pct(-r.test.max_dd)}">
  <div class="mid"></div><div class="bar" style="${seg(r.test.return)};background:var(${r.test.return >= 0 ? "--buy" : "--sell"})"></div>
  <div class="bh" style="${seg(r.test.buy_hold)}"></div></div>
  <div class="v ${cls(r.test.return)}">${pct(r.test.return)}</div></div>`).join("");

// equity small multiples
const yMax = Math.max(D.cap, ...R.flatMap(r => r.test.curve.map(p => p[1]))) * 1.05;
const t0 = R[0].test.curve[0][0], t1 = R[0].test.curve.at(-1)[0];
$("multi").innerHTML = byTest.map((r, i) => `<div class="card sm"><div class="smh">${r.m40}<div><h4>${esc(r.name)}</h4><div class="sub">${esc(r.coin)} ${esc(r.tf)} · จบที่ ${money(r.test.equity)} · ต่ำสุด ${Math.round(r.test.low).toLocaleString()}</div></div></div><svg class="eq" data-i="${i}" role="img" aria-label="กราฟเงินของ ${esc(r.name)}"></svg></div>`).join("");
function drawSm() {
  document.querySelectorAll(".sm svg.eq").forEach(svg => {
    const r = byTest[+svg.dataset.i], W = svg.clientWidth || 220, H = 110;
    const x = t => (t - t0) / (t1 - t0) * W, y = v => H - 4 - v / yMax * (H - 8);
    const d = r.test.curve.map((p, j) => (j ? "L" : "M") + x(p[0]).toFixed(1) + " " + y(p[1]).toFixed(1)).join("");
    const col = r.test.return >= 0 ? "var(--buy)" : "var(--sell)";
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    svg.innerHTML = `<line x1="0" x2="${W}" y1="${y(D.cap)}" y2="${y(D.cap)}" stroke="var(--mute)" stroke-dasharray="3 3"/>
      <line x1="0" x2="${W}" y1="${y(D.bust)}" y2="${y(D.bust)}" stroke="var(--sell)" stroke-dasharray="3 3" opacity=".7"/>
      <path d="${d}" fill="none" stroke="${col}" stroke-width="2.5" stroke-linejoin="round"/>`;
  });
}
const ro = new ResizeObserver(drawSm); ro.observe($("multi"));

// monthly strips
const cell = w => {
  if (Math.abs(w) < 1e-4) return "var(--dead-bg)";
  const a = Math.min(1, 0.3 + Math.abs(w) / 0.15 * 0.7);
  return `color-mix(in srgb, var(${w > 0 ? "--buy" : "--sell"}) ${Math.round(a * 100)}%, var(--card))`;
};
$("wk").innerHTML = `<tr><th>ทีม</th><th>${nM} เดือนในช่วงสอบ</th><th class="n">เดือนขาดทุน</th><th class="n">ขาดทุนติดกันนานสุด</th><th class="n">เดือนดีสุด</th><th class="n">เดือนแย่สุด</th></tr>` +
  byTest.map(r => `<tr><td><b>${esc(r.name)}</b></td><td><div class="weeks">${r.test.monthly.map((w, i) => `<i class="${i === r.test.two_losing_at ? "mark" : ""}" data-tip="${r.test.labels[i]}: ${pct(w, 1)}" style="background:${cell(w)}"></i>`).join("")}</div></td>
  <td class="n">${r.test.neg_months}/${r.test.months}</td><td class="n">${r.test.worst_streak} เดือน</td><td class="n ${cls(r.test.best_month)}">${pct(r.test.best_month)}</td><td class="n ${cls(r.test.worst_month)}">${pct(r.test.worst_month)}</td></tr>`).join("");

const bestM = Math.max(...R.map(r => r.test.best_month));
const minLow = Math.min(...R.map(r => r.test.low));
const longOnlyWin = winners.filter(r => !r.short).length;
$("verdict").innerHTML = IC.warn + (D.gold ? `<div><b>สิ่งที่ข้อมูลบอก</b><ul>
<li><b>ทองขึ้นแรงตลอด 2 ปี:</b> ซื้อแล้วถือได้ ${pct(R[0].test.buy_hold)} ทีมที่ชนะ ${longOnlyWin} ใน ${winners.length} ทีมเป็นทีมที่ซื้ออย่างเดียว ถ้าทองเปลี่ยนเป็นขาลงหรือไซด์เวย์ สูตรเหล่านี้อาจขาดทุนหนัก</li>
<li><b>ไม้ 0.05 lot กับทุน 1,000 USD ใหญ่มาก:</b> ทองราคา 4,000 ดอลลาร์ 0.05 lot เท่ากับถือทองมูลค่า 20,000 ดอลลาร์ หรือประมาณ 20 เท่าของทุน กำไรจึงพุ่งได้หลายร้อยเปอร์เซ็นต์ และขาดทุนก็หนักได้เร็วพอกัน</li>
<li><b>ไม่มีทีมไหนเงินหมด แต่มีทีมเฉียด:</b> เงินต่ำสุดของทีมที่แย่ที่สุดคือ ${money(minLow)} ทุกทีมเคยติดลบจากทุนก่อนจะกำไร</li>
<li><b>ตั้งทีมใหม่:</b> เดือนที่ได้ +50% เกิดขึ้น ${m50} ครั้ง จาก ${nM * 10} ทีม-เดือน (เดือนที่ดีที่สุด ${pct(Math.max(...R.map(r => r.test.best_month)))})</li></ul></div>`
: `<div><b>สิ่งที่ข้อมูลบอก</b><ul>
<li><b>เรียนเก่ง แต่สอบตก:</b> สูตรที่เลือกจากปีเดียวเข้ากับปีนั้นพอดี (overfitting) พอตลาดเปลี่ยน กำไรก็หายไป</li>
<li><b>ไม่มีใครเจ๊ง:</b> ทีมที่แย่ที่สุดเหลือต่ำสุด ${money(minLow)}</li>
<li><b>ถ้าใช้กติกาขาดทุน 2 เดือนติด:</b> ${two.length} ใน 10 ทีมจะโดนยุบ</li>
<li><b>ตั้งทีมใหม่:</b> เดือนที่ได้ +50% เกิดขึ้น ${m50} ครั้ง จาก ${nM * 10} ทีม-เดือน</li></ul></div>`);

// team cards
$("teams").innerHTML = R.map((r, i) => `<article class="card tc"><div class="th">${r.m64}<div><h3>ทีม ${i + 1} · ${esc(r.name)}</h3><p class="idea">${esc(r.idea)}</p></div></div>
  <ul class="roles"><li>${IC.idea}<span><b>ฝ่ายกลยุทธ์:</b> ${esc(r.params)}${r.short ? " · เปิดชอร์ตได้" : " · ซื้ออย่างเดียว"}</span></li>
  <li>${IC.chart}<span><b>ฝ่ายวิเคราะห์:</b> ${esc(r.coin)} กราฟ ${esc(r.tf)} · ${esc(r.filter)}</span></li>
  <li>${IC.trade}<span><b>ฝ่ายเทรด:</b> ${esc(r.trader)}</span></li></ul>
  <div class="stats"><span>เรียน <b class="${cls(r.train.return)}">${pct(r.train.return)}</b></span><span>สอบ <b class="${cls(r.test.return)}">${pct(r.test.return)}</b></span>
  <span>ขาดทุนสูงสุด <b>${pct(-r.test.max_dd)}</b></span><span>ชนะ <b>${(r.test.winrate * 100).toFixed(0)}%</b> จาก ${r.test.trades} ไม้</span></div></article>`).join("");

$("full").innerHTML = `<tr><th>ทีม</th><th>ตลาด</th><th class="n">เรียน</th><th class="n">สอบ</th><th class="n">ซื้อแล้วถือ</th><th class="n">ขาดทุนสูงสุด</th><th class="n">ไม้</th><th class="n">อัตราชนะ</th><th class="n">Profit factor</th><th class="n">เงินต่ำสุด</th></tr>` +
  byTest.map(r => `<tr><td><b>${esc(r.name)}</b></td><td>${esc(r.coin)} ${esc(r.tf)}</td><td class="n ${cls(r.train.return)}">${pct(r.train.return)}</td><td class="n ${cls(r.test.return)}">${pct(r.test.return)}</td>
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
</script>
"""
