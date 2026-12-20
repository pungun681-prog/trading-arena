#!/usr/bin/env python3
"""สนามแข่งทีมเทรดอัตโนมัติ (paper trading)

  python run.py study                ให้ 10 ทีมไปเรียน (backtest) แล้วสอบกับข้อมูลที่ไม่เคยเห็น → docs/backtest.html
  python run.py init [--start ISO]   ตั้ง 10 ทีมจากผลการเรียน แล้วเริ่ม forward test (ตอนนี้ หรือเวลาที่กำหนด เช่น 2026-12-20T22:00:00Z)
  python run.py tick                 อัปเดตทุกทีมถึงแท่งเทียนล่าสุด (สรุปผลรายสัปดาห์ให้อัตโนมัติ)
  python run.py replay --months 6    จำลองการแข่งย้อนหลัง เพื่อดูว่ากติกาให้ผลแบบไหน
  python run.py report               พิมพ์สรุปในเทอร์มินัล

เพิ่ม --offline เพื่อใช้ข้อมูลราคาจำลอง (ใช้ทดสอบโค้ดตอนไม่มีอินเทอร์เน็ต)
"""
import argparse
import json
import os
import sys

from arena import dashboard, engine, live, report as study_report

HERE = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(HERE, "state", "arena.json")
CONFIG = os.path.join(HERE, "config.json")
DOCS = os.path.join(HERE, "docs", "arena.html")       # full static dashboard
LIVE = os.path.join(HERE, "docs", "live.json")        # data for the live page docs/index.html
STUDY = os.path.join(HERE, "state", "study.json")


def study_genomes():
    if not os.path.exists(STUDY):
        return None
    with open(STUDY, encoding="utf-8") as fh:
        return [t["genome"] for t in json.load(fh)["teams"]]


def load_config():
    if os.path.exists(CONFIG):
        with open(CONFIG, encoding="utf-8") as fh:
            return json.load(fh)
    return {}


def write_dashboard(st, path=DOCS, live_path=LIVE):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(dashboard.build(st))
    if live_path:
        live.write(st, live_path)


def report(st):
    cap = st["config"]["capital"]
    print(f"สัปดาห์ที่ {st['week']} · อัปเดต {engine.fmt(st['clock'])} · สรุปครั้งถัดไป {engine.fmt(st['next_review'])}")
    print(f"ทีมที่อยู่ {len(st['teams'])} · ถูกยุบ {len(st['graveyard'])}")
    for t in sorted(st["teams"], key=lambda t: -t["equity"]):
        g = t["genome"]
        wk = t["equity"] / t["period_start_equity"] - 1
        print(f"  {t['id']:>4} gen{t['generation']} {g['symbol']:<8}{g['timeframe']:<3} {g['strategist']['strategy']:<20}"
              f"{g['analyst']['filter']:<16} {t['equity']:>10,.0f} {engine.currency(st['config'])}  week {wk:+7.2%}  total {t['equity']/cap-1:+7.2%}  trades {t['n_trades']}")
    for r in st["reviews"][-5:]:
        print(f"  [สัปดาห์ {r['week']}] เจ๊ง {r['bust'] or '-'}  ยุบ {r['disbanded'] or '-'}  ตั้งใหม่ {r['spawned'] or '-'}  เหลือ {r['alive_after']}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["study", "init", "tick", "replay", "report", "github"])
    ap.add_argument("--months", type=int, default=6)
    ap.add_argument("--trials", type=int, default=150, help="จำนวนแบบที่แต่ละทีมลองตอนเรียน")
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--force", action="store_true", help="init ทับสนามเดิม")
    ap.add_argument("--start", help="เวลาเริ่มแข่ง (ISO 8601) สำหรับ init")
    a = ap.parse_args()
    book = engine.CandleBook(offline=a.offline)

    if a.cmd == "github":
        from arena import github_learn
        out, ok = github_learn.run(trials=a.trials)
        for r in out:
            t = r["test"]
            print(f"{r['key']:10} exam {t['return']:+8.1%}  dd {t['max_dd']:.0%}  falling gold {r['down_return']:+6.1%}  "
                  + ("ผ่าน" if r["passed"] else "ไม่ผ่าน"))
        print("เข้าห้องสมุด:", ", ".join(ok) or "-")
        return

    if a.cmd == "study":
        from arena.study import run_study
        res = run_study(n_trials=a.trials)
        os.makedirs(os.path.dirname(STUDY), exist_ok=True)
        with open(STUDY, "w", encoding="utf-8") as fh:
            json.dump(res, fh, ensure_ascii=False)
        with open(os.path.join(HERE, "docs", "backtest.html"), "w", encoding="utf-8") as fh:
            fh.write(study_report.build(res))
        for t in sorted(res["teams"], key=lambda t: -t["test"]["return"]):
            print(f"{t['name']:<20} เรียน {t['train']['return']:+7.1%}  สอบ {t['test']['return']:+7.1%}  "
                  f"ขาดทุนสูงสุด {t['test']['max_dd']:.1%}  ไม้ {t['test']['trades']}")
        print("report: docs/backtest.html")

    elif a.cmd == "init":
        if os.path.exists(STATE) and not a.force:
            sys.exit("มีสนามอยู่แล้ว ใช้ --force ถ้าต้องการเริ่มใหม่")
        start = None
        if a.start:
            from datetime import datetime
            start = int(datetime.fromisoformat(a.start.replace("Z", "+00:00")).timestamp() * 1000)
        st = engine.new_arena(load_config(), start_ms=start, genomes=study_genomes())
        engine.run_until(st, max(engine.now_ms(), st["clock"]) if start and start < engine.now_ms() else st["clock"], book)
        os.makedirs(os.path.dirname(STATE), exist_ok=True)
        engine.save(st, STATE)
        write_dashboard(st)
        report(st)

    elif a.cmd == "tick":
        st = engine.load(STATE)
        engine.run_until(st, engine.now_ms(), book)
        engine.save(st, STATE)
        write_dashboard(st)
        report(st)

    elif a.cmd == "replay":
        from datetime import datetime
        d = datetime.fromtimestamp(engine.now_ms() / 1000, engine.BKK)
        y, m = d.year, d.month - a.months
        while m < 1:
            y, m = y - 1, m + 12
        start = int(datetime(y, m, 1, tzinfo=engine.BKK).timestamp() * 1000)
        end = int(datetime(d.year, d.month, 1, tzinfo=engine.BKK).timestamp() * 1000)
        st = engine.new_arena(load_config(), start_ms=start, genomes=study_genomes())
        st["simulated"] = True
        engine.run_until(st, end, book)
        out = os.path.join(HERE, "docs", "replay.html")
        write_dashboard(st, out, live_path=None)
        engine.save(st, os.path.join(HERE, "state", "replay.json"))
        report(st)
        print("dashboard:", out)

    elif a.cmd == "report":
        report(engine.load(STATE))


if __name__ == "__main__":
    main()
