"""The 10 teams' own trading styles. Every team has a different main idea, and most combine
two or more techniques (a signal + a confirmation), the way a team would after studying
several methods and keeping what fits together.

Each playbook gives:
  ranges   : the parameters the team tunes while it "studies" (min, max, is_int)
  features : indicators it needs, computed once per candle series
  signal   : wanted direction after a candle closes: +1 long, -1 short, 0 flat
"""
from . import indicators as ind


def _cross_up(a, b, i):
    return a[i] is not None and b[i] is not None and a[i - 1] is not None and b[i - 1] is not None \
        and a[i - 1] <= b[i - 1] and a[i] > b[i]


def _cross_dn(a, b, i):
    return _cross_up(b, a, i)


def _stoch(h, l, c, n, smooth):
    k = [None] * len(c)
    for i in range(n - 1, len(c)):
        hh, ll = max(h[i - n + 1:i + 1]), min(l[i - n + 1:i + 1])
        k[i] = 50.0 if hh == ll else 100 * (c[i] - ll) / (hh - ll)
    first = next((i for i, v in enumerate(k) if v is not None), len(k))
    ks = [None] * first + ind.sma(k[first:], smooth)
    f2 = next((i for i, v in enumerate(ks) if v is not None), len(ks))
    ds = [None] * f2 + ind.sma(ks[f2:], 3)
    return ks, ds


def _hlc(candles):
    return [x["h"] for x in candles], [x["l"] for x in candles], [x["c"] for x in candles]


# 1 ---------------------------------------------------------------- นักล่าเทรนด์
def f_trend_rider(cd, p):
    h, l, c = _hlc(cd)
    return {"fast": ind.ema(c, p["fast"]), "slow": ind.ema(c, p["slow"]), "adx": ind.adx(h, l, c, 14)}


def s_trend_rider(p, f, i, cur):
    a, b, x = f["fast"][i], f["slow"][i], f["adx"][i]
    if None in (a, b, x):
        return 0
    want = 1 if a > b else -1
    if x < p["adx_min"]:           # trend too weak: stay out of new trades, keep an existing one
        return cur if cur == want else 0
    return want


# 2 ---------------------------------------------------------------- สวนกระแส (RSI + Bollinger)
def f_double_revert(cd, p):
    _, _, c = _hlc(cd)
    return {"rsi": ind.rsi(c, p["rsi_n"]), "mid": ind.sma(c, p["bb_n"]), "sd": ind.stdev(c, p["bb_n"])}


def s_double_revert(p, f, i, cur):
    r, m, sd, c = f["rsi"][i], f["mid"][i], f["sd"][i], f["close"][i]
    if None in (r, m, sd):
        return 0
    if r < p["rsi_lo"] and c < m - p["k"] * sd:
        return 1
    if r > 100 - p["rsi_lo"] and c > m + p["k"] * sd:
        return -1
    if (cur == 1 and c >= m) or (cur == -1 and c <= m):
        return 0
    return cur


# 3 ---------------------------------------------------------------- เต่าทะเล (Turtle)
def f_turtle(cd, p):
    h, l, _ = _hlc(cd)
    return {"in_hi": ind.highest(h, p["entry_n"]), "in_lo": ind.lowest(l, p["entry_n"]),
            "out_hi": ind.highest(h, p["exit_n"]), "out_lo": ind.lowest(l, p["exit_n"])}


def s_turtle(p, f, i, cur):
    c = f["close"][i]
    if f["in_hi"][i] is None or f["out_hi"][i] is None:
        return 0
    if c > f["in_hi"][i]:
        return 1
    if c < f["in_lo"][i]:
        return -1
    if cur == 1 and c < f["out_lo"][i]:
        return 0
    if cur == -1 and c > f["out_hi"][i]:
        return 0
    return cur


# 4 ---------------------------------------------------------------- MACD + เทรนด์ใหญ่
def f_macd_trend(cd, p):
    _, _, c = _hlc(cd)
    fast, slow = ind.ema(c, p["fast"]), ind.ema(c, p["slow"])
    line = [None if a is None or b is None else a - b for a, b in zip(fast, slow)]
    first = next((i for i, v in enumerate(line) if v is not None), len(line))
    return {"macd": line, "sig": [None] * first + ind.ema(line[first:], p["signal"]), "trend": ind.ema(c, p["trend_n"])}


def s_macd_trend(p, f, i, cur):
    m, s, t, c = f["macd"][i], f["sig"][i], f["trend"][i], f["close"][i]
    if None in (m, s, t):
        return 0
    if m > s and c > t:
        return 1
    if m < s and c < t:
        return -1
    return 0


