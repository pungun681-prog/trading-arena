"""Each team "studies" before the forward test.

1. Study (in-sample): the team tries many versions of its own playbook — parameters, coin,
   timeframe (analyst), position size / stop / target (trader) — on the training period
   and keeps the version with the best score.
2. Exam (out-of-sample): that one version is run on later data it never saw. Only this
   result says how good the team really is.
"""
import json
import os
import random
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime

from . import data
from .engine import BKK, WARMUP, WEEK_MS, next_monday_bkk, run_team
from .playbooks import PLAYBOOKS
from .team import SYMBOLS, TIMEFRAMES, random_genome

CACHE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "state", "candles")
_CANDLES = {}


def candles(symbol, tf, start, end):
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, f"{symbol}_{tf}_{start}_{end}.json")
    if path not in _CANDLES:
        if os.path.exists(path):
            with open(path) as fh:
                _CANDLES[path] = json.load(fh)
        else:
            cs = data.fetch_klines(symbol, tf, start - WARMUP * data.TF_MS[tf], end)
            with open(path, "w") as fh:
                json.dump(cs, fh)
            _CANDLES[path] = cs
    return _CANDLES[path]


def backtest(genome, start, end, span):
    """Run one version from `start` to `end`. `span` = (first, last) of the cached candle file."""
    cs = candles(genome["symbol"], genome["timeframe"], *span)
    team = {"born": start, "genome": genome, "cash": 10_000.0, "position": None, "last_t": None,
            "equity": 10_000.0, "trades": [], "n_trades": 0, "wins": 0, "curve": [[start, 10_000.0]]}
    pnls = []
    team["_pnls"] = pnls
    run_team(team, cs, end)
    return metrics(team, pnls, start, end, cs)


def metrics(team, pnls, start, end, cs):
    curve = team["curve"] + [[end, team["equity"]]]
    peak, mdd = curve[0][1], 0.0
    for _, eq in curve:
        peak = max(peak, eq)
        mdd = max(mdd, 1 - eq / peak)
    # weekly returns on Monday 00:00 Bangkok boundaries
    weeks, b, j, prev = [], next_monday_bkk(start), 0, 10_000.0
    while b <= end:
        while j + 1 < len(curve) and curve[j + 1][0] <= b:
            j += 1
        weeks.append(curve[j][1] / prev - 1)
        prev = curve[j][1]
        b += WEEK_MS
    survive = next((i for i, w in enumerate(weeks) if w < 0), len(weeks))
    gains = sum(p for p in pnls if p > 0)
    losses = -sum(p for p in pnls if p < 0)
    inside = [c for c in cs if start <= c["t"] < end]
    bh = inside[-1]["c"] / inside[0]["o"] - 1 if inside else 0.0
    return {
        "return": team["equity"] / 10_000 - 1, "max_dd": mdd, "trades": len(pnls),
        "winrate": sum(p > 0 for p in pnls) / len(pnls) if pnls else 0.0,
        "profit_factor": gains / losses if losses else (99.0 if gains else 0.0),
        "weeks": len(weeks), "neg_weeks": sum(w < 0 for w in weeks),
        "best_week": max(weeks, default=0.0), "worst_week": min(weeks, default=0.0),
        "weeks_50": sum(w >= 0.5 for w in weeks), "survive_weeks": survive,
        "buy_hold": bh, "weekly": [round(w, 4) for w in weeks],
    }


def score(m):
    """What a team optimises while studying: profit, minus drawdown, minus losing weeks
    (because a losing week gets the team disbanded)."""
    if m["trades"] < 12:
        return -9.0
    return m["return"] - 0.8 * m["max_dd"] - 0.01 * m["neg_weeks"]


def _study_one(args):
    key, n_trials, seed, train, test, span = args
    rng = random.Random(f"{seed}-{key}")
    best = None
    tried = 0
    for _ in range(n_trials):
        g = random_genome(rng, strategy=key)
        g["analyst"]["filter"] = rng.choice(["none", "none", "volatility_band", "adx_trending", "trend_ema200"]) \
            if key in ("double_revert", "squeeze", "supertrend") else "none"
        m = backtest(g, *train, span)
        tried += 1
        if best is None or score(m) > score(best[1]):
            best = (g, m)
    g, m_train = best
    m_test = backtest(g, *test, span)
    return {"key": key, "name": PLAYBOOKS[key]["name"], "idea": PLAYBOOKS[key]["idea"],
            "genome": g, "train": m_train, "test": m_test, "trials": tried}


def run_study(train_weeks=34, test_weeks=17, n_trials=80, seed=1, workers=8):
    end = next_monday_bkk(int(datetime.now(BKK).timestamp() * 1000)) - WEEK_MS
    mid = end - test_weeks * WEEK_MS
    start = mid - train_weeks * WEEK_MS
    span = (start, end)
    for s in SYMBOLS:            # download once, before forking workers
        for tf in TIMEFRAMES:
            candles(s, tf, *span)
    jobs = [(k, n_trials, seed, (start, mid), (mid, end), span) for k in PLAYBOOKS]
    with ProcessPoolExecutor(workers) as ex:
        results = list(ex.map(_study_one, jobs))
    return {"train": [start, mid], "test": [mid, end], "trials": n_trials, "teams": results}
