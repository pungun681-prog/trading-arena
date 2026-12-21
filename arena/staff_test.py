"""A/B test of the new members on the teams' studied formulas: the same 10 teams, with and without each member,
on the 2-year exam, the study year before it, and the falling-gold window (Sep-Nov 2026).

    python3 -m arena.staff_test   -> state/staff_test.json and a printed table
"""
import copy
import json
import os
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone

from . import study
from .staff import DEFAULT_STAFF

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, "state", "staff_test.json")

VARIANTS = {
    "base": {},
    "risk": {"risk": DEFAULT_STAFF["risk"]},
    "regime": {"regime": DEFAULT_STAFF["regime"]},
    "news": {"news": DEFAULT_STAFF["news"]},
    "all": DEFAULT_STAFF,
}


def _ms(y, m, d):
    return int(datetime(y, m, d, tzinfo=timezone.utc).timestamp() * 1000)


def _run(args):
    key, g0, variant, windows, span = args
    g = copy.deepcopy(g0)
    if VARIANTS[variant]:
        g["staff"] = copy.deepcopy(VARIANTS[variant])
    out = {}
    for name, (a, b) in windows.items():
        team = {}
        m = study.backtest(g, a, b, span)
        out[name] = {k: m[k] for k in ("return", "max_dd", "trades", "winrate", "profit_factor", "bust", "worst_month")}
    return key, variant, out


def run(workers=4):
    s = json.load(open(os.path.join(HERE, "state", "study.json")))
    train, test = tuple(s["train"]), tuple(s["test"])
    span = (train[0], test[1])
    windows = {"exam": test, "study_year": train, "falling": (_ms(2026, 9, 1), min(_ms(2026, 12, 1), test[1]))}
    jobs = [(t["key"], t["genome"], v, windows, span) for t in s["teams"] for v in VARIANTS]
    res = {}
    with ProcessPoolExecutor(workers) as ex:
        for key, v, out in ex.map(_run, jobs):
            res.setdefault(key, {})[v] = out
    names = {t["key"]: t["name"] for t in s["teams"]}
    json.dump({"windows": windows, "variants": list(VARIANTS), "names": names, "results": res},
              open(OUT, "w"), ensure_ascii=False, indent=1)
    return res, names


def summary(res):
    rows = {}
    for v in VARIANTS:
        for w in ("exam", "study_year", "falling"):
            xs = [res[k][v][w] for k in res]
            rows[(v, w)] = {
                "avg_return": sum(x["return"] for x in xs) / len(xs),
                "avg_dd": sum(x["max_dd"] for x in xs) / len(xs),
                "worst_dd": max(x["max_dd"] for x in xs),
                "busts": sum(1 for x in xs if x["bust"]),
                "trades": sum(x["trades"] for x in xs) / len(xs),
                "ratio": sum(x["return"] / max(x["max_dd"], 0.01) for x in xs) / len(xs),
            }
    return rows


if __name__ == "__main__":
    res, names = run()
    rows = summary(res)
    for w in ("exam", "study_year", "falling"):
        print(f"\n== {w}")
        for v in VARIANTS:
            r = rows[(v, w)]
            print(f"{v:7} avg {r['avg_return']:+8.1%}  avgDD {r['avg_dd']:5.1%}  worstDD {r['worst_dd']:5.1%}  "
                  f"ret/DD {r['ratio']:5.2f}  trades {r['trades']:6.1f}  bust {r['busts']}")
