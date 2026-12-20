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
from .engine import BKK, WARMUP, next_month_bkk, run_team
from .playbooks import PLAYBOOKS
from . import gold as gx
from .playbooks import GOLD_TEAMS
from .team import SYMBOLS, TIMEFRAMES, random_genome, random_gold_genome

CACHE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "state", "candles")
_CANDLES = {}
CAPITAL = {"gold": 1_000.0, "crypto": 10_000.0}


def candles(symbol, tf, start, end):
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, f"{symbol}_{tf}_{start}_{end}.json")
    if path not in _CANDLES:
        if os.path.exists(path):
            with open(path) as fh:
                _CANDLES[path] = json.load(fh)
        else:
            cs = data.fetch_klines(symbol, tf, start - WARMUP * data.TF_MS[tf], end)
            if symbol == gx.GOLD["symbol"]:
                cs = gx.forex_hours(cs)
            with open(path, "w") as fh:
                json.dump(cs, fh)
            _CANDLES[path] = cs
    return _CANDLES[path]


def backtest(genome, start, end, span):
    cap = CAPITAL["gold" if genome.get("market") == "gold" else "crypto"]
    """Run one version from `start` to `end`. `span` = (first, last) of the cached candle file."""
    cs = candles(genome["symbol"], genome["timeframe"], *span)
    team = {"born": start, "genome": genome, "cash": cap, "position": None, "last_t": None, "bust_below": cap / 10,
            "equity": cap, "trades": [], "n_trades": 0, "wins": 0, "curve": [[start, cap]]}
    pnls = []
    team["_pnls"] = pnls
    run_team(team, cs, end)
    return metrics(team, pnls, start, end, cs, cap)


def _month_starts(start, end):
    out, t = [], start
    while t < end:
        out.append(t)
        t = next_month_bkk(t)
    return out + [end]


def metrics(team, pnls, start, end, cs, cap):
    curve = team["curve"] + [[end, team["equity"]]]
    peak, mdd = curve[0][1], 0.0
    low = min(eq for _, eq in curve)
    for _, eq in curve:
        peak = max(peak, eq)
        mdd = max(mdd, 1 - eq / peak)
    # monthly returns on the 1st of each month (Bangkok time)
    bounds = _month_starts(start, end)
    months, labels, j, prev = [], [], 0, cap
    for b in bounds[1:]:
        while j + 1 < len(curve) and curve[j + 1][0] <= b:
            j += 1
        months.append(curve[j][1] / prev - 1 if prev else 0.0)
        prev = curve[j][1]
    labels = [datetime.fromtimestamp(b / 1000, BKK).strftime("%Y-%m") for b in bounds[:-1]]
    streak = worst_streak = 0
    two_in_row = None
    for i, m in enumerate(months):
        streak = streak + 1 if m < 0 else 0
        worst_streak = max(worst_streak, streak)
        if streak >= 2 and two_in_row is None:
            two_in_row = i
    gains = sum(p for p in pnls if p > 0)
    losses = -sum(p for p in pnls if p < 0)
    inside = [c for c in cs if start <= c["t"] < end]
    bh = inside[-1]["c"] / inside[0]["o"] - 1 if inside else 0.0
    bust = team.get("bust_t")
    return {
        "return": team["equity"] / cap - 1, "capital": cap, "equity": round(team["equity"], 2), "max_dd": mdd,
        "low": round(low, 2), "trades": len(pnls),
        "winrate": sum(p > 0 for p in pnls) / len(pnls) if pnls else 0.0,
        "profit_factor": gains / losses if losses else (99.0 if gains else 0.0),
        "months": len(months), "neg_months": sum(m < 0 for m in months),
        "best_month": max(months, default=0.0), "worst_month": min(months, default=0.0),
        "months_50": sum(m >= 0.5 for m in months), "worst_streak": worst_streak,
        "two_losing_at": two_in_row, "bust": bool(bust),
        "bust_at": datetime.fromtimestamp(bust / 1000, BKK).strftime("%Y-%m-%d") if bust else None,
        "buy_hold": bh, "monthly": [round(m, 4) for m in months], "labels": labels,
        "curve": [[t, round(eq)] for t, eq in curve[::6]] + [[end, round(team["equity"])]],
    }


def score(m):
    """What a team optimises while studying: profit, minus drawdown, minus losing months.
    Going bust is the worst outcome of all."""
    if m["trades"] < 12 or m["bust"]:
        return -9.0
    return m["return"] - 0.8 * m["max_dd"] - 0.02 * m["neg_months"]


def _study_one(args):
    key, n_trials, seed, train, test, span, market = args
    rng = random.Random(f"{seed}-{key}")
    best = None
    tried = 0
    for _ in range(n_trials):
        g = random_gold_genome(rng, key) if market == "gold" else random_genome(rng, strategy=key)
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


def run_study(train_months=12, test_months=24, n_trials=150, seed=1, workers=4, market="gold"):
    now = datetime.now(BKK)
    def month_start(back):
        y, m = now.year, now.month - back
        while m < 1:
            y, m = y - 1, m + 12
        return int(datetime(y, m, 1, tzinfo=BKK).timestamp() * 1000)
    end = month_start(0)                     # 1st of this month: last full month is the last one tested
    mid = month_start(test_months)
    start = month_start(test_months + train_months)
    span = (start, end)
    symbols = [gx.GOLD["symbol"]] if market == "gold" else SYMBOLS
    for s_ in symbols:            # download once, before forking workers
        for tf in TIMEFRAMES:
            candles(s_, tf, *span)
    keys = GOLD_TEAMS if market == "gold" else list(PLAYBOOKS)
    jobs = [(k, n_trials, seed, (start, mid), (mid, end), span, market) for k in keys]
    with ProcessPoolExecutor(workers) as ex:
        results = list(ex.map(_study_one, jobs))
    return {"train": [start, mid], "test": [mid, end], "trials": n_trials, "market": market,
            "gold": gx.GOLD if market == "gold" else None, "capital": CAPITAL[market], "teams": results}
