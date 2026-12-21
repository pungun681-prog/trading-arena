"""The manager's review page: logic, sustainability and risk of every team (toon look, see arena/toon_style.py)."""
import json

from . import toon_style
from .summary_art import host, icon, mascot

ORDER = {"คงไว้": 0, "เฝ้าดู": 1, "ส่งไปเรียนใหม่": 2}

CSS = """
.hero h1{font-size:clamp(28px,4.2vw,42px)}
.sum{margin:0;padding-left:20px}.sum li{padding:6px 0;font-size:16px;line-height:1.6}
.sum li+li{border-top:2px dashed var(--dash)}.sum li .i{width:24px;height:24px;margin-top:2px}
.boss{display:grid;grid-template-columns:64px minmax(0,1fr);gap:16px;align-items:start;margin-top:8px}@media(min-width:900px){.boss{grid-template-columns:96px minmax(0,1fr)}.boss .host{width:96px;height:96px}}
.lanes{display:grid;gap:16px;grid-template-columns:minmax(0,1fr);margin-top:24px}@media(min-width:900px){.lanes{grid-template-columns:repeat(3,minmax(0,1fr))}}
.lane{padding:0;overflow:hidden}.lane h3{display:flex;align-items:center;gap:8px;padding:10px 16px;border-bottom:2.5px solid var(--line)}
.lane h3 .i{width:24px;height:24px}.lane .n{margin-left:auto;font-size:16px}
.l-keep h3{background:var(--buy-bg);color:var(--buy)}.l-watch h3{background:var(--gold-soft);color:var(--gold-text)}.l-retrain h3{background:var(--sell-bg);color:var(--sell)}
.lane h3 span{color:var(--ink)}
.figs{display:flex;flex-wrap:wrap;gap:10px 4px;padding:10px 8px}.figs p{margin:0 8px}
figure{margin:0;min-width:72px;max-width:9em;padding:0 4px;text-align:center}figure .mascot{display:block;margin:0 auto}
figcaption{font-size:14px;line-height:1.4;margin-top:4px}
.rank{padding:8px 16px}
.rk{display:grid;grid-template-columns:40px minmax(0,1fr) auto;grid-template-rows:auto auto;gap:4px 12px;align-items:center;padding:8px 0}
.rk+.rk{border-top:2px dashed var(--dash)}.rk .mascot{grid-row:span 2}.rk .rn{font-weight:600}.rk .rt{grid-column:2;grid-row:2}.rk .rr{grid-column:3;grid-row:2;justify-self:end}
.rk .bar{height:16px;border:2px solid var(--line);border-radius:4px;background:var(--gold);box-shadow:2px 2px 0 var(--shadow)}
.rk .n{text-align:right;font:600 18px/1.3 var(--disp);font-variant-numeric:tabular-nums}
@media(min-width:900px){.rk{grid-template-columns:40px 14em minmax(0,1fr) 3em 8.5em;grid-template-rows:auto}.rk .mascot,.rk .rt,.rk .rr{grid-row:auto;grid-column:auto}}
.mteams{display:grid;gap:20px;grid-template-columns:minmax(0,1fr)}
.mteam .th{grid-template-columns:64px minmax(0,1fr);min-height:64px}
.hchips{display:flex;flex-wrap:wrap;gap:6px;margin:4px 0 0}
.mteam>.sub{margin:10px 0 0;font-size:15px}
.logic{background:var(--bg);border:2px dashed var(--dash);border-radius:16px;padding:6px 14px;margin:12px 0}
.mynote{display:flex;gap:10px;align-items:flex-start;background:var(--gold-soft);border-radius:16px;padding:10px 14px;margin:0 0 14px}
.mynote .i{width:24px;height:24px;margin-top:3px}.mynote p{margin:0;line-height:1.6}
.cols{display:grid;grid-template-columns:minmax(0,1fr);gap:16px 36px}@media(min-width:900px){.cols{grid-template-columns:repeat(2,minmax(0,1fr))}}
.cols h4{margin:0 0 6px;font:500 17px/1.4 var(--disp)}
.pt{display:grid;grid-template-columns:minmax(0,1fr) 80px 3.4em;gap:8px;align-items:center;font-size:14px;line-height:1.5;padding:3px 0}
.pt .tr{height:12px;background:var(--bg);border:2px solid var(--line);border-radius:999px;overflow:hidden}.pt .tr i{display:block;height:100%;background:var(--gold)}
.pt .n{text-align:right;font-variant-numeric:tabular-nums}
.kv2{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:6px 12px;font-size:14px;line-height:1.5}
.kv2>span{color:var(--mute)}.kv2 b{text-align:right;font-variant-numeric:tabular-nums}
.heat{border-collapse:collapse;font-size:14px;width:auto}
.heat th{font-weight:600;color:var(--mute);padding:4px 8px;text-align:right;white-space:nowrap;background:none;border:0}
.heat thead th{writing-mode:vertical-rl;transform:rotate(180deg);text-align:left;height:150px}
.heat td{width:44px;height:36px;text-align:center;font-variant-numeric:tabular-nums;border:1.5px solid var(--bg);padding:0}
.bubble{position:relative;border-radius:20px}
.bubble::before{content:"";position:absolute;left:-14px;top:18px;border:10px solid transparent;border-right:14px solid var(--line);border-left:0}
.bubble::after{content:"";position:absolute;left:-9px;top:21px;border:7px solid transparent;border-right:10px solid var(--card);border-left:0}
.bubble h3{margin-bottom:6px}
.method ul{margin:0;padding-left:20px}.method li{margin:6px 0}
"""


