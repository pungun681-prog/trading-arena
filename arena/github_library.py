"""Methods learned from open-source trading code shared on GitHub.

The code in these repositories was read, never run: each idea is rewritten here as plain rules
in the arena's own format, and credited to the repository it came from. A method joins the
teams' knowledge library only if it passes the gold backtest (see APPROVED at the bottom and
`python run.py github`). Like every library method, teams still have to prove it helps them
before they keep it.
"""
from . import indicators as ind


def _cross_up(a, b, i):
    return None not in (a[i], b[i], a[i - 1], b[i - 1]) and a[i - 1] <= b[i - 1] and a[i] > b[i]


def _cross_dn(a, b, i):
    return None not in (a[i], b[i], a[i - 1], b[i - 1]) and a[i - 1] >= b[i - 1] and a[i] < b[i]


def _ohlc(cd):
    return ([x["o"] for x in cd], [x["h"] for x in cd], [x["l"] for x in cd], [x["c"] for x in cd])


# ---------------------------------------------------------------- HLHB (freqtrade-strategies/hlhb.py)
def f_hlhb(cd, p):
    o, h, l, c = _ohlc(cd)
    hl2 = [(a + b) / 2 for a, b in zip(o, c)]          # the original uses (open+close)/2
    return {"ema5": ind.ema(c, 5), "ema10": ind.ema(c, 10), "rsi10": ind.rsi(hl2, 10),
            "adx": ind.adx(h, l, c, 14), "mid50": [50.0] * len(c)}


def s_hlhb(p, f, i, cur):
    """EMA 5/10 cross in the same direction as RSI(10) crossing 50, only while ADX shows a trend."""
    if i < 2 or None in (f["adx"][i], f["rsi10"][i], f["rsi10"][i - 1]):
        return cur
    up = _cross_up(f["ema5"], f["ema10"], i) or _cross_up(f["rsi10"], f["mid50"], i)
    dn = _cross_dn(f["ema5"], f["ema10"], i) or _cross_dn(f["rsi10"], f["mid50"], i)
    trend = f["adx"][i] > p["adx_lvl"]
    if up and trend and f["ema5"][i] > f["ema10"][i] and f["rsi10"][i] > 50:
        return 1
    if dn and trend and f["ema5"][i] < f["ema10"][i] and f["rsi10"][i] < 50:
        return -1
    if (cur == 1 and dn) or (cur == -1 and up):
        return 0
    return cur


# ---------------------------------------------------------------- VolatilitySystem (freqtrade futures)
def f_volsys(cd, p):
    o, h, l, c = _ohlc(cd)
    return {"atr14": ind.atr(h, l, c, 14)}


def s_volsys(p, f, i, cur):
    """Always in the market: flip when the move over n candles beats mult x ATR."""
    n = p["n"]
    a = f["atr14"][i - 1] if i >= 1 else None
    if i < n or a is None:
        return cur
    move = f["close"][i] - f["close"][i - n]
    if move > p["mult"] * a:
        return 1
    if -move > p["mult"] * a:
        return -1
    return cur


# ---------------------------------------------------------------- Pin Bar Magic (Alorse/pinescript-strategies)
def f_pinbar(cd, p):
    o, h, l, c = _ohlc(cd)
    return {"o": o, "h": h, "l": l, "ema_f": ind.ema(c, 6), "ema_m": ind.ema(c, 18), "sma_s": ind.sma(c, 50)}


def s_pinbar(p, f, i, cur):
    """In an EMA fan (6 > 18 > SMA 50), a pin bar whose tail pierces one of the averages."""
    ef, em, ss = f["ema_f"][i], f["ema_m"][i], f["sma_s"][i]
    if None in (ef, em, ss):
        return cur
    o, h, l, c = f["o"][i], f["h"][i], f["l"][i], f["close"][i]
    r = h - l
    if r <= 0:
        return cur
    tail = p["tail"]
    bull_pin = min(o, c) - l > tail * r
    bear_pin = h - max(o, c) > tail * r
    up, dn = ef > em > ss, ef < em < ss
    pierce_up = any(l < m and o > m and c > m for m in (ef, em, ss))
    pierce_dn = any(h > m and o < m and c < m for m in (ef, em, ss))
    if up and bull_pin and pierce_up:
        return 1
    if dn and bear_pin and pierce_dn:
        return -1
    if (cur == 1 and not up and c < em) or (cur == -1 and not dn and c > em):
        return 0
    return cur


# ---------------------------------------------------------------- Exceeded candle (Alorse/pinescript-strategies)
def f_exceed(cd, p):
    o, h, l, c = _ohlc(cd)
    n = p["bb_n"]
    mid, sd = ind.sma(c, n), ind.stdev(c, n)
    return {"o": o, "mid": mid, "sd": sd}


