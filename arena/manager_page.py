"""The manager's review page: logic, sustainability and risk of every team."""
import json

ORDER = {"คงไว้": 0, "เฝ้าดู": 1, "ส่งไปเรียนใหม่": 2}


def build(review, notes, corr, title="รายงานหัวหน้าทีม: ตรวจ 10 ทีมเทรดทอง"):
    rows = []
    for r in review["teams"]:
        n = notes["teams"][r["key"]]
        rows.append({**r, "verdict": n["verdict"], "note": n["note"]})
    rows.sort(key=lambda r: (ORDER[r["verdict"]], -r["score"]))
    payload = {"made": review["made"], "summary": notes["summary"], "rows": rows, "corr": corr}
    data = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    return TEMPLATE.replace("__DATA__", data).replace("__TITLE__", title)


TEMPLATE = r"""<!DOCTYPE html>
<html lang="th"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__</title>
<meta name="claude:search" content="รายงานของหัวหน้าทีมที่ตรวจ 10 ทีมเทรดทองคำอัตโนมัติ อธิบายโลจิกการเทรดของแต่ละทีม ให้คะแนนความยั่งยืน และวัดความเสี่ยง เช่น ขาดทุนสูงสุด ผลช่วงทองร่วงหนัก และโอกาสเงินหมดจากการจำลอง Monte Carlo พร้อมคำตัดสินว่าทีมไหนคงไว้ เฝ้าดู หรือส่งไปเรียนใหม่">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Spectral:wght@500;600&family=Inter:wght@400;500;600&family=Noto+Sans+Thai:wght@400;500;600&family=Noto+Serif+Thai:wght@500;600&display=swap" rel="stylesheet">
<style>
:root{color-scheme:light dark;--bg:light-dark(#ffffff,#0d0e18);--ink:light-dark(#14110f,#ecebf2);--mute:light-dark(#5f6370,#9ea1b3);
--rule:light-dark(#e3e4ea,#262838);--acc:light-dark(#1d2bd8,#8f99ff);--pos:light-dark(#257de0,#338ced);--neg:light-dark(#ec4647,#eb6263);
--band:light-dark(#f4f5fb,#141626);--zero:light-dark(#efefef,#383838);
--keep:light-dark(#0a7d1c,#0aac23);--watch:light-dark(#9a6a00,#fbb315);--redo:light-dark(#c42f30,#eb6263)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 Inter,"Noto Sans Thai",system-ui,sans-serif;overflow-x:clip}
main{max-width:1240px;margin:0 auto;padding:40px 20px 80px}
h1{font:600 clamp(30px,4.6vw,50px)/1.12 Spectral,"Noto Serif Thai",serif;margin:0 0 16px;max-width:24ch}
h2{font:600 26px/1.2 Spectral,"Noto Serif Thai",serif;margin:56px 0 6px}
h3{font:600 21px/1.3 Spectral,"Noto Serif Thai",serif;margin:0}
.note{color:var(--mute);font-size:14px;max-width:72ch}
.sum{max-width:880px;padding:0;margin:0;list-style:none;border-top:2px solid var(--ink)}
.sum li{padding:12px 0;border-bottom:1px solid var(--rule);font-size:17px}
.groups{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,260px),1fr));gap:0 28px;margin-top:28px}
.grp{border-top:4px solid var(--c);padding-top:10px}
.grp b{font:600 34px/1.1 Spectral,serif;color:var(--c)}.grp span{display:block;color:var(--mute);font-size:14px}
.grp p{margin:6px 0 0;font-size:15px}
.chip{display:inline-block;padding:2px 10px;border-radius:99px;font-size:13px;font-weight:600;border:1.5px solid var(--c);color:var(--c);white-space:nowrap}
.rank{margin-top:16px}
.rk{display:grid;grid-template-columns:minmax(0,12em) minmax(0,1fr) 3em 7.5em;gap:12px;align-items:center;padding:7px 0;border-bottom:1px solid var(--rule)}
.rk .bar{height:12px;border-radius:3px;background:var(--acc)}
.rk .n{text-align:right;font-weight:600;font-variant-numeric:tabular-nums}
.team{border-top:2px solid var(--ink);padding:22px 0 8px;margin-top:30px}
.head{display:flex;flex-wrap:wrap;gap:8px 14px;align-items:baseline}
.logic{background:var(--band);padding:14px 18px;margin:14px 0;font-size:15px}
.logic div{display:grid;grid-template-columns:8.5em minmax(0,1fr);gap:10px;padding:2px 0}
.logic span:first-child{color:var(--mute)}
.mynote{font-size:16px;max-width:80ch;margin:0 0 14px}
.cols{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,330px),1fr));gap:12px 36px}
.cols h4{margin:0 0 6px;font-size:14px;color:var(--mute);font-weight:500}
.pt{display:grid;grid-template-columns:minmax(0,1fr) 90px 3.2em;gap:8px;align-items:center;font-size:14px;padding:2px 0}
.pt .tr{height:8px;background:var(--zero);border-radius:2px;overflow:hidden}.pt .tr i{display:block;height:100%;background:var(--acc)}
.pt .n{text-align:right;font-variant-numeric:tabular-nums}
.kv{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:4px 12px;font-size:14px}
.kv b{text-align:right;font-variant-numeric:tabular-nums}
.up{color:var(--pos)}.down{color:var(--neg)}
.scroll{overflow-x:auto}
.heat{border-collapse:collapse;font-size:12px;margin-top:12px}
.heat th{font-weight:500;color:var(--mute);padding:4px 6px;text-align:right;white-space:nowrap}
.heat thead th{writing-mode:vertical-rl;transform:rotate(180deg);text-align:left;height:150px}
.heat td{width:42px;height:32px;text-align:center;font-variant-numeric:tabular-nums}
.method{background:var(--band);padding:20px 24px;max-width:900px}.method li{margin:6px 0}
@media(max-width:600px){.rk{grid-template-columns:minmax(0,8em) minmax(0,1fr) 2.5em 6.5em}}
</style></head><body>
<main>
<h1 id="h"></h1>
<p class="note" id="made"></p>
<ul class="sum" id="sum"></ul>
<div class="groups" id="groups"></div>

<h2>คะแนนความยั่งยืน</h2>
<p class="note">เต็ม 100 จาก 7 ข้อทดสอบ (ดูวิธีตรวจท้ายหน้า) ป้ายด้านขวาคือระดับความเสี่ยง</p>
<div class="rank" id="rank"></div>

<h2>ผลตรวจรายทีม</h2>
<div id="teams"></div>

<h2>ทีมไหนขยับไปด้วยกัน</h2>
<p class="note">ความสัมพันธ์ของกำไรรายสัปดาห์ระหว่างทีม 1.0 คือขึ้นลงพร้อมกันทุกครั้ง 0 คือไม่เกี่ยวกัน ยิ่งน้ำเงินเข้ม ยิ่งเหมือนเป็นทีมเดียวกัน กระจายความเสี่ยงไม่ได้</p>
<div class="scroll"><table class="heat" id="heat"></table></div>

<h2>วิธีตรวจ</h2>
<div class="method"><ul>
<li><b>ทนต่อการปรับค่า:</b> ลองสูตรข้างเคียง 30 แบบ ปรับทุกค่าขึ้นลงไม่เกิน 20% สูตรที่ดีจริงยังกำไรแม้ค่าไม่ตรงเป๊ะ สูตรที่บังเอิญจะพัง</li>
<li><b>ทองร่วงหนัก:</b> ผลของทีมในช่วงที่ทองลงแรงที่สุดในรอบ 2 ปี</li>
<li><b>ปีแรก/ปีหลัง และสัปดาห์ทองขึ้น/ลง:</b> ดูว่ากำไรสม่ำเสมอ หรือได้จากช่วงเดียว</li>
<li><b>โอกาสเงินหมด (Monte Carlo):</b> สุ่มเรียงไม้จริงของทีมใหม่ 2,000 รอบ รอบละ 1 ปี เริ่มจาก 1,000 USD และคิดขนาดไม้ตามกฎของทีม (0.01–0.05 lot) นับว่ากี่รอบที่เงินไม่พอวาง margin 0.01 lot</li>
<li>ทั้งหมดใช้ข้อมูลช่วงสอบ 2 ปีที่ทีมไม่เคยเห็นตอนเรียน · เป็นการเทรดกระดาษ ผลในอดีตไม่รับประกันอนาคต</li>
</ul></div>
</main>
<script>
{
const D = __DATA__;
const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const pct = (v, d = 0) => { if (v == null) return "–"; const a = Math.abs(v * 100).toFixed(d); return (+a === 0 ? "" : v >= 0 ? "+" : "−") + a + "%"; };
const cls = v => v > 0 ? "up" : v < 0 ? "down" : "";
const VC = {"คงไว้": "--keep", "เฝ้าดู": "--watch", "ส่งไปเรียนใหม่": "--redo"};
const RC = {"ต่ำ": "--keep", "กลาง": "--watch", "สูง": "--redo", "สูงมาก": "--redo"};
const chip = (t, v) => `<span class="chip" style="--c:var(${v})">${esc(t)}</span>`;
const R = D.rows;
const by = v => R.filter(r => r.verdict === v);

$("h").textContent = `หัวหน้าตรวจแล้ว: ${by("คงไว้").length} ทีมผ่าน ${by("เฝ้าดู").length} ทีมต้องเฝ้าดู และ ${by("ส่งไปเรียนใหม่").length} ทีมต้องกลับไปเรียนใหม่`;
$("made").textContent = `ตรวจเมื่อ ${D.made} (เวลาไทย) · ทองคำ XAUUSD · ทุนทีมละ 1,000 USD · ไม้ 0.01–0.05 lot · ข้อมูลช่วงสอบ 2 ปี`;
$("sum").innerHTML = D.summary.map(s => `<li>${esc(s)}</li>`).join("");
$("groups").innerHTML = ["คงไว้", "เฝ้าดู", "ส่งไปเรียนใหม่"].map(v => `<div class="grp" style="--c:var(${VC[v]})"><b>${by(v).length}</b><span>${v}</span><p>${by(v).map(r => esc(r.name)).join(" · ")}</p></div>`).join("");

$("rank").innerHTML = [...R].sort((a, b) => b.score - a.score).map(r => `<div class="rk"><span>${esc(r.name)}</span><div><div class="bar" style="width:${r.score}%"></div></div><span class="n">${r.score}</span><span>${chip("เสี่ยง" + r.risk, RC[r.risk])}</span></div>`).join("");

$("teams").innerHTML = R.map(r => {
  const mc = r.mc, L = r.logic;
  const parts = Object.entries(r.parts);
  const max = {"ทนต่อการปรับค่า": 25, "ผลงานรอดตอนทองร่วงหนัก": 20, "กำไรทั้งปีแรกและปีหลัง": 10, "ไม่พึ่งแค่ทองขาขึ้น": 10, "จำนวนไม้พอเชื่อถือ": 10, "กำไรรวม 2 ปี": 10, "สูตรข้างเคียงก็กำไร": 15};
  return `<section class="team"><div class="head"><h3>${esc(r.name)}</h3>${chip(r.verdict, VC[r.verdict])}${chip("ความเสี่ยง" + r.risk, RC[r.risk])}<span class="note">คะแนน ${r.score}/100 · ผล 2 ปี <b class="${cls(r.result)}">${pct(r.result)}</b></span></div>
  <div class="logic"><div><span>โลจิก</span><span>${esc(L.rule)}</span></div><div><span>ทิศทาง · กราฟ</span><span>${esc(L.side)} · ${esc(L.tf)}</span></div><div><span>การบริหารเงิน</span><span>${esc(L.money)}</span></div></div>
  <p class="mynote"><b>ความเห็นหัวหน้า:</b> ${esc(r.note)}</p>
  <div class="cols">
   <div><h4>ความยั่งยืน</h4>${parts.map(([k, v]) => `<div class="pt"><span>${k}</span><span class="tr"><i style="width:${v / max[k] * 100}%"></i></span><span class="n">${v}/${max[k]}</span></div>`).join("")}
    <div class="kv" style="margin-top:10px"><span>สูตรข้างเคียง 30 แบบ: กำไรกี่แบบ</span><b>${Math.round(r.near_pos * 30)}/30</b>
    <span>ผลของสูตรข้างเคียง ต่ำสุด–สูงสุด</span><b>${pct(r.near_min)} ถึง ${pct(r.near_max)}</b>
    <span>ปีแรก / ปีหลัง</span><b><span class="${cls(r.h1)}">${pct(r.h1)}</span> / <span class="${cls(r.h2)}">${pct(r.h2)}</span></b>
    <span>เฉลี่ยสัปดาห์ทองขึ้น / ทองลง</span><b><span class="${cls(r.up_avg)}">${pct(r.up_avg, 1)}</span> / <span class="${cls(r.dn_avg)}">${pct(r.dn_avg, 1)}</span></b></div></div>
   <div><h4>ความเสี่ยง</h4><div class="kv">
    <span>ช่วงทองร่วงหนัก (${r.fall_from} ถึง ${r.fall_to}, ทอง ${pct(r.gold_fall)})</span><b class="${cls(r.stress)}">${pct(r.stress)}</b>
    <span>3 เดือนล่าสุด</span><b class="${cls(r.last13)}">${pct(r.last13)}</b>
    <span>ขาดทุนสูงสุดจากจุดสูงสุด</span><b>${pct(-r.max_dd)}</b>
    <span>สัปดาห์ที่แย่ที่สุด</span><b class="down">${pct(r.worst_week)}</b>
    <span>แพ้ติดกันนานสุด</span><b>${r.loss_streak} ไม้</b>
    <span>จำนวนไม้ · อัตราชนะ</span><b>${r.trades} · ${Math.round(r.winrate * 100)}%</b>
    <span>กำไรเฉลี่ย / ขาดทุนเฉลี่ยต่อไม้</span><b><span class="up">${pct(r.avg_win, 1)}</span> / <span class="down">${pct(r.avg_loss, 1)}</span></b>
    <span>เวลาที่ถือไม้ · ไม้ใหญ่สุด</span><b>${Math.round(r.in_market * 100)}% · ${r.max_lots.toFixed(2)} lot</b>
    <span>โดนโบรกบังคับปิด (stop-out)</span><b>${r.stopouts} ครั้ง</b>
    <span>จำลอง 1 ปี: โอกาสเงินหมด</span><b>${mc.p_bust == null ? "–" : (mc.p_bust * 100).toFixed(1) + "%"}</b>
    <span>จำลอง 1 ปี: โอกาสเงินหายครึ่งหนึ่ง</span><b>${mc.p_half == null ? "–" : (mc.p_half * 100).toFixed(1) + "%"}</b>
    <span>จำลอง 1 ปี: ผลกลาง / กรณีแย่ (5%)</span><b><span class="${cls(mc.median)}">${pct(mc.median)}</span> / <span class="${cls(mc.p5)}">${mc.p5 <= -0.96 ? "เงินหมด" : pct(mc.p5)}</span></b>
   </div></div></div></section>`;
}).join("");

const N = D.corr.names;
$("heat").innerHTML = `<thead><tr><th></th>${N.map(n => `<th>${esc(n)}</th>`).join("")}</tr></thead><tbody>` +
  N.map(a => `<tr><th>${esc(a)}</th>${N.map(b => { const v = D.corr.corr[a][b];
    const bg = v > 0 ? `color-mix(in srgb, var(--pos) ${Math.round(v * 85)}%, var(--zero))` : "var(--zero)";
    return `<td style="background:${bg};color:${v > 0.55 ? "#fff" : "inherit"}">${a === b ? "" : v.toFixed(1)}</td>`; }).join("")}</tr>`).join("") + "</tbody>";
}
</script></body></html>
"""
