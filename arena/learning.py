"""Daily learning: every team, every day, after the New York close.

Each of the 3 members brings one new idea, and the team also looks at the best team in the arena:
  - strategist : tune its own entry rules, or borrow a method from the knowledge library
                 (Larry Williams, Linda Raschke, ...) as a confirmation for its entries
  - analyst    : try another market filter (trend, ADX, volatility, London/NY session)
  - trader     : adjust risk per trade, stop-loss / take-profit, or a trailing stop
  - peer       : copy the analyst's filter or the trader's settings of the arena's best team

Every idea is tested on two windows that end today, starting from a fresh account:
  recent = last 91 days, long = last 365 days.
An idea is adopted only if it beats the team's current rules by a clear margin on the recent
window AND is not worse on the long window AND never runs out of money. At most one change a
day. Everything tested, adopted or not, goes into the team's journal.
"""
import bisect
import copy
import random

from . import gold as gx
from .library import LIBRARY
from .playbooks import PLAYBOOKS
from .team import GOLD_TRADER_RANGES, LEARN_FILTERS, PARAM_RANGES, TRADER_RANGES, _fix_order, _rand

DAY = 86_400_000
RECENT, LONG = 91 * DAY, 365 * DAY
MARGIN = 0.02          # recent score must improve by at least this much
JOURNAL_KEEP = 120

FILTER_TH = {"none": "ไม่กรอง", "trend_ema200": "ตามเทรนด์ EMA200", "adx_trending": "เฉพาะตลาดมีเทรนด์ (ADX)",
             "adx_ranging": "เฉพาะตลาดไซด์เวย์ (ADX)", "volatility_band": "กรองความผันผวน",
             "session_ldn_ny": "เฉพาะช่วงลอนดอน–นิวยอร์ก", "session_ny": "เฉพาะช่วงนิวยอร์ก"}


def _score(m):
    if m["bust"]:
        return -9.0
    return m["return"] - 0.8 * m["max_dd"] - (0.02 if m["trades"] < 3 else 0.0)


def evaluate(genome, start, end, get_candles, capital, run_team):
    """Backtest `genome` from `start` to `end` on a fresh account."""
    from .engine import WARMUP
    from .data import TF_MS
    frm = start - WARMUP * TF_MS[genome["timeframe"]]
    cs = get_candles(genome["symbol"], genome["timeframe"], frm, end)
    ts = [c["t"] for c in cs] if not cs or "_ts" not in cs[0] else None
    lo = bisect.bisect_left(ts, frm) if ts else 0
    hi = bisect.bisect_right(ts, end) if ts else len(cs)
    cs = cs[lo:hi]                    # only the window being tested (+ warm-up)
    team = {"born": start, "genome": genome, "cash": float(capital), "position": None, "last_t": None,
            "equity": float(capital), "trades": [], "n_trades": 0, "wins": 0, "curve": [[start, float(capital)]],
            "bust_below": capital / 10}
    run_team(team, cs, end)
    curve = team["curve"] + [[end, team["equity"]]]
    peak, mdd = curve[0][1], 0.0
    for _, eq in curve:
        peak = max(peak, eq)
        mdd = max(mdd, 1 - eq / peak if peak > 0 else 1)
    return {"return": round(team["equity"] / capital - 1, 4), "max_dd": round(mdd, 4),
            "trades": team["n_trades"], "bust": bool(team.get("bust_t"))}


# ---------------------------------------------------------------- ideas

def idea_strategist(g, rng):
    g = copy.deepcopy(g)
    s = g["strategist"]
    roll = rng.random()
    if s.get("confirm") and roll < 0.25:
        name = PLAYBOOKS[s["confirm"]["strategy"]]
        s.pop("confirm")
        return g, "strategist", "ตัวเอง", f"เลิกใช้วิธีของ {name.get('by', name['name'])} เป็นตัวยืนยัน"
    if roll < 0.6:
        key = rng.choice([k for k, v in LIBRARY.items() if g["timeframe"] in v.get("tf", ["1h", "4h"])])
        lib = LIBRARY[key]
        params = {k: _rand(rng, *r) for k, r in lib["ranges"].items()}
        s["confirm"] = {"strategy": key, "params": params}
        return g, "strategist", f"ห้องสมุด: {lib['by']}", f"ยืมวิธี “{lib['name']}” ของ {lib['by']} มาใช้ยืนยันก่อนเข้าไม้"
    ranges = PARAM_RANGES[s["strategy"]]
    k = rng.choice(list(ranges))
    lo, hi, is_int = ranges[k]
    old = s["params"][k]
    v = old * (1 + rng.choice([-1, 1]) * rng.uniform(0.08, 0.25))
    v = min(max(v, lo), hi)
    s["params"][k] = int(round(v)) if is_int else round(v, 4)
    _fix_order(s["params"])
    return g, "strategist", "ตัวเอง", f"ปรับค่า {k} จาก {old} เป็น {s['params'][k]}"


def idea_analyst(g, rng):
    g = copy.deepcopy(g)
    a = g["analyst"]
    old = a["filter"]
    a["filter"] = rng.choice([f for f in LEARN_FILTERS if f != old])
    return g, "analyst", "ตัวเอง", f"เปลี่ยนตัวกรองตลาดจาก “{FILTER_TH[old]}” เป็น “{FILTER_TH[a['filter']]}”"