# 5 ---------------------------------------------------------------- Supertrend
def f_supertrend(cd, p):
    h, l, c = _hlc(cd)
    atr = ind.atr(h, l, c, p["atr_n"])
    dirs, up, dn = [None] * len(c), None, None
    d = 1
    for i in range(len(c)):
        if atr[i] is None:
            continue
        hl2 = (h[i] + l[i]) / 2
        bu, bd = hl2 - p["mult"] * atr[i], hl2 + p["mult"] * atr[i]
        up = bu if up is None or c[i - 1] < up else max(bu, up)
        dn = bd if dn is None or c[i - 1] > dn else min(bd, dn)
        if c[i] > dn:
            d = 1
        elif c[i] < up:
            d = -1
        dirs[i] = d
    return {"st": dirs}


def s_supertrend(p, f, i, cur):
    return f["st"][i] or 0


# 6 ---------------------------------------------------------------- บีบแล้วระเบิด (Squeeze)
def f_squeeze(cd, p):
    h, l, c = _hlc(cd)
    n = p["n"]
    mid, sd, atr = ind.sma(c, n), ind.stdev(c, n), ind.atr(h, l, c, n)
    sq = [None if None in (sd[i], atr[i]) else sd[i] * 2 < atr[i] * p["kc_mult"] for i in range(len(c))]
    return {"mid": mid, "sq": sq, "mom": [None if i < n else c[i] - c[i - n] for i in range(len(c))]}


def s_squeeze(p, f, i, cur):
    if f["sq"][i] is None or f["sq"][i - 1] is None or f["mom"][i] is None:
        return 0
    if f["sq"][i - 1] and not f["sq"][i]:   # squeeze just released
        return 1 if f["mom"][i] > 0 else -1
    c, m = f["close"][i], f["mid"][i]
    if (cur == 1 and c < m) or (cur == -1 and c > m):
        return 0
    return cur


# 7 ---------------------------------------------------------------- ย่อซื้อในขาขึ้น (Pullback)
def f_pullback(cd, p):
    _, _, c = _hlc(cd)
    return {"trend": ind.ema(c, p["trend_n"]), "rsi": ind.rsi(c, p["rsi_n"])}


def s_pullback(p, f, i, cur):
    t, r, r0, c = f["trend"][i], f["rsi"][i], f["rsi"][i - 1], f["close"][i]
    if None in (t, r, r0):
        return 0
    if c > t and r0 < p["dip"] <= r:            # uptrend, RSI turns back up from a dip
        return 1
    if c < t and r0 > 100 - p["dip"] >= r:      # downtrend, RSI turns down from a bounce
        return -1
    if cur == 1 and (r > p["take"] or c < t):
        return 0
    if cur == -1 and (r < 100 - p["take"] or c > t):
        return 0
    return cur


# 8 ---------------------------------------------------------------- สามเส้น EMA
def f_triple_ema(cd, p):
    _, _, c = _hlc(cd)
    return {"a": ind.ema(c, p["a"]), "b": ind.ema(c, p["b"]), "c3": ind.ema(c, p["c"])}


def s_triple_ema(p, f, i, cur):
    a, b, c3 = f["a"][i], f["b"][i], f["c3"][i]
    if None in (a, b, c3):
        return 0
    if a > b > c3:
        return 1
    if a < b < c3:
        return -1
    return 0


# 9 ---------------------------------------------------------------- Stochastic ตามเทรนด์
def f_stoch_trend(cd, p):
    h, l, c = _hlc(cd)
    k, d = _stoch(h, l, c, p["k_n"], 3)
    return {"k": k, "d": d, "trend": ind.ema(c, p["trend_n"])}


def s_stoch_trend(p, f, i, cur):
    k, d, t, c = f["k"][i], f["d"][i], f["trend"][i], f["close"][i]
    if None in (k, d, t):
        return 0
    if c > t and _cross_up(f["k"], f["d"], i) and k < p["zone"]:
        return 1
    if c < t and _cross_dn(f["k"], f["d"], i) and k > 100 - p["zone"]:
        return -1
    if (cur == 1 and k > 100 - p["zone"] / 2) or (cur == -1 and k < p["zone"] / 2):
        return 0
    return cur