def build(review, notes, corr, title="รายงานหัวหน้าทีม: ตรวจ 10 ทีมเทรดทอง"):
    rows = []
    for r in review["teams"]:
        n = notes["teams"][r["key"]]
        rows.append({**r, "verdict": n["verdict"], "note": n["note"],
                     # trusted SVG made here; neutral "waiting" face (this review is not a live position)
                     "m40": mascot(r["key"], "wait", r["name"], 40, cls="still"), "m64": mascot(r["key"], "wait", r["name"], 64)})
    rows.sort(key=lambda r: (ORDER[r["verdict"]], -r["score"]))
    ic = {"keep": icon("i-keep"), "watch": icon("i-watch"), "retrain": icon("i-retrain"), "idea": icon("i-idea"),
          "chart": icon("i-chart"), "trade": icon("i-trade")}
    payload = {"made": review["made"], "summary": notes["summary"], "rows": rows, "corr": corr, "ic": ic}
    data = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    I = icon
    body = f"""
<header class="hero"><div class="w">
 <span class="sim">{I("i-warn")}บัญชีจำลอง · ไม่ใช่เงินจริง</span>
 <h1 id="h"></h1>
 <p class="sub" id="made"></p>
</div></header>
<main class="w">
<section><div class="boss">{host("buy", 64, "ทองน้อย ผู้ช่วยหัวหน้า")}<div class="card bubble"><h3>หัวหน้าสรุป</h3><ul class="sum" id="sum"></ul></div></div>
<div class="lanes" id="groups"></div></section>

<section><div class="sechead">{I("i-trophy")}<h2>คะแนนความยั่งยืน</h2></div>
<p class="lead">เต็ม 100 จาก 7 ข้อทดสอบ (ดูวิธีตรวจท้ายหน้า) ป้ายด้านขวาคือระดับความเสี่ยง</p>
<div class="card rank" id="rank"></div></section>

<section><div class="sechead">{I("i-watch")}<h2>ผลตรวจรายทีม</h2></div>
<div class="mteams" id="teams"></div></section>

<section><div class="sechead">{I("i-team")}<h2>ทีมไหนขยับไปด้วยกัน</h2></div>
<p class="lead">ความสัมพันธ์ของกำไรรายสัปดาห์ระหว่างทีม 1.0 คือขึ้นลงพร้อมกันทุกครั้ง 0 คือไม่เกี่ยวกัน ยิ่งสีฟ้าเข้ม ยิ่งเหมือนเป็นทีมเดียวกัน กระจายความเสี่ยงไม่ได้</p>
<div class="card tbl" style="padding:12px"><table class="heat" id="heat"></table></div></section>

<section><div class="sechead">{I("i-book")}<h2>วิธีตรวจ</h2></div>
<div class="card note method">{I("i-warn")}<ul>
<li><b>ทนต่อการปรับค่า:</b> ลองสูตรข้างเคียง 30 แบบ ปรับทุกค่าขึ้นลงไม่เกิน 20% สูตรที่ดีจริงยังกำไรแม้ค่าไม่ตรงเป๊ะ สูตรที่บังเอิญจะพัง</li>
<li><b>ทองร่วงหนัก:</b> ผลของทีมในช่วงที่ทองลงแรงที่สุดในรอบ 2 ปี</li>
<li><b>ปีแรก/ปีหลัง และสัปดาห์ทองขึ้น/ลง:</b> ดูว่ากำไรสม่ำเสมอ หรือได้จากช่วงเดียว</li>
<li><b>โอกาสเงินหมด (Monte Carlo):</b> สุ่มเรียงไม้จริงของทีมใหม่ 2,000 รอบ รอบละ 1 ปี เริ่มจาก 1,000 USD และคิดขนาดไม้ตามกฎของทีม (0.01–0.05 lot) นับว่ากี่รอบที่เงินไม่พอวาง margin 0.01 lot</li>
<li>ทั้งหมดใช้ข้อมูลช่วงสอบ 2 ปีที่ทีมไม่เคยเห็นตอนเรียน · เป็นการเทรดกระดาษ ผลในอดีตไม่รับประกันอนาคต</li>
</ul></div></section>
</main>
{toon_style.footer("บัญชีจำลอง ไม่ได้ส่งคำสั่งไปโบรกเกอร์ใดๆ ไม่ใช่คำแนะนำการลงทุน", "manager.html")}"""
    desc = ("รายงานของหัวหน้าทีมที่ตรวจ 10 ทีมเทรดทองคำอัตโนมัติ สไตล์การ์ตูน อธิบายโลจิกการเทรดของแต่ละทีม ให้คะแนนความยั่งยืน "
            "และวัดความเสี่ยง เช่น ขาดทุนสูงสุด ผลช่วงทองร่วงหนัก และโอกาสเงินหมดจากการจำลอง Monte Carlo "
            "พร้อมคำตัดสินว่าทีมไหนคงไว้ เฝ้าดู หรือส่งไปเรียนใหม่")
    return toon_style.page(title, desc, body, CSS, SCRIPT.replace("__DATA__", data), "manager.html")


