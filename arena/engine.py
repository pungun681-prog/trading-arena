"""The arena: runs every team candle by candle and holds the weekly review (ยุบทีม / ตั้งทีมใหม่)."""
import json
import random
import time
from datetime import datetime, timedelta, timezone

from . import staff
from . import data
from . import gold as gx
from . import learning
from .team import Analyst, Strategist, Trader, compute_features, mutate, random_genome

BKK = timezone(timedelta(hours=7))
WEEK_MS = 7 * 24 * 3_600_000
WARMUP = 300  # candles of history each team needs before it can trade

DEFAULT_CONFIG = {
    "initial_teams": 10,
    "market": "gold",
    "capital": 1_000,            # USD for gold, baht for crypto
    # a team whose money falls below this is bust (เจ๊ง) and leaves at once
    "bust_below_thb": 1_000,
    # weekly review when the market closes (Saturday 05:00 Bangkok)
    "disband_after_losing_weeks": 0,   # 0 = off; 2 = disband after 2 losing months in a row
    "spawn_rules": [],                  # e.g. [{"min_return": 0.5, "new_teams": 1}] per week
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


def next_review_bkk(ms):
    """Next forex close: Friday 22:00 UTC = Saturday 05:00 Bangkok time."""
    d = datetime.fromtimestamp(ms / 1000, BKK)
    sat = (d + timedelta(days=(5 - d.weekday()) % 7)).replace(hour=5, minute=0, second=0, microsecond=0)
    if sat.timestamp() * 1000 <= ms:
        sat += timedelta(days=7)
    return int(sat.timestamp() * 1000)


def next_month_bkk(ms):
    """First day of the next month, 00:00 Bangkok time."""
    d = datetime.fromtimestamp(ms / 1000, BKK)
    y, m = (d.year + 1, 1) if d.month == 12 else (d.year, d.month + 1)
    return int(datetime(y, m, 1, tzinfo=BKK).timestamp() * 1000)


def fmt(ms):
    return datetime.fromtimestamp(ms / 1000, BKK).strftime("%Y-%m-%d %H:%M")


# ---------------------------------------------------------------- state

def new_arena(config=None, start_ms=None, genomes=None):
    cfg = {**DEFAULT_CONFIG, **(config or {})}
    start = start_ms or now_ms()
    st = {
        "config": cfg, "created": start, "clock": start, "week": 1,
        "week_start": start, "next_review": next_review_bkk(start),
        "next_learn": learning.next_learning_time(start),
        "next_id": 1, "rng_calls": 0,
        "teams": [], "graveyard": [], "reviews": [], "events": [],
    }
    rng = _rng(st)
    for i in range(cfg["initial_teams"]):
        g = genomes[i] if genomes and i < len(genomes) else random_genome(rng)
        _add_team(st, g, parent=None, born=start)
    _log(st, start, f"เปิดสนาม: ตั้ง {cfg['initial_teams']} ทีม ทีมละ {cfg['capital']:,} {currency(cfg)}")
    return st


def currency(cfg):
    return "USD" if cfg.get("market") == "gold" else "บาท"


def _rng(st):
    st["rng_calls"] += 1
    return random.Random(f"{st['config']['seed']}-{st['rng_calls']}")


def _add_team(st, genome, parent, born):
    tid = f"T{st['next_id']:02d}"
    st["next_id"] += 1
    cap = st["config"]["capital"]
    gen = 1 if parent is None else parent["generation"] + 1
    team = {
        "id": tid, "parent": parent["id"] if parent else None, "generation": gen, "born": born,
        "genome": genome, "cash": float(cap), "position": None, "last_t": None,
        "period_start_equity": float(cap), "equity": float(cap), "bust_below": st["config"]["bust_below_thb"],
        "lose_streak": 0, "trades": [], "n_trades": 0, "wins": 0, "weekly": [], "curve": [[born, float(cap)]],
    }
    if parent is not None:   # a new team starts with the parent's rules and its latest lessons
        team["journal"] = [dict(e, inherited_from=parent["id"]) for e in parent.get("journal", [])[-10:]]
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
    if team["genome"].get("market") == "gold":
        team["equity"] = team["cash"] + (gx.floating_thb(pos, price) if pos else 0.0)
    else:
        team["equity"] = team["cash"] + (_pos_value(pos, price) if pos else 0.0)
    return team["equity"]


def _record(team, pos, t, exit_px, pnl, reason):
    team["n_trades"] += 1
    team["wins"] += pnl > 0
    tr = {"open": pos["t"], "close": t, "dir": pos["dir"], "entry": round(pos["entry"], 6),
          "exit": round(exit_px, 6), "pnl": round(pnl, 2), "reason": reason}
    if "lots" in pos:
        tr["lots"] = pos["lots"]
    team["trades"].append(tr)
    team["trades"] = team["trades"][-50:]
    if "_pnls" in team:
        team["_pnls"].append(pnl)
    team["position"] = None


def _close_gold(team, price, t, reason):
    pos = team["position"]
    pnl = gx.floating_thb(pos, price)
    if "_rets" in team:   # for the manager's risk review: each trade as a % of the balance
        team["_rets"].append(pnl / team["cash"] if team["cash"] > 0 else -1.0)
        team["_lots"].append(pos["lots"])
        team["_hold"].append(t - pos["t"])
        team["_reasons"].append(reason)
    team["cash"] += pnl
    _record(team, pos, t, price, pnl, reason)
    if team["genome"].get("staff"):
        staff.on_close(team, pnl, t, team["genome"]["staff"])


def _open_gold(team, direction, price, atr, t, mult=1.0):
    tr = team["genome"]["trader"]
    dist = tr["stop_atr"] * atr
    lots = gx.lot_size(team["cash"], tr["risk_pct"] * mult, dist, price)
    if lots <= 0:
        return
    fill = gx.open_fill(price, direction)
    team["position"] = {"dir": direction, "entry": fill, "lots": lots, "t": t, "swap": 0.0,
                        "stop": fill - direction * dist, "tp": fill + direction * tr["tp_atr"] * atr}


def run_team_gold(team, candles, until_ms):
    """Same 3 roles, on a forex-style gold account (lots, spread, swap, margin stop-out)."""
    if team.get("bust_t"):
        return
    g = team["genome"]
    step = data.TF_MS[g["timeframe"]]
    feats = compute_features(candles, g)
    crew = g.get("staff")                     # the extra members, if this team has them
    sf = staff.features(candles) if crew else None
    last_price = None
    for i, k in enumerate(candles):
        if k["t"] + step > until_ms:
            break
        last_price = k["c"]
        if team["last_t"] is not None and k["t"] <= team["last_t"]:
            continue
        if k["t"] < team["born"] - step:
            continue
        team["last_t"] = k["t"]
        close_t = k["t"] + step
        if crew:
            staff.on_candle(team, close_t)
        pos = team["position"]
        if pos:
            d = pos["dir"]
            so = gx.stopout_price(team["cash"], pos)
            # whichever is closer to the entry fires first: the team's stop or the broker's stop-out
            stop, why = (pos["stop"], "stop") if (pos["stop"] - so) * d > 0 else (so, "stopout")
            if (d == 1 and k["l"] <= stop) or (d == -1 and k["h"] >= stop):
                _close_gold(team, stop if (k["o"] - stop) * d > 0 else k["o"], close_t, why)
            elif (d == 1 and k["h"] >= pos["tp"]) or (d == -1 and k["l"] <= pos["tp"]):
                _close_gold(team, pos["tp"] if (pos["tp"] - k["o"]) * d > 0 else k["o"], close_t, "tp")
            elif gx.crosses_rollover(k["t"], step):
                pos["swap"] += gx.GOLD["swap_usd_per_lot_night"] * pos["lots"] * gx.GOLD["usd_thb"]
            trail = g["trader"].get("trail_atr", 0)
            if team["position"] and trail and feats["atr"][i]:
                new = k["c"] - d * trail * feats["atr"][i]   # trailing stop follows the price, never back
                if (new - pos["stop"]) * d > 0:
                    pos["stop"] = new
        if i >= WARMUP // 2:
            current = team["position"]["dir"] if team["position"] else 0
            want = Strategist.signal(g["strategist"], feats, i, current)
            if want != current:
                if current != 0:
                    _close_gold(team, k["c"], close_t, "signal")
                if want != 0 and Analyst.approve(g["analyst"], feats, i, want) and feats["atr"][i]:
                    ok, mult = staff.check(team, g["strategist"]["strategy"], sf, i, close_t, crew) if crew else (True, 1.0)
                    if ok:
                        _open_gold(team, want, k["c"], feats["atr"][i], close_t, mult)
        eq = mark(team, k["c"])
        if close_t - team["curve"][-1][0] >= 4 * 3_600_000:
            team["curve"].append([close_t, round(eq, 2)])
        if not team["position"] and not gx.can_trade(team["cash"], k["c"]):
            team["bust_t"] = close_t          # cannot pay the margin of 0.01 lot: เจ๊ง
            team["curve"].append([close_t, round(team["equity"], 2)])
            break
    if last_price is not None:
        team["last_price"] = last_price
        mark(team, last_price)


def run_team(team, candles, until_ms):
    """Feed the team every closed candle it has not seen yet, up to `until_ms`."""
    g = team["genome"]
    step = data.TF_MS[g["timeframe"]]
    if g.get("market") == "gold":
        return run_team_gold(team, candles, until_ms)
    if team.get("bust_t"):
        return
    feats = compute_features(candles, g)
    bust_below = team.get("bust_below", 0)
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
        if eq < bust_below:  # money is gone: the team is bust (เจ๊ง)
            if team["position"]:
                _close(team, k["c"], close_t, "bust")
            mark(team, k["c"])
            team["bust_t"] = close_t
            team["curve"].append([close_t, round(team["equity"], 2)])
            break
    if last_price is not None:
        team["last_price"] = last_price
        mark(team, last_price)


class CandleBook:
    """Fetches each (symbol, timeframe) once per run."""

    def __init__(self, offline=False):
        self.offline, self.cache = offline, {}

    def _load(self, symbol, tf, start, end):
        if self.offline:
            cs = data.synthetic_klines(symbol, tf, start, end)
        else:
            cs = data.fetch_klines(symbol, tf, start, end)
        return gx.forex_hours(cs) if symbol == gx.GOLD["symbol"] else cs

    def get(self, symbol, tf, start_ms, end_ms):
        """Candles covering [start_ms, end_ms]. Only the missing part is downloaded."""
        key = (symbol, tf)
        have = self.cache.get(key)
        if have is None or self.offline:
            if have and have["start"] <= start_ms and have["end"] >= end_ms:
                return have["candles"]
            s0 = min(start_ms, have["start"]) if have else start_ms
            e0 = max(end_ms, have["end"]) if have else end_ms
            self.cache[key] = {"start": s0, "end": e0, "candles": self._load(symbol, tf, s0, e0)}
            return self.cache[key]["candles"]
        cs = have["candles"]
        if start_ms < have["start"]:
            head = [c for c in self._load(symbol, tf, start_ms, have["start"]) if not cs or c["t"] < cs[0]["t"]]
            cs = head + cs
            have["start"] = start_ms
        if end_ms > have["end"]:
            frm = cs[-1]["t"] + 1 if cs else have["end"]
            tail = [c for c in self._load(symbol, tf, frm, end_ms) if not cs or c["t"] > cs[-1]["t"]]
            cs = cs + tail
            have["end"] = end_ms
        have["candles"] = cs
        return cs


def advance(st, until_ms, book):
    for team in st["teams"]:
        g = team["genome"]
        step = data.TF_MS[g["timeframe"]]
        frm = (team["last_t"] or team["born"]) - WARMUP * step
        run_team(team, book.get(g["symbol"], g["timeframe"], frm, until_ms), until_ms)
    for team in [t for t in st["teams"] if t.get("bust_t")]:
        st["teams"].remove(team)
        team.update({"died": team["bust_t"], "died_week": st["week"], "cause": "bust",
                     "final_return": round(team["equity"] / st["config"]["capital"] - 1, 4)})
        st["graveyard"].append(team)
        _log(st, team["bust_t"], f"{team['id']} เงินหมด: เหลือ {team['equity']:,.0f} {currency(st['config'])}")
    st["clock"] = max(st["clock"], until_ms)


# ---------------------------------------------------------------- weekly review

def g_is_gold(team):
    return team["genome"].get("market") == "gold"


def review(st, t):
    """Weekly review when the gold market closes (Friday 22:00 UTC = Saturday 05:00 Bangkok)."""
    cfg = st["config"]
    rng = _rng(st)
    survivors, spawned, disbanded, rows = [], [], [], []
    for team in st["teams"]:
        ret = team["equity"] / team["period_start_equity"] - 1
        team["lose_streak"] = team["lose_streak"] + 1 if ret < 0 else 0
        team["weekly"].append({"week": st["week"], "return": round(ret, 4), "equity": round(team["equity"], 2)})
        rows.append({"id": team["id"], "return": round(ret, 4), "equity": round(team["equity"], 2)})
        limit = cfg["disband_after_losing_weeks"]
        if limit and team["lose_streak"] >= limit:
            if team["position"]:
                (_close_gold if g_is_gold(team) else _close)(team, team["last_price"], t, "disband")
                mark(team, team["last_price"])
            team.update({"died": t, "died_week": st["week"], "cause": "losing_weeks",
                         "final_return": round(team["equity"] / cfg["capital"] - 1, 4)})
            disbanded.append(team)
            continue
        survivors.append(team)
        for rule in sorted(cfg["spawn_rules"], key=lambda r: -r["min_return"]):
            if ret >= rule["min_return"]:
                spawned.append((team, rule["new_teams"]))
                break
    st["teams"] = survivors
    st["graveyard"] += disbanded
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
        team["period_start_equity"] = team["equity"]
    busted = [x["id"] for x in st["graveyard"] if x.get("cause") == "bust" and x["died_week"] == st["week"]]
    st["reviews"].append({"week": st["week"], "t": t, "rows": rows, "bust": busted,
                          "disbanded": [x["id"] for x in disbanded], "spawned": new_ids, "refill": refill,
                          "alive_after": len(st["teams"])})
    label = datetime.fromtimestamp(t / 1000, BKK).strftime("%d/%m/%Y")
    msg = f"สรุปสัปดาห์ที่ {st['week']} ({label}): เจ๊ง {len(busted)} ทีม, ยุบ {len(disbanded)} ทีม, ตั้งใหม่ {len(new_ids)} ทีม"
    _log(st, t, msg + f" → เหลือ {len(st['teams'])} ทีม")
    st["week"] += 1
    st["week_start"] = t
    st["next_review"] = next_review_bkk(t)


def run_until(st, target_ms, book, learn=True):
    """Advance the clock, holding every daily learning session and weekly review on the way."""
    if "next_learn" not in st:
        st["next_learn"] = learning.next_learning_time(st["clock"])
    while True:
        events = [(st["next_review"], "review")]
        if learn:
            events.append((st["next_learn"], "learn"))
        t, kind = min(events)
        if t > target_ms:
            break
        advance(st, t, book)
        if kind == "review":
            review(st, t)
        else:
            res = learning.daily_session(st, t, book.get, run_team)
            changed = [f"{tid}: {what}" for tid, what in res if what]
            _log(st, t, f"เรียนรู้ประจำวัน: {len(res)} ทีม ทดลอง {sum(1 for _ in res) * 4} ไอเดีย นำไปใช้ {len(changed)} ทีม"
                 + (" · " + " · ".join(changed[:3]) if changed else ""))
            st["next_learn"] = learning.next_learning_time(t)
    advance(st, target_ms, book)