# 10 --------------------------------------------------------------- สภาโหวต (Ensemble)
def f_ensemble(cd, p):
    h, l, c = _hlc(cd)
    f = f_macd_trend(cd, {"fast": 12, "slow": 26, "signal": 9, "trend_n": p["trend_n"]})
    f.update({"e1": ind.ema(c, p["fast"]), "e2": ind.ema(c, p["slow"]), "rsi": ind.rsi(c, 14),
              "dc_hi": ind.highest(h, 20), "dc_lo": ind.lowest(l, 20)})
    return f


def s_ensemble(p, f, i, cur):
    c = f["close"][i]
    need = ("e1", "e2", "rsi", "macd", "sig", "trend", "dc_hi")
    if any(f[k][i] is None for k in need):
        return 0
    mid = (f["dc_hi"][i] + f["dc_lo"][i]) / 2
    votes = [
        1 if f["e1"][i] > f["e2"][i] else -1,
        1 if f["macd"][i] > f["sig"][i] else -1,
        1 if f["rsi"][i] > 50 else -1,
        1 if c > f["trend"][i] else -1,
        1 if c > mid else -1,
    ]
    s = sum(votes)
    if s >= p["need"] * 2 - 5:   # need=4 -> at least 4 of 5 agree
        return 1
    if s <= 5 - p["need"] * 2:
        return -1
    return 0


