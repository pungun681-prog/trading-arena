"""Backtest of the 6-member team on the 10 studied formulas.
The coach picks, per team, whether to listen to the regime reader and the news watcher, using ONLY the study
year (study.score); the choice is then judged on the 2-year exam and the falling-gold window it never saw.

    python3 -m arena.team6_test   -> state/team6_test.json
"""
import copy
import json
import os
from concurrent.futures import ProcessPoolExecutor

from . import study
from .staff import DEFAULT_STAFF
from .staff_test import _ms

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, "state", "team6_test.json")
CHOICES = {"none": {}, "regime": {"regime": DEFAULT_STAFF["regime"]}, "news": {"news": DEFAULT_STAFF["news"]},
           "both": {"regime": DEFAULT_STAFF["regime"], "news": DEFAULT_STAFF["news"]}}
KEEP = ("return", "max_dd", "trades", "winrate", "profit_factor", "bust", "worst_month", "equity", "neg_months", "months")


def _bt(g, staff, w, span):
    g = copy.deepcopy(g)
    if staff:
        g["staff"] = copy.deepcopy(staff)
    return study.backtest(g, *w, span)


def _team(args):
    t, train, test, fall, span = args
    g = t["genome"]
    study_scores = {c: study.score(_bt(g, st, train, span)) for c, st in CHOICES.items()}
    pick = max(CHOICES, key=lambda c: (study_scores[c], c == "both"))      # ties go to the full team
    out = {"key": t["key"], "name": t["name"], "pick": pick, "study_scores": study_scores}
    for label, st in (("team3", {}), ("team6", CHOICES[pick])):
        out[label] = {w: {k: m[k] for k in KEEP} for w, m in
                      (("exam", _bt(g, st, test, span)), ("falling", _bt(g, st, fall, span)))}
    return out


def run(workers=4):
    s = json.load(open(os.path.join(HERE, "state", "study.json")))
    train, test = tuple(s["train"]), tuple(s["test"])
    span = (train[0], test[1])
    fall = (_ms(2026, 9, 1), min(_ms(2026, 12, 1), test[1]))
    with ProcessPoolExecutor(workers) as ex:
        res = list(ex.map(_team, [(t, train, test, fall, span) for t in s["teams"]]))
    json.dump({"test": test, "falling": fall, "results": res}, open(OUT, "w"), ensure_ascii=False, indent=1)
    return res


if __name__ == "__main__":
    PICK = {"none": "ไม่ฟังใคร", "regime": "ฟังนักอ่านตลาด", "news": "ฟังผู้เฝ้าข่าว", "both": "ฟังทั้งคู่"}
    res = run()
    for r in res:
        a, b = r["team3"]["exam"], r["team6"]["exam"]
        fa, fb = r["team3"]["falling"]["return"], r["team6"]["falling"]["return"]
        print(f"{r['name'][:14]:16}{PICK[r['pick']]:16} 3คน {a['return']:+6.0%} dd{a['max_dd']:4.0%} n{a['trades']:4} w{a['winrate']:4.0%}"
              f" | 6คน {b['return']:+6.0%} dd{b['max_dd']:4.0%} n{b['trades']:4} w{b['winrate']:4.0%} | ร่วง {fa:+4.0%}→{fb:+4.0%}"
              f" | แย่สุด/ด. {a['worst_month']:+4.0%}→{b['worst_month']:+4.0%}")
    for lab in ("team3", "team6"):
        ex = [r[lab]["exam"] for r in res]
        print(lab, "รวม", round(sum(x["equity"] for x in ex)), "เฉลี่ย", f"{sum(x['return'] for x in ex)/10:+.1%}",
              "dd", f"{sum(x['max_dd'] for x in ex)/10:.1%}", "หนักสุด", f"{max(x['max_dd'] for x in ex):.1%}",
              "ขาดทุน", sum(1 for x in ex if x["return"] < 0), "ทีม",
              "ร่วงเฉลี่ย", f"{sum(r[lab]['falling']['return'] for r in res)/10:+.1%}",
              "เดือนติดลบรวม", sum(x["neg_months"] for x in ex), "/", sum(x["months"] for x in ex))