SCRIPT = r"""<script>
{
const D = __DATA__;
const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const pct = (v, d = 0) => { if (v == null) return "–"; const a = Math.abs(v * 100).toFixed(d); return (+a === 0 ? "" : v >= 0 ? "+" : "−") + a + "%"; };
const cls = v => v > 0 ? "up" : v < 0 ? "dn" : "flat";
const IC = D.ic;
const VC = {"คงไว้": "keep", "เฝ้าดู": "watch", "ส่งไปเรียนใหม่": "retrain"};
const RC = {"ต่ำ": "keep", "กลาง": "watch", "สูง": "retrain", "สูงมาก": "retrain"};
const chip = (t, v, ic = true) => `<span class="vchip v-${v}">${ic ? IC[v] : ""}${esc(t)}</span>`;
const R = D.rows;
const by = v => R.filter(r => r.verdict === v);

$("h").textContent = `หัวหน้าตรวจแล้ว: ${by("คงไว้").length} ทีมผ่าน ${by("เฝ้าดู").length} ทีมต้องเฝ้าดู และ ${by("ส่งไปเรียนใหม่").length} ทีมต้องกลับไปเรียนใหม่`;
$("made").textContent = `ตรวจเมื่อ ${D.made} (เวลาไทย) · ทองคำ XAUUSD · ทุนทีมละ 1,000 USD · ไม้ 0.01–0.05 lot · ข้อมูลช่วงสอบ 2 ปี`;
$("sum").innerHTML = D.summary.map(s => `<li>${esc(s)}</li>`).join("");
$("groups").innerHTML = ["คงไว้", "เฝ้าดู", "ส่งไปเรียนใหม่"].map(v => `<div class="card lane l-${VC[v]}"><h3>${IC[VC[v]]}${esc(v)} <span class="n">${by(v).length} ทีม</span></h3>
  <div class="figs">${by(v).map(r => `<figure>${r.m40}<figcaption>${esc(r.name)}</figcaption></figure>`).join("") || "<p>ไม่มี</p>"}</div></div>`).join("");

$("rank").innerHTML = [...R].sort((a, b) => b.score - a.score).map(r => `<div class="rk">${r.m40}<span class="rn">${esc(r.name)}</span><div class="rt"><div class="bar" style="width:${r.score}%"></div></div><span class="n">${r.score}</span><span class="rr">${chip("เสี่ยง" + r.risk, RC[r.risk], false)}</span></div>`).join("");

$("teams").innerHTML = R.map(r => {
  const mc = r.mc, L = r.logic;
  const parts = Object.entries(r.parts);
  const max = {"ทนต่อการปรับค่า": 25, "ผลงานรอดตอนทองร่วงหนัก": 20, "กำไรทั้งปีแรกและปีหลัง": 10, "ไม่พึ่งแค่ทองขาขึ้น": 10, "จำนวนไม้พอเชื่อถือ": 10, "กำไรรวม 2 ปี": 10, "สูตรข้างเคียงก็กำไร": 15};
  return `<article class="card mteam"><div class="th">${r.m64}<div><h3>${esc(r.name)}</h3><p class="hchips">${chip(r.verdict, VC[r.verdict])}${chip("ความเสี่ยง" + r.risk, RC[r.risk], false)}</p></div></div>
  <p class="sub">คะแนน ${r.score}/100 · ผล 2 ปี <b class="${cls(r.result)}">${pct(r.result)}</b></p>
  <ul class="roles logic"><li>${IC.idea}<span><b>โลจิก:</b> ${esc(L.rule)}</span></li><li>${IC.chart}<span><b>ทิศทาง · กราฟ:</b> ${esc(L.side)} · ${esc(L.tf)}</span></li><li>${IC.trade}<span><b>การบริหารเงิน:</b> ${esc(L.money)}</span></li></ul>
  <div class="mynote">${IC.watch}<p><b>ความเห็นหัวหน้า:</b> ${esc(r.note)}</p></div>
  <div class="cols">
   <div><h4>ความยั่งยืน</h4>${parts.map(([k, v]) => `<div class="pt"><span>${esc(k)}</span><span class="tr"><i style="width:${v / max[k] * 100}%"></i></span><span class="n">${v}/${max[k]}</span></div>`).join("")}
    <div class="kv2" style="margin-top:10px"><span>สูตรข้างเคียง 30 แบบ: กำไรกี่แบบ</span><b>${Math.round(r.near_pos * 30)}/30</b>
    <span>ผลของสูตรข้างเคียง ต่ำสุด–สูงสุด</span><b>${pct(r.near_min)} ถึง ${pct(r.near_max)}</b>
    <span>ปีแรก / ปีหลัง</span><b><span class="${cls(r.h1)}">${pct(r.h1)}</span> / <span class="${cls(r.h2)}">${pct(r.h2)}</span></b>
    <span>เฉลี่ยสัปดาห์ทองขึ้น / ทองลง</span><b><span class="${cls(r.up_avg)}">${pct(r.up_avg, 1)}</span> / <span class="${cls(r.dn_avg)}">${pct(r.dn_avg, 1)}</span></b></div></div>
   <div><h4>ความเสี่ยง</h4><div class="kv2">
    <span>ช่วงทองร่วงหนัก (${r.fall_from} ถึง ${r.fall_to}, ทอง ${pct(r.gold_fall)})</span><b class="${cls(r.stress)}">${pct(r.stress)}</b>
    <span>3 เดือนล่าสุด</span><b class="${cls(r.last13)}">${pct(r.last13)}</b>
    <span>ขาดทุนสูงสุดจากจุดสูงสุด</span><b>${pct(-r.max_dd)}</b>
    <span>สัปดาห์ที่แย่ที่สุด</span><b class="dn">${pct(r.worst_week)}</b>
    <span>แพ้ติดกันนานสุด</span><b>${r.loss_streak} ไม้</b>
    <span>จำนวนไม้ · อัตราชนะ</span><b>${r.trades} · ${Math.round(r.winrate * 100)}%</b>
    <span>กำไรเฉลี่ย / ขาดทุนเฉลี่ยต่อไม้</span><b><span class="up">${pct(r.avg_win, 1)}</span> / <span class="dn">${pct(r.avg_loss, 1)}</span></b>
    <span>เวลาที่ถือไม้ · ไม้ใหญ่สุด</span><b>${Math.round(r.in_market * 100)}% · ${r.max_lots.toFixed(2)} lot</b>
    <span>โดนโบรกบังคับปิด (stop-out)</span><b>${r.stopouts} ครั้ง</b>
    <span>จำลอง 1 ปี: โอกาสเงินหมด</span><b>${mc.p_bust == null ? "–" : (mc.p_bust * 100).toFixed(1) + "%"}</b>
    <span>จำลอง 1 ปี: โอกาสเงินหายครึ่งหนึ่ง</span><b>${mc.p_half == null ? "–" : (mc.p_half * 100).toFixed(1) + "%"}</b>
    <span>จำลอง 1 ปี: ผลกลาง / กรณีแย่ (5%)</span><b><span class="${cls(mc.median)}">${pct(mc.median)}</span> / <span class="${cls(mc.p5)}">${mc.p5 <= -0.96 ? "เงินหมด" : pct(mc.p5)}</span></b>
   </div></div></div></article>`;
}).join("");

const N = D.corr.names;
$("heat").innerHTML = `<thead><tr><th></th>${N.map(n => `<th>${esc(n)}</th>`).join("")}</tr></thead><tbody>` +
  N.map(a => `<tr><th>${esc(a)}</th>${N.map(b => { const v = D.corr.corr[a][b];
    const bg = v > 0 ? `color-mix(in srgb, var(--wait) ${Math.round(v * 85)}%, var(--card))` : "var(--card)";
    return `<td style="background:${bg};color:${v > 0.55 ? "var(--bg)" : "inherit"}">${a === b ? "" : v.toFixed(1)}</td>`; }).join("")}</tr>`).join("") + "</tbody>";
}
</script>
"""