# 11 --------------------------------------------------------------- เบรกกรอบเอเชีย (gold)
def _utc_hour(t):
    return (t // 3_600_000) % 24


def _utc_day(t):
    return t // 86_400_000


def f_asian_breakout(cd, p):
    """High/low of the Asian session (00:00 UTC to London open) for each day."""
    hi, lo, hrs = [None] * len(cd), [None] * len(cd), [_utc_hour(x["t"]) for x in cd]
    day, rh, rl = None, None, None
    for i, x in enumerate(cd):
        d = _utc_day(x["t"])
        if d != day:
            day, rh, rl = d, None, None
        if hrs[i] < p["london"]:
            rh = x["h"] if rh is None else max(rh, x["h"])
            rl = x["l"] if rl is None else min(rl, x["l"])
        else:
            hi[i], lo[i] = rh, rl
    return {"rh": hi, "rl": lo, "hour": hrs}


def s_asian_breakout(p, f, i, cur):
    h, rh, rl, a = f["hour"][i], f["rh"][i], f["rl"][i], f["atr"][i]
    if rh is None or a is None or h >= p["cutoff"]:
        return 0                      # outside the London/NY window: be flat
    c, buf = f["close"][i], p["buffer"] * a
    if c > rh + buf:
        return 1
    if c < rl - buf:
        return -1
    return cur


# 12 --------------------------------------------------------------- เบรก High/Low เมื่อวาน (gold)
def f_pdhl(cd, p):
    pdh, pdl = [None] * len(cd), [None] * len(cd)
    day, h, l, ph, pl = None, None, None, None, None
    for i, x in enumerate(cd):
        d = _utc_day(x["t"])
        if d != day:
            if h is not None:
                ph, pl = h, l
            day, h, l = d, x["h"], x["l"]
        else:
            h, l = max(h, x["h"]), min(l, x["l"])
        pdh[i], pdl[i] = ph, pl
    return {"pdh": pdh, "pdl": pdl, "trend": ind.ema([x["c"] for x in cd], p["trend_n"])}


def s_pdhl(p, f, i, cur):
    ph, pl, t, c = f["pdh"][i], f["pdl"][i], f["trend"][i], f["close"][i]
    if None in (ph, pl, t):
        return 0
    mid = (ph + pl) / 2
    if c > ph and (not p["with_trend"] or c > t):
        return 1
    if c < pl and (not p["with_trend"] or c < t):
        return -1
    if (cur == 1 and c < mid) or (cur == -1 and c > mid):
        return 0
    return cur


PLAYBOOKS = {
    "trend_rider": {"name": "นักล่าเทรนด์", "idea": "EMA ตัดกัน + ADX ยืนยันว่ามีเทรนด์จริง",
                    "ranges": {"fast": (5, 30, True), "slow": (30, 150, True), "adx_min": (15, 35, True)},
                    "features": f_trend_rider, "signal": s_trend_rider},
    "double_revert": {"name": "สวนกระแส", "idea": "RSI เกินขอบ และราคาหลุด Bollinger พร้อมกัน แล้วรอกลับเข้าค่าเฉลี่ย",
                      "ranges": {"rsi_n": (7, 21, True), "rsi_lo": (15, 40, False), "bb_n": (15, 40, True), "k": (1.5, 3.0, False)},
                      "features": f_double_revert, "signal": s_double_revert},
    "turtle": {"name": "เต่าทะเล", "idea": "เข้าเมื่อทะลุกรอบ N แท่ง ออกเมื่อหลุดกรอบสั้นกว่า (สไตล์ Turtle)",
               "ranges": {"entry_n": (20, 80, True), "exit_n": (5, 30, True)},
               "features": f_turtle, "signal": s_turtle},
    "macd_trend": {"name": "MACD ตามเทรนด์ใหญ่", "idea": "MACD ตัดสัญญาณ เฉพาะทิศเดียวกับ EMA เส้นยาว",
                   "ranges": {"fast": (6, 16, True), "slow": (20, 40, True), "signal": (5, 12, True), "trend_n": (50, 250, True)},
                   "features": f_macd_trend, "signal": s_macd_trend},
    "supertrend": {"name": "ซูเปอร์เทรนด์", "idea": "เส้น Supertrend จาก ATR กลับทิศเมื่อไหร่ก็กลับตาม",
                   "ranges": {"atr_n": (7, 30, True), "mult": (1.5, 5.0, False)},
                   "features": f_supertrend, "signal": s_supertrend},
    "squeeze": {"name": "บีบแล้วระเบิด", "idea": "รอตลาดนิ่ง (Bollinger แคบกว่า Keltner) แล้วตามทิศตอนระเบิดออก",
                "ranges": {"n": (14, 40, True), "kc_mult": (1.2, 2.5, False)},
                "features": f_squeeze, "signal": s_squeeze},
    "pullback": {"name": "ย่อซื้อในขาขึ้น", "idea": "อยู่ในเทรนด์ EMA ยาว แล้วรอ RSI ย่อและเด้งกลับค่อยเข้า",
                 "ranges": {"trend_n": (50, 250, True), "rsi_n": (5, 21, True), "dip": (20, 45, False), "take": (55, 80, False)},
                 "features": f_pullback, "signal": s_pullback},
    "triple_ema": {"name": "สามเส้นเรียงตัว", "idea": "EMA 3 เส้นต้องเรียงตัวครบถึงเข้า ไม่เรียงก็ออก",
                   "ranges": {"a": (5, 20, True), "b": (21, 60, True), "c": (61, 200, True)},
                   "features": f_triple_ema, "signal": s_triple_ema},
    "stoch_trend": {"name": "สโตแคสติกตามน้ำ", "idea": "Stochastic ตัดขึ้นในโซนต่ำ เฉพาะตอนราคาอยู่เหนือ EMA เทรนด์",
                    "ranges": {"k_n": (5, 21, True), "zone": (15, 40, False), "trend_n": (50, 200, True)},
                    "features": f_stoch_trend, "signal": s_stoch_trend},
    "ensemble": {"name": "สภาโหวต", "idea": "รวม 5 สัญญาณ (EMA, MACD, RSI, เทรนด์, Donchian) ให้โหวต ต้องเห็นตรงกันถึงเข้า",
                 "ranges": {"fast": (5, 25, True), "slow": (26, 100, True), "trend_n": (50, 250, True), "need": (3, 5, True)},
                 "features": f_ensemble, "signal": s_ensemble},
    "asian_breakout": {"name": "เบรกกรอบเอเชีย", "idea": "จดกรอบราคาช่วงตลาดเอเชีย แล้วตามทิศที่ทะลุตอนลอนดอน/นิวยอร์กเปิด ปิดสถานะก่อนหมดวัน",
                       "ranges": {"london": (6, 8, True), "cutoff": (15, 21, True), "buffer": (0.0, 0.5, False)},
                       "features": f_asian_breakout, "signal": s_asian_breakout, "tf": ["1h"]},
    "pdhl_breakout": {"name": "เบรก High/Low เมื่อวาน", "idea": "ทะลุจุดสูงสุดหรือต่ำสุดของเมื่อวานค่อยตาม ออกเมื่อกลับเข้ากลางกรอบ",
                      "ranges": {"trend_n": (20, 200, True), "with_trend": (0, 1, True)},
                      "features": f_pdhl, "signal": s_pdhl, "tf": ["1h"]},
}

# the 10 gold teams: each a different way to trade gold
GOLD_TEAMS = ["trend_rider", "double_revert", "turtle", "supertrend", "squeeze",
              "pullback", "stoch_trend", "ensemble", "asian_breakout", "pdhl_breakout"]

# methods of well-known traders (arena/library.py) are playbooks too: teams can borrow them
from .library import LIBRARY  # noqa: E402
PLAYBOOKS.update(LIBRARY)
