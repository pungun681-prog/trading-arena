"""A team = 3 roles working on one market.

- Strategist  (ฝ่ายกลยุทธ์)      : turns indicators into a wanted direction: +1 long, -1 short, 0 flat.
- Analyst     (ฝ่ายวิเคราะห์ข้อมูล) : judges market conditions and vetoes signals that do not fit.
- Trader      (ฝ่ายเทรด)          : sizes the position, places stop-loss / take-profit, pays fees.

Each role's settings live in the team's "genome" so that a spawned team can inherit and mutate them.
"""
import random

from . import indicators as ind

STRATEGIES = ["ema_cross", "rsi_reversion", "bollinger_reversion", "donchian_breakout", "macd", "momentum"]
FILTERS = ["none", "trend_ema200", "adx_trending", "adx_ranging", "volatility_band"]
# analyst filters a team can learn: when to allow new trades
LEARN_FILTERS = FILTERS + ["session_ldn_ny", "session_ny"]
SYMBOLS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT"]
TIMEFRAMES = ["1h", "4h"]

# (min, max, is_int) for each numeric parameter
PARAM_RANGES = {
    "ema_cross": {"fast": (5, 30, True), "slow": (20, 120, True)},
    "rsi_reversion": {"period": (7, 21, True), "low": (20, 40, False), "high": (60, 80, False)},
    "bollinger_reversion": {"period": (14, 40, True), "k": (1.5, 3.0, False)},
    "donchian_breakout": {"period": (10, 60, True)},
    "macd": {"fast": (6, 16, True), "slow": (20, 40, True), "signal": (5, 12, True)},
    "momentum": {"period": (5, 50, True), "threshold": (0.005, 0.05, False)},
}
from .playbooks import PLAYBOOKS
for _k, _v in PLAYBOOKS.items():
    PARAM_RANGES[_k] = _v["ranges"]

TRADER_RANGES = {"size": (0.3, 1.0, False), "stop_atr": (1.0, 4.0, False), "tp_atr": (1.5, 8.0, False)}
# gold: the trader risks a % of the balance per trade (lot size follows, max 0.05 lot)
GOLD_TRADER_RANGES = {"risk_pct": (0.005, 0.05, False), "stop_atr": (1.0, 4.0, False), "tp_atr": (1.5, 8.0, False)}


def random_gold_genome(rng: random.Random, strategy):
    from .gold import GOLD
    g = random_genome(rng, strategy)
    tfs = PLAYBOOKS[strategy].get("tf", TIMEFRAMES)
    g.update({"market": "gold", "symbol": GOLD["symbol"], "timeframe": rng.choice(tfs)})
    g["strategist"]["allow_short"] = rng.random() < 0.7
    g["trader"] = {k: _rand(rng, *v) for k, v in GOLD_TRADER_RANGES.items()}
    return g


def _rand(rng, lo, hi, is_int):
    return rng.randint(lo, hi) if is_int else round(rng.uniform(lo, hi), 4)


