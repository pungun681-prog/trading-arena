"""One-page summary (docs/summary.html): arena status now, rules, schedule, what the manager thinks
of each team, the backtest, and the methods learned from GitHub. Self-contained snapshot."""
import html
import json
import os
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BKK = timezone(timedelta(hours=7))
TH_DAY = ["จ.", "อ.", "พ.", "พฤ.", "ศ.", "ส.", "อา."]
TH_MON = ["ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.", "พ.ค.", "มิ.ย.", "ก.ค.", "ส.ค.", "ก.ย.", "ต.ค.", "พ.ย.", "ธ.ค."]


def _j(name):
    with open(os.path.join(HERE, name), encoding="utf-8") as fh:
        return json.load(fh)


def e(x):
    return html.escape(str(x))


def when(ms, day=True):
    d = datetime.fromtimestamp(ms / 1000, BKK)
    s = f"{d.day} {TH_MON[d.month - 1]} {d:%H:%M}"
    return f"{TH_DAY[d.weekday()]} {s}" if day else s


def pct(x, d=0):
    return f"{x * 100:+,.{d}f}%"


def tone(x):
    return "up" if x > 0 else "dn" if x < 0 else ""


def bars(rows, scale):
    """rows: (label, sub, value, text). One HTML row per item with a % width bar."""
    out = []
    for lab, sub, v, txt in rows:
        w = max(1.5, min(100, abs(v) / scale * 100))
        out.append(f'<div class="bar"><div class="bl"><b>{e(lab)}</b><small>{e(sub)}</small></div>'
                   f'<div class="bt"><i class="{tone(v)}" style="width:{w:.1f}%"></i></div>'
                   f'<span class="bv {tone(v)}">{e(txt)}</span></div>')
    return "".join(out)


