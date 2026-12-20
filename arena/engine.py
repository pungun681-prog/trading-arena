"""The arena: runs every team candle by candle and holds the weekly review (ยุบทีม / ตั้งทีมใหม่)."""
import json
import random
import time
from datetime import datetime, timedelta, timezone

from . import data
from .team import Analyst, Strategist, Trader, compute_features, mutate, random_genome

BKK = timezone(timedelta(hours=7))
WEEK_MS = 7 * 24 * 3_600_000
WARMUP = 300  # candles of history each team needs before it can trade

DEFAULT_CONFIG = {
    "initial_teams": 10,
    "capital_thb": 10_000,
    # weekly rules: a team that loses money is disbanded; big winners spawn new teams
    "disband_if_week_return_below": 0.0,
    "spawn_rules": [{"min_return": 1.0, "new_teams": 2}, {"min_return": 0.5, "new_teams": 1}],
    "min_teams": 0,      # 0 = follow the rules strictly; >0 = refill with fresh random teams
    "max_teams": 60,     # safety cap
    "seed": 42,
}


def now_ms():
    return int(time.time() * 1000)


def next_monday_bkk(ms):
    """Next Monday 00:00 Bangkok time after `ms`."""
    d = datetime.fromtimestamp(ms / 1000, BKK)
    monday = (d - timedelta(days=d.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
    return int((monday + timedelta(days=7)).timestamp() * 1000)


def fmt(ms):
    return datetime.fromtimestamp(ms / 1000, BKK).strftime("%Y-%m-%d %H:%M")


# ---------------------------------------------------------------- state

def new_arena(config=None, start_ms=None, genomes=None):
    cfg = {**DEFAULT_CONFIG, **(config or {})}
    start = start_ms or now_ms()
    st = {
        "config": cfg, "created": start, "clock": start, "week": 1,
        "week_start": start, "next_review": next_monday_bkk(start),
        "next_id": 1, "rng_calls": 0,
        "teams": [], "graveyard": [], "reviews": [], "events": [],
    }
    rng = _rng(st)
    for i in range(cfg["initial_teams"]):
        g = genomes[i] if genomes and i < len(genomes) else random_genome(rng)
        _add_team(st, g, parent=None, born=start)
    _log(st, start, f"เปิดสนาม: ตั้ง {cfg['initial_teams']} ทีม ทีมละ {cfg['capital_thb']:,} บาท")
    return st


def _rng(st):
    st["rng_calls"] += 1
    return random.Random(f"{st['config']['seed']}-{st['rng_calls']}")


def _add_team(st, genome, parent, born):
    tid = f"T{st['next_id']:02d}"
    st["next_id"] += 1
    cap = st["config"]["capital_thb"]
    gen = 1 if parent is None else parent["generation"] + 1
    team = {
        "id": tid, "parent": parent["id"] if parent else None, "generation": gen, "born": born,
        "genome": genome, "cash": float(cap), "position": None, "last_t": None,
        "week_start_equity": float(cap), "equity": float(cap),
        "trades": [], "n_trades": 0, "wins": 0, "weekly": [], "curve": [[born, float(cap)]],
    }
    st["teams"].append(team)
    return team


def _log(st, t, msg):
    st["events"].append({"t": t, "msg": msg})
    st["events"] = st["events"][-500:]


def save(st, path):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(st, fh, ensure_ascii=False, separators=(",", ":"))


def load(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


# ---------------------------------------------------------------- trading

def _pos_value(pos, price):
    return pos["notional"] * (1 + pos["dir"] * (price / pos["entry"] - 1))


def _close(team, price, t, reason):
    pos = team["position"]
    fill = Trader.fill_price(price, -pos["dir"])
    value = max(_pos_value(pos, fill), 0.0)
    fee = value * Trader.FEE
    team["cash"] += value - fee
    pnl = value - fee - pos["notional"] - pos["fee"]
    team["n_trades"] += 1
    team["wins"] += pnl > 0
    team["trades"].append({"open": pos["t"], "close": t, "dir": pos["dir"], "entry": round(pos["entry"], 6),
                           "exit": round(fill, 6), "pnl": round(pnl, 2), "reason": reason})
    team["trades"] = team["trades"][-50:]
    if "_pnls" in team:
        team["_pnls"].append(pnl)
    team["position"] = None


def _open(team, direction, price, atr, t):
    g = team["genome"]["trader"]
    equity = team["cash"]
    notional = equity * g["size"] / (1 + Trader.FEE)
    fee = notional * Trader.FEE
    fill = Trader.fill_price(price, direction)
    team["cash"] -= notional + fee
    team["position"] = {"dir": direction, "entry": fill, "notional": notional, "fee": fee, "t": t,
                        "stop": fill - direction * g["stop_atr"] * atr,
                        "tp": fill + direction * g["tp_atr"] * atr}


def mark(team, price):
    pos = team["position"]
    team["equity"] = team["cash"] + (_pos_value(pos, price) if pos else 0.0)
    return team["equity"]


def run_team(team, candles, until_ms):
    """Feed the team every closed candle it has not seen yet, up to `until_ms`."""
    g = team["genome"]
    step = data.TF_MS[g["timeframe"]]
    feats = compute_features(candles, g)
    last_price = None
    for i, k in enumerate(candles):
        if k["t"] + step > until_ms:
            break
        last_price = k["c"]
        if team["last_t"] is not None and k["t"] <= team["last_t"]:
            continue
        if k["t"] < team["born"] - step:  # history before the team existed: only warm-up
            continue
        team["last_t"] = k["t"]
        close_t = k["t"] + step
        pos = team["position"]
        # Trader: stop-loss / take-profit inside this candle (stop first, to be conservative)
        if pos:
            d = pos["dir"]
            if (d == 1 and k["l"] <= pos["stop"]) or (d == -1 and k["h"] >= pos["stop"]):
                _close(team, pos["stop"] if (k["o"] - pos["stop"]) * d > 0 else k["o"], close_t, "stop")
            elif (d == 1 and k["h"] >= pos["tp"]) or (d == -1 and k["l"] <= pos["tp"]):
                _close(team, pos["tp"] if (pos["tp"] - k["o"]) * d > 0 else k["o"], close_t, "tp")
        if i < WARMUP // 2:
            continue
        current = team["position"]["dir"] if team["position"] else 0
        want = Strategist.signal(g["strategist"], feats, i, current)
        if want != current:
            if current != 0:
                _close(team, k["c"], close_t, "signal")
            if want != 0 and Analyst.approve(g["analyst"], feats, i, want) and feats["atr"][i]:
                _open(team, want, k["c"], feats["atr"][i], close_t)
        eq = mark(team, k["c"])
        if close_t - team["curve"][-1][0] >= 4 * 3_600_000:
            team["curve"].append([close_t, round(eq, 2)])
    if last_price is not None:
        team["last_price"] = last_price
        mark(team, last_price)


class CandleBook:
    """Fetches each (symbol, timeframe) once per run."""

    def __init__(self, offline=False):
        self.offline, self.cache = offline, {}

    def get(self, symbol, tf, start_ms, end_ms):
        key = (symbol, tf)
        have = self.cache.get(key)
        if have and have["start"] <= start_ms and have["end"] >= end_ms:
            return have["candles"]
        start = min(start_ms, have["start"]) if have else start_ms
        end = max(end_ms, have["end"]) if have else end_ms
        if self.offline:
            candles = data.synthetic_klines(symbol, tf, start, end)
        else:
            candles = data.fetch_klines(symbol, tf, start, end)
        self.cache[key] = {"start": start, "end": end, "candles": candles}
        return candles


def advance(st, until_ms, book):
    for team in st["teams"]:
        g = team["genome"]
        step = data.TF_MS[g["timeframe"]]
        frm = (team["last_t"] or team["born"]) - WARMUP * step
        run_team(team, book.get(g["symbol"], g["timeframe"], frm, until_ms), until_ms)
    st["clock"] = max(st["clock"], until_ms)


# ---------------------------------------------------------------- weekly review

def review(st, t):
    cfg = st["config"]
    rng = _rng(st)
    survivors, spawned, disbanded, rows = [], [], [], []
    for team in st["teams"]:
        ret = team["equity"] / team["week_start_equity"] - 1
        team["weekly"].append({"week": st["week"], "return": round(ret, 4), "equity": round(team["equity"], 2)})
        rows.append({"id": team["id"], "return": round(ret, 4), "equity": round(team["equity"], 2)})
        if ret < cfg["disband_if_week_return_below"]:
            if team["position"]:
                _close(team, team["last_price"], t, "disband")
                mark(team, team["last_price"])
            team.update({"died": t, "died_week": st["week"], "final_return": round(team["equity"] / cfg["capital_thb"] - 1, 4)})
            disbanded.append(team)
            continue
        survivors.append(team)
        for rule in sorted(cfg["spawn_rules"], key=lambda r: -r["min_return"]):
            if ret >= rule["min_return"]:
                spawned += [(team, rule["new_teams"])]
                break
    st["teams"] = survivors
    for team in disbanded:
        st["graveyard"].append(team)
    new_ids = []
    for parent, n in spawned:
        for _ in range(n):
            if len(st["teams"]) >= cfg["max_teams"]:
                break
            child = _add_team(st, mutate(parent["genome"], rng), parent=parent, born=t)
            new_ids.append(f"{child['id']}←{parent['id']}")
    refill = []
    while len(st["teams"]) < cfg["min_teams"]:
        refill.append(_add_team(st, random_genome(rng), parent=None, born=t)["id"])
    for team in st["teams"]:
        team["week_start_equity"] = team["equity"]
    st["reviews"].append({"week": st["week"], "t": t, "rows": rows,
                          "disbanded": [x["id"] for x in disbanded], "spawned": new_ids, "refill": refill,
                          "alive_after": len(st["teams"])})
    msg = f"สรุปสัปดาห์ {st['week']}: ยุบ {len(disbanded)} ทีม, ตั้งใหม่ {len(new_ids)} ทีม"
    if refill:
        msg += f", เติมทีมสุ่ม {len(refill)} ทีม"
    _log(st, t, msg + f" → เหลือ {len(st['teams'])} ทีม")
    st["week"] += 1
    st["week_start"] = t
    st["next_review"] = t + WEEK_MS


def run_until(st, target_ms, book):
    """Advance the clock, holding every weekly review that falls on the way."""
    while st["next_review"] <= target_ms:
        advance(st, st["next_review"], book)
        review(st, st["next_review"])
    advance(st, target_ms, book)
