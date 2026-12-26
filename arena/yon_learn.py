"""Exam for the โยนเหรียญ method: same gate as the GitHub methods (arena/github_learn.py)."""
import json
import os
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone

from .yon_library import YON
from . import playbooks, team, study
from .github_learn import DOWN, HERE

RESULT_PATH = os.path.join(HERE, "state", "yon_study.json")


def _register():
    if not getattr(team, "_yon_shorts", False):      # the course trades both Buy (EP06) and Sell (EP07)
        base = team.random_gold_genome
        def both_sides(rng, key=None, *a, **kw):
            g = base(rng, key, *a, **kw)
            if g["strategist"]["strategy"] in YON:
                g["strategist"]["allow_short"] = True
            return g
        team.random_gold_genome, team._yon_shorts = both_sides, True
        study.random_gold_genome = both_sides
    for k, v in YON.items():
        playbooks.PLAYBOOKS.setdefault(k, v)
        team.PARAM_RANGES.setdefault(k, v["ranges"])


def _one(args):
    _register()
    key, trials, seed, train, test, span = args
    r = study._study_one((key, trials, seed, train, test, span, "gold"))
    g = r["genome"]
    down = study.backtest(g, max(DOWN[0], span[0]), min(DOWN[1], span[1]), span)
    t = r["test"]
    checks = {"exam_profit": t["return"] > 0, "profit_factor": (t["profit_factor"] or 0) > 1.1,
              "no_bust": not t["bust"], "drawdown": t["max_dd"] < 0.6, "falling_gold": down["return"] > -0.25}
    return {"key": key, "seed": seed, "genome": g, "train_return": r["train"]["return"],
            "test": {k: t[k] for k in ("return", "max_dd", "trades", "winrate", "profit_factor", "bust", "buy_hold")},
            "down_return": down["return"], "checks": checks, "passed": all(checks.values())}


def run(trials=150, seeds=(7, 11, 23, 42), workers=4):
    _register()
    s = json.load(open(os.path.join(HERE, "state", "study.json")))
    train, test = tuple(s["train"]), tuple(s["test"])
    span = (train[0], test[1])
    with ProcessPoolExecutor(workers) as ex:
        out = list(ex.map(_one, [(k, trials, sd, train, test, span) for k in YON for sd in seeds]))
    json.dump({"tested": int(datetime.now(timezone.utc).timestamp() * 1000), "results": out}, open(RESULT_PATH, "w"), indent=1)
    return out
