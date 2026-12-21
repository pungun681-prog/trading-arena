"""New team members who can veto or shrink a new trade (they never close one early):

  risk   ผู้คุมความเสี่ยง  - smaller lots after a drawdown, a pause after a losing streak, a daily loss limit
  regime นักอ่านสภาพตลาด - trend / range / wild; rests the formulas that do not fit the market now
  news   ผู้เฝ้าข่าว      - no new trades around big US releases (non-farm payrolls, Fed decisions)

The 7th member, the coach (โค้ช), runs the nightly learning (arena/learning.py) and does not touch trades.
A team uses these only if its genome has "staff"; without it nothing changes.
"""
import bisect
from datetime import datetime, timedelta, timezone

from . import indicators as ind

DEFAULT_STAFF = {
    "risk": {"dd_cut": 0.20, "dd_scale": 0.5, "streak": 4, "pause_h": 24, "day_loss": 0.05},
    "regime": {"trend_adx": 25, "range_adx": 20, "wild": 2.0},
    "news": {"before_h": 1, "after_h": 2},
}

# how each formula makes money, so the regime reader knows when to rest it
FAMILY = {
    "trend_rider": "trend", "turtle": "trend", "supertrend": "trend", "stoch_trend": "trend",
    "pullback": "trend", "ensemble": "trend", "macd_trend": "trend", "triple_ema": "trend",
    "double_revert": "revert",
    "squeeze": "breakout", "asian_breakout": "breakout", "pdhl_breakout": "breakout",
}
ROLE_TH = {"risk": "ผู้คุมความเสี่ยง", "regime": "นักอ่านสภาพตลาด", "news": "ผู้เฝ้าข่าว", "coach": "โค้ช"}

H = 3_600_000
DAY = 24 * H

# Fed decision days (FOMC statements), published a year ahead by the Federal Reserve
FOMC = ["2023-12-13", "2024-01-31", "2024-03-20", "2024-05-01", "2024-06-12", "2024-07-31", "2024-09-18",
        "2024-11-07", "2024-12-18", "2025-01-29", "2025-03-19", "2025-05-07", "2025-06-18", "2025-07-30",
        "2025-09-17", "2025-10-29", "2025-12-10", "2026-01-28", "2026-03-18", "2026-04-29", "2026-06-17",
        "2026-07-29", "2026-09-16", "2026-10-28", "2026-12-09"]


def _first_fridays(y0, y1):
    out = []
    for y in range(y0, y1 + 1):
        for m in range(1, 13):
            d = datetime(y, m, 1, tzinfo=timezone.utc)
            d += timedelta(days=(4 - d.weekday()) % 7)
            out.append(d)
    return out


def _events():
    """(start, end) windows in ms UTC. Payrolls: first Friday, 12:30 UTC in US summer time, 13:30 in winter;
    Fed: 18:00 or 19:00 UTC. Each window covers both clock settings."""
    ev = []
    for d in _first_fridays(2023, 2027):
        ev.append((int(d.timestamp() * 1000) + 12 * H + H // 2, "nfp"))
    for s in FOMC:
        d = datetime.fromisoformat(s).replace(tzinfo=timezone.utc)
        ev.append((int(d.timestamp() * 1000) + 18 * H, "fomc"))
    return sorted(ev)


EVENTS = _events()
EVENT_T = [t for t, _ in EVENTS]


def news_block(t, p):
    """True if a candle closing at t is within the quiet window of a release (window widened by 1 h
    after, for the winter clock)."""
    lo, hi = t - (p["after_h"] + 1) * H, t + p["before_h"] * H
    j = bisect.bisect_left(EVENT_T, lo)
    return j < len(EVENT_T) and EVENT_T[j] <= hi


def features(candles):
    h, l, c = [x["h"] for x in candles], [x["l"] for x in candles], [x["c"] for x in candles]
    atr = ind.atr(h, l, c, 14)
    med = [None] * len(c)
    win = []
    for i, a in enumerate(atr):                  # rolling median of the last 100 ATR values
        if a is None:
            continue
        win.append(a)
        if len(win) > 100:
            win.pop(0)
        if len(win) >= 50:
            med[i] = sorted(win)[len(win) // 2]
    return {"adx": ind.adx(h, l, c, 14), "atr": atr, "atr_med": med}


def regime(sf, i, p):
    a, atr, med = sf["adx"][i], sf["atr"][i], sf["atr_med"][i]
    if atr and med and atr > p["wild"] * med:
        return "wild"
    if a is None:
        return "unknown"
    if a >= p["trend_adx"]:
        return "trend"
    if a < p["range_adx"]:
        return "range"
    return "mixed"


def _st(team):
    return team.setdefault("_staff", {"peak": team["equity"], "streak": 0, "pause_until": 0,
                                      "day": None, "day_eq": team["equity"], "blocked": {}})


def on_candle(team, t):
    s = _st(team)
    s["peak"] = max(s["peak"], team["equity"])
    d = t // DAY
    if d != s["day"]:
        s["day"], s["day_eq"] = d, team["equity"]


def on_close(team, pnl, t, staff):
    p = staff.get("risk")
    if not p:
        return
    s = _st(team)
    s["streak"] = s["streak"] + 1 if pnl < 0 else 0
    if s["streak"] >= p["streak"]:
        s["pause_until"], s["streak"] = t + p["pause_h"] * H, 0


def check(team, key, sf, i, t, staff):
    """Before a new trade: (allowed, lot multiplier). Records who said no."""
    s = _st(team)
    who, mult = None, 1.0
    p = staff.get("news")
    if p and news_block(t, p):
        who = "news"
    p = staff.get("regime")
    if not who and p:
        r, fam = regime(sf, i, p), FAMILY.get(key, "trend")
        if r == "wild" or (fam == "trend" and r == "range") or (fam == "revert" and r == "trend"):
            who = "regime"
    p = staff.get("risk")
    if not who and p:
        if t < s["pause_until"] or team["equity"] < s["day_eq"] * (1 - p["day_loss"]):
            who = "risk"
        elif team["equity"] < s["peak"] * (1 - p["dd_cut"]):
            mult = p["dd_scale"]
    if who:
        s["blocked"][who] = s["blocked"].get(who, 0) + 1
        return False, 1.0
    return True, mult
