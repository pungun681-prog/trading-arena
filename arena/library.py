"""Knowledge library: published methods of well-known traders, written as playbooks.

These are the methods as their authors described them in books and courses, simplified to
rules a team can test. They are NOT live trades of those people. Teams borrow them every day:
a strategist can use one as a confirmation for its own entries, and the results decide
whether the team keeps it.

Each entry: by (who is known for it), source (where it is described), idea, ranges, features, signal.
New methods are added here (by the weekly manager review) only after they pass a backtest.
"""
from . import indicators as ind


def _day(t):
    return t // 86_400_000


def _hour(t):
    return (t // 3_600_000) % 24


def _daily(cd):
    """For every candle: today's open, and yesterday's high/low/range, from UTC days."""
    n = len(cd)
    t_open, y_hi, y_lo = [None] * n, [None] * n, [None] * n
    ranges = []                       # completed daily ranges, oldest first
    day, o, h, l = None, None, None, None
    prev = None
    for i, x in enumerate(cd):
        d = _day(x["t"])
        if d != day:
            if day is not None:
                prev = (h, l)
                ranges.append(h - l)
            day, o, h, l = d, x["o"], x["h"], x["l"]
        else:
            h, l = max(h, x["h"]), min(l, x["l"])
        t_open[i] = o
        if prev:
            y_hi[i], y_lo[i] = prev
    return t_open, y_hi, y_lo


# ---------------------------------------------------------------- Larry Williams
def f_williams(cd, p):
    t_open, y_hi, y_lo = _daily(cd)
    return {"t": [x["t"] for x in cd], "d_open": t_open, "y_hi": y_hi, "y_lo": y_lo}


def s_williams(p, f, i, cur):
    """Volatility breakout: buy when price moves k x yesterday's range above today's open."""
    o, yh, yl = f["d_open"][i], f["y_hi"][i], f["y_lo"][i]
    if None in (o, yh, yl) or _hour(f["t"][i]) >= p["exit_hour"]:
        return 0
    rng, c = yh - yl, f["close"][i]
    if c > o + p["k"] * rng:
        return 1
    if c < o - p["k"] * rng:
        return -1
    return cur


# ---------------------------------------------------------------- Linda Raschke
def f_raschke(cd, p):
    h, l, c = [x["h"] for x in cd], [x["l"] for x in cd], [x["c"] for x in cd]
    return {"ema20": ind.ema(c, p["ema_n"]), "adx14": ind.adx(h, l, c, 14), "low": l, "high": h}


def s_raschke(p, f, i, cur):
    """Holy Grail: in a strong trend (ADX > level), buy the first pullback to the 20 EMA."""
    e, a, c = f["ema20"][i], f["adx14"][i], f["close"][i]
    if None in (e, a) or f["adx14"][i - 1] is None:
        return 0
    if a > p["adx_lvl"] and a >= f["adx14"][i - 1] - 0.5:
        if f["low"][i] <= e < c and f["ema20"][i] > f["ema20"][i - 5 if i >= 5 else 0]:
            return 1
        if f["high"][i] >= e > c and f["ema20"][i] < f["ema20"][i - 5 if i >= 5 else 0]:
            return -1
    if a < p["adx_lvl"] - 8:
        return 0
    return cur


# ---------------------------------------------------------------- Larry Connors
def f_connors(cd, p):
    c = [x["c"] for x in cd]
    return {"rsi2": ind.rsi(c, 2), "sma_long": ind.sma(c, p["trend_n"]), "sma5": ind.sma(c, 5)}


def s_connors(p, f, i, cur):
    """RSI(2): in an uptrend, buy a sharp short-term dip; sell when price closes above the 5 SMA."""
    r, t, s5, c = f["rsi2"][i], f["sma_long"][i], f["sma5"][i], f["close"][i]
    if None in (r, t, s5):
        return 0
    if c > t and r < p["low"]:
        return 1
    if c < t and r > 100 - p["low"]:
        return -1
    if (cur == 1 and c > s5) or (cur == -1 and c < s5):
        return 0
    return cur


# ---------------------------------------------------------------- Toby Crabel
def f_crabel(cd, p):
    t_open, y_hi, y_lo = _daily(cd)
    nr = [False] * len(cd)
    day, h, l, ranges = None, None, None, []
    flag = False
    for i, x in enumerate(cd):
        d = _day(x["t"])
        if d != day:
            if day is not None:
                ranges.append(h - l)
                flag = len(ranges) >= p["n"] and ranges[-1] <= min(ranges[-p["n"]:])
            day, h, l = d, x["h"], x["l"]
        else:
            h, l = max(h, x["h"]), min(l, x["l"])
        nr[i] = flag
    return {"t": [x["t"] for x in cd], "nr": nr, "y_hi": y_hi, "y_lo": y_lo}


def s_crabel(p, f, i, cur):
    """NR7: after the narrowest day in N days, trade the break of that day's high or low."""
    if _hour(f["t"][i]) >= p["exit_hour"]:
        return 0
    yh, yl, c = f["y_hi"][i], f["y_lo"][i], f["close"][i]
    if not f["nr"][i] or yh is None:
        return cur
    if c > yh:
        return 1
    if c < yl:
        return -1
    return cur


LIBRARY = {
    "williams_vb": {"name": "เบรกความผันผวน", "by": "Larry Williams",
                    "source": "Long-Term Secrets to Short-Term Trading (1999)",
                    "idea": "ซื้อเมื่อราคาวิ่งเกิน k เท่าของกรอบเมื่อวานจากราคาเปิดวันนี้ ปิดสิ้นวัน",
                    "ranges": {"k": (0.2, 0.9, False), "exit_hour": (16, 22, True)},
                    "features": f_williams, "signal": s_williams, "tf": ["1h"]},
    "raschke_grail": {"name": "จอกศักดิ์สิทธิ์", "by": "Linda Raschke",
                      "source": "Street Smarts (1995, with Larry Connors)",
                      "idea": "เทรนด์แรง (ADX สูง) แล้วรอราคาย่อแตะ EMA 20 ครั้งแรกค่อยเข้าตามเทรนด์",
                      "ranges": {"ema_n": (15, 30, True), "adx_lvl": (25, 40, True)},
                      "features": f_raschke, "signal": s_raschke},
    "connors_rsi2": {"name": "RSI 2 วัน", "by": "Larry Connors",
                     "source": "Short Term Trading Strategies That Work (2008)",
                     "idea": "อยู่เหนือค่าเฉลี่ยยาว แล้ว RSI(2) ดิ่งต่ำมากค่อยซื้อ ขายเมื่อปิดเหนือ SMA 5",
                     "ranges": {"trend_n": (100, 250, True), "low": (3, 15, False)},
                     "features": f_connors, "signal": s_connors},
    "crabel_nr7": {"name": "วันแคบสุดแล้วระเบิด", "by": "Toby Crabel",
                   "source": "Day Trading with Short Term Price Patterns and Opening Range Breakout (1990)",
                   "idea": "หลังวันที่กรอบแคบที่สุดใน N วัน ให้ตามทิศที่ราคาทะลุ High/Low ของวันนั้น",
                   "ranges": {"n": (4, 8, True), "exit_hour": (16, 22, True)},
                   "features": f_crabel, "signal": s_crabel, "tf": ["1h"]},
}

# methods already in the teams' playbooks, credited to the people known for them
CREDITS = {
    "turtle": ("Richard Dennis / Turtle Traders", "Way of the Turtle (Curtis Faith, 2007)"),
    "trend_rider": ("Ed Seykota, J. Welles Wilder (ADX)", "New Concepts in Technical Trading Systems (Wilder, 1978)"),
    "squeeze": ("John Bollinger, John Carter (TTM Squeeze)", "Mastering the Trade (Carter, 2005)"),
    "supertrend": ("Olivier Seban", "Supertrend indicator (2009)"),
    "double_revert": ("John Bollinger", "Bollinger on Bollinger Bands (2001)"),
}


# methods learned from open-source code on GitHub that passed the gold backtest (arena/github_learn.py)
def _github_approved():
    import json
    import os
    from .github_library import GITHUB
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "state", "github_approved.json")
    try:
        keys = json.load(open(path))
    except (OSError, ValueError):
        return {}
    return {k: GITHUB[k] for k in keys if k in GITHUB}


LIBRARY.update(_github_approved())