def s_exceed(p, f, i, cur):
    """Below the Bollinger middle, a green candle that closes above the last red candle's open."""
    if i < 4 or f["sd"][i] is None:
        return cur
    o, c = f["o"], f["close"]
    mid, up, lo = f["mid"][i], f["mid"][i] + p["k"] * f["sd"][i], f["mid"][i] - p["k"] * f["sd"][i]
    green_ex = c[i - 1] < o[i - 1] and c[i] > o[i] and c[i] > o[i - 1]
    red_ex = c[i - 1] > o[i - 1] and c[i] < o[i] and c[i] < o[i - 1]
    reds = c[i - 2] < o[i - 2] and c[i - 3] < o[i - 3]
    greens = c[i - 2] > o[i - 2] and c[i - 3] > o[i - 3]
    if cur == 1 and c[i] > up or cur == -1 and c[i] < lo:
        return 0
    if green_ex and c[i] < mid and not reds:
        return 1
    if red_ex and c[i] > mid and not greens:
        return -1
    return cur


# ---------------------------------------------------------------- Trend EMA + RSI (Alorse/pinescript-strategies)
def f_emarsi(cd, p):
    o, h, l, c = _ohlc(cd)
    return {"o": o, "ea": ind.ema(c, 10), "eb": ind.ema(c, 20), "ec": ind.ema(c, p["long_n"]), "rsi14": ind.rsi(c, 14)}


def s_emarsi(p, f, i, cur):
    """EMA 10 crosses EMA 20 on the side of the long EMA with a candle the same colour; RSI extremes exit."""
    ec, r = f["ec"][i], f["rsi14"][i]
    if ec is None or r is None:
        return cur
    c, o = f["close"][i], f["o"][i]
    if cur == 1 and r > p["rsi_exit"] or cur == -1 and r < 100 - p["rsi_exit"]:
        return 0
    if _cross_up(f["ea"], f["eb"], i) and f["ea"][i] > ec and c > o:
        return 1
    if _cross_dn(f["ea"], f["eb"], i) and f["ea"][i] < ec and c < o:
        return -1
    return cur


# ---------------------------------------------------------------- Pullback window (ilahuerta-IA, XAUUSD)
def f_pbwin(cd, p):
    """The 4-phase machine (scan -> armed -> window -> entry), worked out for every candle in advance."""
    o, h, l, c = _ohlc(cd)
    fast, slow = ind.ema(c, p["fast"]), ind.ema(c, p["slow"])
    sig = [0] * len(c)
    state, d, pulls, lvl, opened = "scan", 0, 0, None, 0
    for i in range(1, len(c)):
        if _cross_up(fast, slow, i) or _cross_dn(fast, slow, i):
            state, d, pulls = "armed", (1 if fast[i] > slow[i] else -1), 0   # new signal resets the setup
            continue
        if state == "armed":
            counter = (c[i] < o[i]) if d == 1 else (c[i] > o[i])
            if counter:
                pulls += 1
                if pulls > p["max_pull"]:
                    state = "scan"
            elif pulls >= 1:
                state, lvl, opened = "window", (max(h[i - pulls:i]) if d == 1 else min(l[i - pulls:i])), i
        if state == "window":
            if (d == 1 and c[i] > lvl) or (d == -1 and c[i] < lvl):
                sig[i], state = d, "scan"
            elif i - opened > p["window"] or (d == 1 and fast[i] < slow[i]) or (d == -1 and fast[i] > slow[i]):
                state = "scan"
    return {"pb_sig": sig, "fast": fast, "slow": slow}


def s_pbwin(p, f, i, cur):
    s = f["pb_sig"][i]
    if s:
        return s
    if f["fast"][i] is None or f["slow"][i] is None:
        return cur
    if (cur == 1 and f["fast"][i] < f["slow"][i]) or (cur == -1 and f["fast"][i] > f["slow"][i]):
        return 0
    return cur


# ---------------------------------------------------------------- RSI divergence (MT5-Automation-Labs, XAUUSD)
def f_rsidiv(cd, p):
    o, h, l, c = _ohlc(cd)
    return {"h": h, "l": l, "rsi14": ind.rsi(c, 14)}


def s_rsidiv(p, f, i, cur):
    """Price makes a new low over the lookback but RSI does not (and is weak): buy. Mirror for sells."""
    n, r = p["look"], f["rsi14"]
    if i < n + 2 or r[i] is None or r[i - n] is None:
        return cur
    if cur == 1 and r[i] > 100 - p["zone"] or cur == -1 and r[i] < p["zone"]:
        return 0
    lows, highs = f["l"][i - n:i - 2], f["h"][i - n:i - 2]
    j_lo = i - n + lows.index(min(lows))
    j_hi = i - n + highs.index(max(highs))
    if f["l"][i] < f["l"][j_lo] and r[j_lo] is not None and r[i] > r[j_lo] + 2 and r[i] < p["zone"] + 10:
        return 1
    if f["h"][i] > f["h"][j_hi] and r[j_hi] is not None and r[i] < r[j_hi] - 2 and r[i] > 90 - p["zone"]:
        return -1
    return cur