def build():
    live = _j("docs/live.json")
    study = _j("state/study.json")
    mg = {t["key"]: t for t in _j("state/manager.json")["teams"]}
    notes = _j("state/manager_notes.json")
    gh = _j("state/github_study.json")["results"]
    gold = live["gold"]
    teams = live["teams"]
    alive = [t for t in teams if t["alive"]]
    open_ = [t for t in alive if t["pos"]]
    total = sum(t["equity"] for t in alive)
    start_total = live["capital"] * len(teams)
    trades = sorted([dict(x, team=t["id"]) for t in teams for x in t["trades"]], key=lambda x: -x.get("close", 0))
    key_by_name = {s["name"]: s["key"] for s in study["teams"]}

    n_tr = sum(t["n_trades"] for t in teams)
    if not open_ and not n_tr:
        head = "ตลาดทองเปิดแล้ว ทุกทีมยังรอจังหวะ ยังไม่มีใครออกไม้"
    else:
        head = f"ถือไม้อยู่ {len(open_)} ทีม · เงินรวม {pct(total / start_total - 1, 1)} จากทุนตั้งต้น"

    # team table
    rows = []
    for t in teams:
        k = key_by_name.get(t["name"])
        m, n = mg.get(k, {}), notes["teams"].get(k, {})
        if not t["alive"]:
            state = f'<span class="tag dead">ตายแล้ว</span>'
        elif t["pos"]:
            p = t["pos"]
            side = "Buy" if p["dir"] == 1 else "Sell"
            state = (f'<span class="tag {"up" if p["dir"] == 1 else "dn"}">{side} {p["lots"]:.2f} lot</span>'
                     f'<small>เข้า {p["entry"]:,.2f} · SL {p["sl"]:,.2f} · TP {p["tp"]:,.2f}</small>')
        else:
            state = '<span class="tag">ไม่มีไม้</span>'
        ret = t["equity"] / live["capital"] - 1
        rows.append(
            f'<tr><td><b>{e(t["id"])} {e(t["name"])}</b><small>{e(t["idea"])}</small></td>'
            f'<td>{e(t["tf"])} · {"Buy/Sell" if t["short"] else "Buy"}<small>เสี่ยง {t["risk"] * 100:.1f}%/ไม้</small></td>'
            f'<td class="num">{t["equity"]:,.2f}<small class="{tone(ret)}">{pct(ret, 1)}</small></td>'
            f'<td>{state}</td>'
            f'<td><span class="v v{e(n.get("verdict", ""))}">{e(n.get("verdict", "-"))}</span>'
            f'<small>ความเสี่ยง{e(m.get("risk", "-"))} · โอกาสเงินหมด {m.get("mc", {}).get("p_bust", 0) * 100:.0f}%</small></td></tr>')

    # backtest bars
    bt = sorted(study["teams"], key=lambda s: -s["test"]["return"])
    bh = bt[0]["test"]["buy_hold"]
    bt_rows = bars([(s["name"], f'ลดลงสูงสุด {s["test"]["max_dd"] * 100:.0f}%', s["test"]["return"],
                     pct(s["test"]["return"])) for s in bt], max(abs(s["test"]["return"]) for s in bt))

    gh_sorted = sorted(gh, key=lambda r: -r["test"]["return"])
    gh_rows = []
    for r in gh_sorted:
        ok = r["passed"]
        gh_rows.append(
            f'<tr><td><b>{e(r["name"])}</b><small><a href="{e(r["source"])}">{e(r["by"])}</a></small></td>'
            f'<td class="num {tone(r["test"]["return"])}">{pct(r["test"]["return"])}</td>'
            f'<td class="num">{r["test"]["max_dd"] * 100:.0f}%</td>'
            f'<td class="num {tone(r["down_return"])}">{pct(r["down_return"])}</td>'
            f'<td><span class="tag {"up" if ok else "dn"}">{"เข้าห้องสมุด" if ok else "ตกรอบ"}</span></td></tr>')

    recent = "".join(
        f'<li><b>{e(x["team"])}</b> {"Buy" if x.get("dir", 1) == 1 else "Sell"} {x.get("lots", 0):.2f} lot · '
        f'<span class="{tone(x.get("pnl", 0))}">{x.get("pnl", 0):+,.2f} USD</span> · {e(x.get("why", ""))} · {e(when(x["close"]))}</li>'
        for x in trades[:8]) or "<li>ยังไม่มีไม้ที่ปิดแล้ว ทีมจะออกไม้เมื่อสัญญาณของสูตรตัวเองครบ</li>"

    summary = "".join(f"<li>{e(s)}</li>" for s in notes["summary"])
    updated = when(live["updated"])

    return f"""<!DOCTYPE html>
<html lang="th"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>สรุปสนามแข่งเทรดทอง</title>
<meta name="claude:search" content="หน้าสรุปสนามแข่งทีมเทรดทองแบบจำลอง: สถานะของแต่ละทีมตอนนี้ เงิน กำไรขาดทุน ไม้ที่ถืออยู่ กติกา ตารางเวลา ความเห็นหัวหน้าทีม ผล backtest และวิธีที่เรียนจากโค้ดบน GitHub. หน้าเดียวอ่านง่าย พื้นขาว แถบสีทองด้านบน ตารางและแถบกราฟแนวนอน. คล้ายรายงานสรุปพอร์ตหรือ leaderboard.">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+Thai:wght@400;600;700&display=swap" rel="stylesheet">
<style>
:root{{color-scheme:light dark;--bg:light-dark(#fff,#14110a);--ink:light-dark(#17140c,#f3ecd9);--mute:light-dark(#6b6455,#aaa08a);
--gold:light-dark(#c8961e,#d9a93a);--band:light-dark(#1d1810,#0c0a06);--line:light-dark(#e8e1cf,#2e281b);--soft:light-dark(#faf5e8,#1d1910);
--up:light-dark(#127a3a,#4cc47a);--dn:light-dark(#b42318,#ff7a6b)}}
:root[data-theme=light]{{color-scheme:light}}:root[data-theme=dark]{{color-scheme:dark}}
*{{box-sizing:border-box;min-width:0}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 "IBM Plex Sans Thai",system-ui,sans-serif;overflow-x:clip}}
a{{color:inherit}}.scroll{{overflow-x:auto}}html{{scroll-padding-top:72px}}
.w{{max-width:1240px;margin:0 auto;padding:0 20px}}
header{{background:var(--band);color:#f6eed8;padding:28px 0 0}}
header .w{{display:grid;grid-template-columns:minmax(0,1.4fr) minmax(0,1fr);gap:28px;align-items:end}}
h1{{font-size:clamp(30px,5vw,48px);line-height:1.08;margin:6px 0 14px;font-weight:700}}
header p{{margin:0 0 6px;color:#cfc4a6}}
.px{{background:var(--gold);color:#1d1810;padding:22px 24px;border-radius:14px 14px 0 0}}
.px small{{display:block;font-size:14px}}.px b{{font-size:clamp(40px,6vw,58px);line-height:1;display:block;margin:4px 0}}
.kpi{{background:var(--gold);color:#1d1810}}
.kpi .w{{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:0}}
.kpi div{{padding:16px 0 18px;border-top:1px solid #0003}}.kpi div+div{{padding-left:18px;border-left:1px solid #0003}}
.kpi b{{font-size:clamp(22px,3vw,30px);display:block;line-height:1.1}}.kpi span{{font-size:14px}}
nav{{border-bottom:1px solid var(--line);background:var(--bg)}}
nav .w{{display:flex;gap:22px;overflow-x:auto;padding-top:12px;padding-bottom:12px;font-size:15px}}nav a{{flex:none;text-decoration:none;color:var(--mute)}}nav a:hover{{color:var(--ink)}}
@media(min-width:900px){{nav{{position:sticky;top:0;z-index:2}}}}
section{{padding:40px 0 8px}}h2{{font-size:clamp(22px,3vw,28px);line-height:1.2;margin:0 0 6px}}
.lead{{color:var(--mute);margin:0 0 20px;max-width:70ch}}
table{{width:100%;border-collapse:collapse}}th{{text-align:left;font-size:13px;color:var(--mute);font-weight:600;padding:8px 10px;border-bottom:2px solid var(--ink)}}
td{{padding:12px 10px;border-bottom:1px solid var(--line);vertical-align:top}}td small{{display:block;color:var(--mute);font-size:13px}}
.num{{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}}th.num{{text-align:right}}
.up{{color:var(--up)}}.dn{{color:var(--dn)}}
.tag{{display:inline-block;font-size:13px;padding:2px 10px;border-radius:99px;border:1px solid var(--line);white-space:nowrap}}
.tag.up{{background:color-mix(in srgb,var(--up) 14%,transparent);border-color:transparent}}.tag.dn{{background:color-mix(in srgb,var(--dn) 14%,transparent);border-color:transparent}}
.tag.dead{{background:var(--ink);color:var(--bg)}}
.v{{font-weight:700}}.vคงไว้{{color:var(--up)}}.vส่งไปเรียนใหม่{{color:var(--dn)}}.vเฝ้าดู{{color:var(--gold)}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:16px}}
.card{{background:var(--soft);border-radius:12px;padding:18px 20px}}.card h3{{margin:0 0 6px;font-size:17px}}.card p{{margin:0;color:var(--mute);font-size:15px}}
.steps{{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:0;border-top:2px solid var(--ink)}}
.steps div{{padding:14px 16px 14px 0}}.steps b{{display:block;font-size:20px;color:var(--gold)}}.steps span{{font-size:15px}}
.bar{{display:grid;grid-template-columns:minmax(0,13em) minmax(0,1fr) 5.5em;gap:12px;align-items:center;padding:7px 0;border-bottom:1px solid var(--line)}}
.bl small{{display:block;color:var(--mute);font-size:13px}}.bt{{height:14px;background:var(--soft);border-radius:4px;overflow:hidden}}
.bt i{{display:block;height:100%;background:var(--gold)}}.bt i.dn{{background:var(--dn)}}.bv{{text-align:right;font-weight:700;font-variant-numeric:tabular-nums}}
.ref{{left:0}}ul.l{{padding-left:20px;margin:0}}ul.l li{{margin:6px 0}}
.note{{border-left:4px solid var(--gold);padding:10px 16px;background:var(--soft);margin:16px 0;font-size:15px}}
footer{{margin-top:48px;background:var(--band);color:#cfc4a6;padding:28px 0;font-size:14px}}footer a{{color:#f6eed8}}
@media(max-width:760px){{header .w{{grid-template-columns:1fr}}.px{{border-radius:14px 14px 0 0}}.kpi .w{{grid-template-columns:repeat(2,minmax(0,1fr))}}
.kpi div:nth-child(3){{padding-left:0;border-left:0}}.bar{{grid-template-columns:minmax(0,1fr) 5em}}.bar .bt{{grid-column:1/-1;grid-row:2}}}}
@media(max-width:600px){{table{{font-size:14px}}.stack thead{{display:none}}.stack tr{{display:grid;padding-block:10px;border-bottom:1px solid var(--line)}}
.stack td{{display:flow-root;border:0;padding:3px 0;padding-inline-start:7em;text-align:start}}.stack td::before{{content:attr(data-l);float:inline-start;width:6.5em;margin-inline-start:-7em;color:var(--mute);font-size:13px}}.stack td:empty{{display:none}}}}
</style><script>new MutationObserver(()=>{{for(const c of document.querySelectorAll('.stack td:not([data-l])')){{let i=0,p=c;while(p=p.previousElementSibling)i+=p.colSpan;c.dataset.l=c.closest('table').rows[0].cells[i]?.textContent||''}}}}).observe(document,{{childList:true,subtree:true}})</script></head><body>

<header><div class="w">
 <div><p>สนามแข่ง {len(teams)} ทีมเทรดทอง · สัปดาห์ที่ {live["week"]} · ข้อมูล ณ {e(updated)} (เวลาไทย)</p>
 <h1>{e(head)}</h1>
 <p>เริ่มแข่ง {e(when(live["started"]))} · ทุนทีมละ {live["capital"]:,.0f} USD · ไม้สูงสุด {gold["max_lot"]} lot · บัญชีจำลอง ไม่ใช่เงินจริง</p></div>
 <div class="px"><small>ราคาทอง (PAXG แทน XAUUSD)</small><b>{gold["last_price"]:,.2f}</b><small>USD ต่อออนซ์ · ราคาแท่งล่าสุดที่ระบบเห็น</small></div>
</div></header>
<div class="kpi"><div class="w">
 <div><b>{len(alive)} <small style="font-size:16px">/ {len(teams) - len(alive)} ตาย</small></b><span>ทีมที่ยังอยู่</span></div>
 <div><b>{total:,.0f}</b><span>เงินรวม USD (ทุน {start_total:,.0f})</span></div>
 <div><b>{len(open_)}</b><span>ทีมที่ถือไม้อยู่</span></div>
 <div><b>{n_tr}</b><span>ไม้ที่ปิดแล้วทั้งสนาม</span></div>
</div></div>
<nav><div class="w"><a href="#teams">ทีมตอนนี้</a><a href="#rules">กติกา</a><a href="#schedule">ตารางเวลา</a><a href="#manager">หัวหน้าว่าไง</a><a href="#backtest">ผลย้อนหลัง</a><a href="#github">เรียนจาก GitHub</a><a href="#next">ต่อจากนี้</a></div></nav>

<main class="w">
<section id="teams"><h2>ทีมตอนนี้: ใครถือไม้ ใครรอ ได้เสียเท่าไหร่</h2>
<p class="lead">เงิน = เงินในบัญชีรวมกำไรขาดทุนลอยของไม้ที่ถืออยู่ คำตัดสินและโอกาสเงินหมดมาจากรีวิวของหัวหน้าก่อนเริ่มแข่ง</p>
<div><table class="stack"><thead><tr><th>ทีม</th><th>สไตล์</th><th class="num">เงิน (USD)</th><th>สถานะไม้</th><th>หัวหน้าว่า</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>
<h3 style="margin:28px 0 6px">ไม้ล่าสุดที่ปิดแล้ว</h3><ul class="l">{recent}</ul>
</section>

<section id="rules"><h2>กติกา: ใครเงินหมดก่อนคือตาย ใครกำไรแรงได้แตกทีม</h2>
<div class="grid">
 <div class="card"><h3>ทีมละ 3 คน</h3><p>นักวางกลยุทธ์หาจังหวะเข้า นักวิเคราะห์กรองสภาพตลาด เทรดเดอร์คุมขนาดไม้ SL และ TP</p></div>
 <div class="card"><h3>บัญชีแบบ forex</h3><p>ทุน {live["capital"]:,.0f} USD · 1 lot = 100 oz · ไม้ 0.01–{gold["max_lot"]} lot · สเปรด ${gold["spread"]:.2f} · เลเวอเรจ 1:{gold["leverage"]} · stop out 50%</p></div>
 <div class="card"><h3>ตาย</h3><p>เมื่อเงินไม่พอวางมาร์จินแม้ไม้เล็กสุด 0.01 lot ทีมนั้นจบ ไม่มีเติมเงิน</p></div>
 <div class="card"><h3>ขยายทีม</h3><p>สรุปทุกสัปดาห์ ทีมที่กำไร +50% แตกทีมใหม่ 1 ทีม · +100% แตก 2 ทีม ทีมลูกได้สูตรและสมุดบันทึกของแม่ไป</p></div>
</div></section>

<section id="schedule"><h2>ตารางเวลา: ระบบเดินเองทุกชั่วโมง เรียนทุกคืน สรุปทุกเสาร์</h2>
<div class="steps">
 <div><b>ทุกชั่วโมง</b><span>เช็คแท่งเทียนใหม่ ทุกทีมตัดสินใจเปิด/ปิดไม้</span></div>
 <div><b>{e(when(live["next_learn"]))}</b><span>เรียนรู้ประจำวันครั้งถัดไป: ลองปรับสูตร ลองวิธีจากห้องสมุด รับเฉพาะที่ทดสอบแล้วดีขึ้น</span></div>
 <div><b>{e(when(live["next_review"]))}</b><span>สรุปสัปดาห์ที่ {live["week"]}: นับกำไร แตกทีม ตัดทีมที่ตาย</span></div>
 <div><b>ทุกเสาร์</b><span>หัวหน้ารีวิว และหาวิธีใหม่จาก GitHub มาสอบ</span></div>
</div></section>

<section id="manager"><h2>หัวหน้าว่าไง: ทีมแข็งแรงที่สุดคือสภาโหวตกับเต่าทะเล</h2>
<ul class="l">{summary}</ul></section>

<section id="backtest"><h2>ผลย้อนหลัง 2 ปี: 8 จาก 10 ทีมชนะการถือทองเฉยๆ</h2>
<p class="lead">ทดสอบกับช่วงที่ทีมไม่เคยเห็นตอนเรียน ทุน 1,000 USD · ถือทองเฉยๆ ได้ {pct(bh)} ในช่วงเดียวกัน</p>
{bt_rows}
<div class="note">ช่วงนั้นทองเป็นขาขึ้นแรง ตัวเลขจึงสวยกว่าที่ควรคาดหวัง ตอนทองร่วง (ก.ย.–พ.ย. 2026) ทีมเทรนด์ชั้นนำขาดทุน 38–40% และไม้ 0.05 lot บนทุน 1,000 USD เท่ากับใช้เลเวอเรจจริงราว 20 เท่า</div>
</section>

<section id="github"><h2>เรียนจาก GitHub: 5 จาก 7 วิธีผ่านการสอบ</h2>
<p class="lead">อ่านโค้ดที่คนแชร์ไว้แบบอ่านอย่างเดียว ไม่รันโค้ดของใคร เขียนสูตรใหม่ในระบบเราแล้วสอบแบบเดียวกับทีมหลัก วิธีที่ผ่านเข้าห้องสมุด ทีมหยิบไปลองได้ในการเรียนรู้ประจำวัน</p>
<div><table class="stack"><thead><tr><th>วิธี / ที่มา</th><th class="num">สอบ 2 ปี</th><th class="num">ลดลงสูงสุด</th><th class="num">ตอนทองร่วง</th><th>ผล</th></tr></thead><tbody>{"".join(gh_rows)}</tbody></table></div>
<div class="note">ระบบความผันผวนเป็นวิธีเดียวที่ทำกำไรได้ตอนทองร่วง (+31%) ซึ่งเป็นจุดอ่อนของทีมชั้นนำตอนนี้ ข้าม repo ที่ดูเป็นมัลแวร์ (อ้างว่าเป็น "official" แต่ไม่มีโค้ดจริง)</div>
</section>

<section id="next"><h2>ต่อจากนี้: รอสร้าง repo ก็เปิดหน้าเว็บสดได้</h2>
<ul class="l">
 <li>ตอนนี้สนามเริ่มแล้วตั้งแต่ตลาดเปิด ({e(when(live["started"]))}) แต่ยังเดินจากเครื่องของ Claude เท่านั้น</li>
 <li>เมื่อสร้าง repo <b>trading-arena</b> บน GitHub (เลือก Public) ระบบจะเดินเองทุกชั่วโมง และมีหน้าเว็บสดที่ราคาทองกับกำไรลอยขยับทุก 5 วินาที</li>
 <li>หน้านี้เป็นภาพ ณ เวลาที่สร้าง ขอให้ Claude อัปเดตเมื่อไหร่ก็ได้</li>
</ul></section>
</main>
<footer><div class="w">รายงานอื่น: <a href="https://claude.ai/artifact/Bv947prPH5R3cAPrj3SRqP">ผล backtest เต็ม</a> · <a href="https://claude.ai/artifact/NcW2CMQ3MzypqENZw85g74">รายงานหัวหน้า</a> · <a href="https://claude.ai/artifact/P6eHhCRrZRVKNq75Ypwgip">ย้อนหลัง 3 เดือนพร้อมการเรียนรู้</a><br>
บัญชีจำลอง (paper trade) ไม่ได้ส่งคำสั่งไปโบรกเกอร์ใดๆ ไม่ใช่คำแนะนำการลงทุน</div></footer>
</body></html>"""


def write(path=os.path.join(HERE, "docs", "summary.html")):
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(build())
    return path


if __name__ == "__main__":
    print(write())