def idea_trader(g, rng):
    g = copy.deepcopy(g)
    tr = g["trader"]
    ranges = GOLD_TRADER_RANGES if g.get("market") == "gold" else TRADER_RANGES
    if rng.random() < 0.3:
        if tr.get("trail_atr"):
            tr.pop("trail_atr")
            return g, "trader", "ตัวเอง", "เลิกใช้ trailing stop"
        tr["trail_atr"] = round(rng.uniform(1.5, 4.0), 2)
        return g, "trader", "ห้องสมุด: Ed Seykota / Turtle", f"ใช้ trailing stop ห่าง {tr['trail_atr']} ATR ตามแนวของนักเทรดตามเทรนด์"
    k = rng.choice(list(ranges))
    lo, hi, is_int = ranges[k]
    old = tr[k]
    v = min(max(old * (1 + rng.choice([-1, 1]) * rng.uniform(0.1, 0.3)), lo), hi)
    tr[k] = round(v, 4)
    label = {"risk_pct": "ความเสี่ยงต่อไม้", "stop_atr": "ระยะ SL (ATR)", "tp_atr": "ระยะ TP (ATR)", "size": "ขนาดไม้"}[k]
    fmt = (lambda x: f"{x:.1%}") if k == "risk_pct" else (lambda x: f"{x:.2f}")
    return g, "trader", "ตัวเอง", f"ปรับ{label}จาก {fmt(old)} เป็น {fmt(tr[k])}"


def idea_peer(g, best, rng):
    if not best or best["id"] == g.get("_id"):
        return None   # (best is None until a team has led for a week)
    g = copy.deepcopy(g)
    if rng.random() < 0.5 and best["genome"]["analyst"]["filter"] != g["analyst"]["filter"]:
        g["analyst"]["filter"] = best["genome"]["analyst"]["filter"]
        return g, "analyst", f"ทีม {best['id']}", f"เรียนตัวกรอง “{FILTER_TH[g['analyst']['filter']]}” จากทีม {best['id']} ซึ่งนำอยู่"
    if g.get("market") == best["genome"].get("market"):
        g["trader"] = copy.deepcopy(best["genome"]["trader"])
        return g, "trader", f"ทีม {best['id']}", f"เรียนการบริหารเงินจากทีม {best['id']} ซึ่งนำอยู่"
    return None


# ---------------------------------------------------------------- the daily session

def learn_team(team, best, now, get_candles, capital, run_team, rng):
    g = team["genome"]
    base = {"recent": evaluate(g, now - RECENT, now, get_candles, capital, run_team),
            "long": evaluate(g, now - LONG, now, get_candles, capital, run_team)}
    ideas = [idea_strategist(g, rng), idea_analyst(g, rng), idea_trader(g, rng)]
    g_id = dict(g, _id=team["id"])
    peer = idea_peer(g_id, best, rng)
    if peer:
        pg = peer[0]
        pg.pop("_id", None)
        ideas.append(peer)
    tested, best_idea = [], None
    for cand, role, source, what in ideas:
        r = evaluate(cand, now - RECENT, now, get_candles, capital, run_team)
        lg = evaluate(cand, now - LONG, now, get_candles, capital, run_team)
        ok = (_score(r) >= _score(base["recent"]) + MARGIN and _score(lg) >= _score(base["long"]) - 0.005
              and not r["bust"] and not lg["bust"])
        row = {"role": role, "source": source, "what": what, "recent": r["return"], "long": lg["return"],
               "dd": lg["max_dd"], "passed": ok}
        tested.append(row)
        if ok and (best_idea is None or _score(r) > best_idea[0]):
            best_idea = (_score(r), cand, row)
    entry = {"t": now, "base_recent": base["recent"]["return"], "base_long": base["long"]["return"],
             "tested": tested, "adopted": None}
    if best_idea:
        team["genome"] = best_idea[1]
        best_idea[2]["adopted"] = True
        entry["adopted"] = best_idea[2]["what"]
        team["learned"] = team.get("learned", 0) + 1
    team.setdefault("journal", []).append(entry)
    team["journal"] = team["journal"][-JOURNAL_KEEP:]
    return entry


def daily_session(st, now, get_candles, run_team):
    """Run the learning session for every team that is still alive."""
    cap = st["config"]["capital"]
    rng = random.Random(f"{st['config']['seed']}-learn-{now // DAY}")
    alive = [t for t in st["teams"] if not t.get("bust_t")]
    seasoned = [t for t in alive if now - t["born"] >= 7 * DAY]   # judge a leader only after a week
    best = max(seasoned, key=lambda t: t["equity"] / cap, default=None)
    out = []
    for team in alive:
        e = learn_team(team, best, now, get_candles, cap, run_team, rng)
        out.append((team["id"], e["adopted"]))
    st["last_learn"] = now
    return out


def next_learning_time(ms):
    """Every day at 22:30 UTC (after the New York close), Monday to Friday."""
    from datetime import datetime, timedelta, timezone
    d = datetime.fromtimestamp(ms / 1000, timezone.utc)
    t = d.replace(hour=22, minute=30, second=0, microsecond=0)
    if t.timestamp() * 1000 <= ms:
        t += timedelta(days=1)
    while t.weekday() >= 5:           # Saturday, Sunday: market closed, nothing new to learn
        t += timedelta(days=1)
    return int(t.timestamp() * 1000)