def _fix_order(p):
    """Keep fast < slow (and a < b < c) after random draws or mutation."""
    if "fast" in p and "slow" in p and p["fast"] >= p["slow"]:
        p["fast"] = max(2, p["slow"] // 2)
    if "entry_n" in p and p["exit_n"] >= p["entry_n"]:
        p["exit_n"] = max(3, p["entry_n"] // 2)


def random_genome(rng: random.Random, strategy=None):
    strat = strategy or rng.choice(STRATEGIES)
    params = {k: _rand(rng, *v) for k, v in PARAM_RANGES[strat].items()}
    _fix_order(params)
    return {
        "symbol": rng.choice(SYMBOLS),
        "timeframe": rng.choice(TIMEFRAMES),
        "strategist": {"strategy": strat, "params": params, "allow_short": rng.random() < 0.5},
        "analyst": {"filter": rng.choice(FILTERS), "adx_level": _rand(rng, 18, 30, True),
                    "vol_min": round(rng.uniform(0.002, 0.01), 4), "vol_max": round(rng.uniform(0.02, 0.06), 4)},
        "trader": {k: _rand(rng, *v) for k, v in TRADER_RANGES.items()},
    }


def mutate(genome, rng: random.Random, strength=0.2):
    """Copy a winning genome with small changes: what a new team learns from its parent."""
    import copy
    g = copy.deepcopy(genome)

    def jitter(val, lo, hi, is_int):
        v = val * (1 + rng.uniform(-strength, strength))
        v = min(max(v, lo), hi)
        return int(round(v)) if is_int else round(v, 4)

    s = g["strategist"]
    for k, (lo, hi, is_int) in PARAM_RANGES[s["strategy"]].items():
        s["params"][k] = jitter(s["params"][k], lo, hi, is_int)
    _fix_order(s["params"])
    gold = g.get("market") == "gold"
    for k, (lo, hi, is_int) in (GOLD_TRADER_RANGES if gold else TRADER_RANGES).items():
        g["trader"][k] = jitter(g["trader"][k], lo, hi, is_int)
    if rng.random() < 0.15:
        g["analyst"]["filter"] = rng.choice(FILTERS)
    if rng.random() < 0.10:
        s["allow_short"] = not s["allow_short"]
    if not gold and rng.random() < 0.15:  # try the same playbook on another market
        g["symbol"] = rng.choice(SYMBOLS)
    return g


def compute_features(candles, genome):
    """Everything the 3 roles look at, computed once per candle series."""
    c = [x["c"] for x in candles]
    h = [x["h"] for x in candles]
    l = [x["l"] for x in candles]
    p = genome["strategist"]["params"]
    st = genome["strategist"]["strategy"]
    f = {"close": c, "atr": ind.atr(h, l, c, 14), "ema200": ind.ema(c, 200), "t": [x["t"] for x in candles]}
    conf = genome["strategist"].get("confirm")
    if conf:  # a method borrowed from the library or another team, used to confirm entries
        cf = {"close": c, "atr": f["atr"], "t": f["t"]}
        cf.update(PLAYBOOKS[conf["strategy"]]["features"](candles, conf["params"]))
        f["_confirm"] = cf
    flt = genome["analyst"]["filter"]
    if flt.startswith("adx"):
        f["adx"] = ind.adx(h, l, c, 14)
    if st in PLAYBOOKS:
        f.update(PLAYBOOKS[st]["features"](candles, p))
        return f
    if st == "ema_cross":
        f["fast"], f["slow"] = ind.ema(c, p["fast"]), ind.ema(c, p["slow"])
    elif st == "rsi_reversion":
        f["rsi"] = ind.rsi(c, p["period"])
    elif st == "bollinger_reversion":
        f["mid"], f["sd"] = ind.sma(c, p["period"]), ind.stdev(c, p["period"])
    elif st == "donchian_breakout":
        f["hi"], f["lo"] = ind.highest(h, p["period"]), ind.lowest(l, p["period"])
    elif st == "macd":
        fast, slow = ind.ema(c, p["fast"]), ind.ema(c, p["slow"])
        line = [None if a is None or b is None else a - b for a, b in zip(fast, slow)]
        first = next((i for i, v in enumerate(line) if v is not None), len(line))
        f["macd"], f["signal"] = line, [None] * first + ind.ema(line[first:], p["signal"])
    elif st == "momentum":
        n = p["period"]
        f["roc"] = [None if i < n else c[i] / c[i - n] - 1 for i in range(len(c))]
    return f


class Strategist:
    @staticmethod
    def signal(g, f, i, current):
        """Wanted direction after candle i closes. `current` is the position now (-1/0/1)."""
        p, st, c = g["params"], g["strategy"], f["close"][i]
        if st in PLAYBOOKS:
            want = PLAYBOOKS[st]["signal"](p, f, i, current)
            if want == -1 and not g["allow_short"]:
                want = 0
            conf = g.get("confirm")
            if conf and want != 0 and want != current:
                # new entry: the borrowed method must agree, otherwise stay out
                if PLAYBOOKS[conf["strategy"]]["signal"](conf["params"], f["_confirm"], i, want) != want:
                    want = 0
            return want
        want = current
        if st == "ema_cross":
            a, b = f["fast"][i], f["slow"][i]
            if a is None or b is None:
                return 0
            want = 1 if a > b else -1
        elif st == "rsi_reversion":
            r = f["rsi"][i]
            if r is None:
                return 0
            if r < p["low"]:
                want = 1
            elif r > p["high"]:
                want = -1
            elif (current == 1 and r > 50) or (current == -1 and r < 50):
                want = 0
        elif st == "bollinger_reversion":
            m, sd = f["mid"][i], f["sd"][i]
            if m is None:
                return 0
            if c < m - p["k"] * sd:
                want = 1
            elif c > m + p["k"] * sd:
                want = -1
            elif (current == 1 and c >= m) or (current == -1 and c <= m):
                want = 0
        elif st == "donchian_breakout":
            hi, lo = f["hi"][i], f["lo"][i]
            if hi is None:
                return 0
            if c > hi:
                want = 1
            elif c < lo:
                want = -1
        elif st == "macd":
            m, s = f["macd"][i], f["signal"][i]
            if m is None or s is None:
                return 0
            want = 1 if m > s else -1
        elif st == "momentum":
            r = f["roc"][i]
            if r is None:
                return 0
            want = 1 if r > p["threshold"] else -1 if r < -p["threshold"] else 0
        if want == -1 and not g["allow_short"]:
            want = 0
        return want


class Analyst:
    @staticmethod
    def approve(g, f, i, want):
        """True if market conditions suit opening `want`. Closing a position is always approved."""
        if want == 0:
            return True
        flt, c = g["filter"], f["close"][i]
        if flt == "none":
            return True
        if flt == "trend_ema200":
            e = f["ema200"][i]
            return e is not None and ((want == 1 and c > e) or (want == -1 and c < e))
        if flt in ("adx_trending", "adx_ranging"):
            a = f["adx"][i]
            if a is None:
                return False
            return a >= g["adx_level"] if flt == "adx_trending" else a < g["adx_level"]
        if flt == "volatility_band":
            a = f["atr"][i]
            return a is not None and g["vol_min"] <= a / c <= g["vol_max"]
        if flt in ("session_ldn_ny", "session_ny"):
            h = (f["t"][i] // 3_600_000) % 24 + 1   # hour when the candle closes, UTC
            return 7 <= h < 20 if flt == "session_ldn_ny" else 12 <= h < 20
        return True


class Trader:
    FEE = 0.001       # 0.1% per side, like a spot exchange taker fee
    SLIPPAGE = 0.0005  # 0.05% worse price on each fill

    @classmethod
    def fill_price(cls, price, side):
        return price * (1 + cls.SLIPPAGE * side)