REPO = "https://github.com/"
GITHUB = {
    "gh_hlhb": {"name": "HLHB ฟอเร็กซ์", "by": "freqtrade/freqtrade-strategies (hlhb.py)",
                "source": REPO + "freqtrade/freqtrade-strategies", "license": "GPL-3.0",
                "idea": "EMA 5 ตัด EMA 10 พร้อม RSI(10) ข้าม 50 ทิศเดียวกัน และ ADX บอกว่ามีเทรนด์",
                "ranges": {"adx_lvl": (18, 30, True)}, "features": f_hlhb, "signal": s_hlhb},
    "gh_volsys": {"name": "ระบบความผันผวน", "by": "freqtrade/freqtrade-strategies (VolatilitySystem.py)",
                  "source": REPO + "freqtrade/freqtrade-strategies", "license": "GPL-3.0",
                  "idea": "ราคาวิ่งใน n แท่งเกิน mult เท่าของ ATR ให้กลับทิศตามแรงนั้น (อยู่ในตลาดตลอด)",
                  "ranges": {"n": (2, 6, True), "mult": (1.5, 4.0, False)}, "features": f_volsys, "signal": s_volsys},
    "gh_pinbar": {"name": "พินบาร์ในพัดเส้นค่าเฉลี่ย", "by": "Alorse/pinescript-strategies (Pin Bar Magic v1)",
                  "source": REPO + "Alorse/pinescript-strategies", "license": "MIT",
                  "idea": "เส้น EMA 6 > 18 > SMA 50 เรียงตัว แล้วเกิดแท่งหางยาวที่จิ้มทะลุเส้นแล้วปิดกลับ",
                  "ranges": {"tail": (0.5, 0.75, False)}, "features": f_pinbar, "signal": s_pinbar},
    "gh_exceed": {"name": "แท่งกลืนกินใต้เส้นกลาง", "by": "Alorse/pinescript-strategies (Exceeded candle)",
                  "source": REPO + "Alorse/pinescript-strategies", "license": "MIT",
                  "idea": "ใต้เส้นกลาง Bollinger มีแท่งเขียวปิดเหนือราคาเปิดแท่งแดงก่อนหน้า ซื้อ ออกที่ขอบบน",
                  "ranges": {"bb_n": (14, 30, True), "k": (1.5, 2.5, False)}, "features": f_exceed, "signal": s_exceed},
    "gh_emarsi": {"name": "EMA ตัด + RSI ออก", "by": "Alorse/pinescript-strategies (Trend EMA + RSI)",
                  "source": REPO + "Alorse/pinescript-strategies", "license": "MIT",
                  "idea": "EMA 10 ตัด EMA 20 ฝั่งเดียวกับ EMA ยาว แท่งสีเดียวกัน ออกเมื่อ RSI สุดทาง",
                  "ranges": {"long_n": (60, 200, True), "rsi_exit": (65, 80, True)}, "features": f_emarsi, "signal": s_emarsi},
    "gh_pbwin": {"name": "หน้าต่างย่อตัวทองคำ", "by": "ilahuerta-IA/backtrader-pullback-window-xauusd",
                 "source": REPO + "ilahuerta-IA/backtrader-pullback-window-xauusd", "license": "MIT",
                 "idea": "EMA ตัดกัน รอแท่งสวน 1-3 แท่ง แล้วเข้าเมื่อราคาทะลุยอดของช่วงย่อ (ออกแบบมาเพื่อทอง)",
                 "ranges": {"fast": (8, 20, True), "slow": (21, 60, True), "max_pull": (1, 3, True), "window": (2, 8, True)},
                 "features": f_pbwin, "signal": s_pbwin},
    "gh_rsidiv": {"name": "RSI ไดเวอร์เจนซ์", "by": "MT5-Automation-Labs/mt5-xauusd-bot (rsi_divergence.py)",
                  "source": REPO + "MT5-Automation-Labs/mt5-xauusd-bot", "license": "see repo",
                  "idea": "ราคาทำจุดต่ำใหม่แต่ RSI ไม่ทำตาม (แรงขายหมด) ให้ซื้อ กลับกันสำหรับขาย",
                  "ranges": {"look": (10, 40, True), "zone": (30, 45, True)}, "features": f_rsidiv, "signal": s_rsidiv},
}

# Methods that passed the gold backtest (filled in by `python run.py github`); only these join the library.
APPROVED = []
