"""Gate for methods learned from GitHub: each one studies on gold like a new team, then sits the
same 2-year out-of-sample exam, plus a falling-gold check. Only passers join the library.

Pass = exam profitable, profit factor > 1.1, no bust, max drawdown < 60%,
and not losing more than 25% in the falling-gold window (Sep-Nov 2026).
"""
import json
import os
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone

from .github_library import GITHUB
from . import playbooks, team, study

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPROVED_PATH = os.path.join(HERE, "state", "github_approved.json")
RESULT_PATH = os.path.join(HERE, "state", "github_study.json")
DOWN = (int(datetime(2026, 9, 1, tzinfo=timezone.utc).timestamp() * 1000),
        int(datetime(2026, 12, 1, tzinfo=timezone.utc).timestamp() * 1000))


def _register():
    for k, v in GITHUB.items():
        playbooks.PLAYBOOKS.setdefault(k, v)
        team.PARAM_RANGES.setdefault(k, v["ranges"])


def _one(args):
    key, trials, seed, train, test, span = args
    r = study._study_one((key, trials, seed, train, test, span, "gold"))
    g = r["genome"]
    down = study.backtest(g, max(DOWN[0], span[0]), min(DOWN[1], span[1]), span)
    t = r["test"]
    checks = {
        "exam_profit": t["return"] > 0,
        "profit_factor": (t["profit_factor"] or 0) > 1.1,
        "no_bust": not t["bust"],
        "drawdown": t["max_dd"] < 0.6,
        "falling_gold": down["return"] > -0.25,
    }
    return {"key": key, "name": GITHUB[key]["name"], "by": GITHUB[key]["by"], "source": GITHUB[key]["source"],
            "genome": g, "train_return": r["train"]["return"], "test": {k: t[k] for k in
            ("return", "max_dd", "trades", "winrate", "profit_factor", "bust", "buy_hold")},
            "down_return": down["return"], "checks": checks, "passed": all(checks.values())}


def run(trials=150, seed=7, workers=4):
    _register()
    s = json.load(open(os.path.join(HERE, "state", "study.json")))
    train, test = tuple(s["train"]), tuple(s["test"])
    span = (train[0], test[1])
    with ProcessPoolExecutor(workers) as ex:
        out = list(ex.map(_one, [(k, trials, seed, train, test, span) for k in GITHUB]))
    approved = [r["key"] for r in out if r["passed"]]
    json.dump({"tested": int(datetime.now(timezone.utc).timestamp() * 1000), "results": out}, open(RESULT_PATH, "w"), indent=1)
    json.dump(approved, open(APPROVED_PATH, "w"))
    return out, approved


def approved():
    try:
        return [k for k in json.load(open(APPROVED_PATH)) if k in GITHUB]
    except (OSError, ValueError):
        return []
