"""The manager's review: what logic each team trades, how lasting it looks, how much risk it takes.

For every team (its genome from state/study.json) on the 2-year exam period:

Sustainability
  - robustness: 30 nearby versions (every parameter nudged up to ±20%). A real edge survives
    small changes; a lucky one falls apart.
  - halves: first year vs second year of the exam.
  - market direction: average result in weeks gold went up vs weeks it went down.
  - train vs exam: did the study result carry over?

Risk
  - max drawdown, worst week, longest losing streak (trades), broker stop-outs, time in market.
  - Monte Carlo: 2,000 one-year paths built by drawing the team's own trades (as % of the
    balance) at random. Chance of running out of money, and of losing half the account.
"""
import random
import statistics
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime

from . import gold as gx
from .engine import BKK, run_team
from .playbooks import PLAYBOOKS
from .study import CAPITAL, candles
from .team import mutate

WEEK = 7 * 86_400_000


def _run(genome, start, end, span):
    cs = candles(genome["symbol"], genome["timeframe"], *span)
    cap = CAPITAL["gold"]
    team = {"born": start, "genome": genome, "cash": cap, "position": None, "last_t": None,
            "equity": cap, "trades": [], "n_trades": 0, "wins": 0, "curve": [[start, cap]],
            "_pnls": [], "_rets": [], "_lots": [], "_hold": [], "_reasons": []}
    run_team(team, cs, end)
    return team, cs


def _weekly(curve, start, end):
    out, b, j, prev = [], start + WEEK, 0, curve[0][1]
    while b <= end:
        while j + 1 < len(curve) and curve[j + 1][0] <= b:
            j += 1
        out.append((b - WEEK, curve[j][1] / prev - 1 if prev else 0.0))
        prev = curve[j][1]
        b += WEEK
    return out


def _gold_weekly(cs, start, end):
    """Gold's own move each week, to split weeks into up and down markets."""
    out, b = [], start + WEEK
    i = 0
    while b <= end:
        first = last = None
        while i < len(cs) and cs[i]["t"] < b:
            if cs[i]["t"] >= b - WEEK:
                first = first or cs[i]["o"]
                last = cs[i]["c"]
            i += 1
        out.append(last / first - 1 if first and last else 0.0)
        b += WEEK
    return out


def monte_carlo(per_lot, trader, trades_per_year, paths=2000, seed=7):
    """A year of trades, drawn at random from the team's own trades, starting again from
    1,000 USD and sizing every trade with the team's own lot rule (0.01-0.05 lot).
    per_lot = each real trade's profit per 1 lot, so lot size is re-applied to the new balance."""
    if len(per_lot) < 10:
        return {"p_bust": None, "p_half": None, "median": None, "p5": None}
    rng = random.Random(seed)
    cap, bust = CAPITAL["gold"], 40.0
    losses = sorted(-x for x in per_lot if x < 0)
    stop_per_lot = losses[len(losses) // 2] if losses else 1.0   # typical loss per lot = the stop size
    n = max(1, int(trades_per_year))
    g = gx.GOLD
    busts = halves = 0
    finals = []
    for _ in range(paths):
        eq, low = cap, cap
        for _ in range(n):
            lots = int(eq * trader["risk_pct"] / stop_per_lot / g["min_lot"] + 1e-9) * g["min_lot"]
            lots = min(max(lots, g["min_lot"]), g["max_lot"])
            eq += rng.choice(per_lot) * lots
            low = min(low, eq)
            if eq < bust:
                break
        busts += eq < bust
        halves += low <= cap / 2
        finals.append(eq / cap - 1)
    finals.sort()
    return {"p_bust": busts / paths, "p_half": halves / paths,
            "median": finals[len(finals) // 2], "p5": finals[int(len(finals) * 0.05)]}


def gold_worst_drop(cs, start, end):
    """Gold's biggest peak-to-trough fall inside the period: (peak_t, trough_t, fall)."""
    best, peak, peak_t = (start, start, 0.0), None, start
    for c in cs:
        if not start <= c["t"] < end:
            continue
        if peak is None or c["h"] > peak:
            peak, peak_t = c["h"], c["t"]
        fall = c["l"] / peak - 1
        if fall < best[2]:
            best = (peak_t, c["t"], fall)
    return best


def _eq_at(curve, t):
    return next((eq for tt, eq in reversed(curve) if tt <= t), curve[0][1])


def logic_text(g):
    """The team's rule set in plain Thai."""
    p, st = g["strategist"]["params"], g["strategist"]["strategy"]
    side = "ซื้อและขาย (Buy/Sell)" if g["strategist"]["allow_short"] else "ซื้ออย่างเดียว (Buy only)"
    t = {
        "trend_rider": lambda: f"Buy เมื่อ EMA {p['fast']} อยู่เหนือ EMA {p['slow']} และ ADX ≥ {p['adx_min']} (มีเทรนด์จริง) ออกเมื่อเส้นตัดกลับ",
        "double_revert": lambda: f"Buy เมื่อ RSI {p['rsi_n']} ต่ำกว่า {p['rsi_lo']:.0f} พร้อมราคาหลุด Bollinger ล่าง ({p['bb_n']}, {p['k']:.1f} SD) ออกเมื่อราคากลับถึงเส้นกลาง",
        "turtle": lambda: f"Buy เมื่อราคาปิดทะลุจุดสูงสุด {p['entry_n']} แท่ง ออกเมื่อหลุดจุดต่ำสุด {p['exit_n']} แท่ง",
        "macd_trend": lambda: f"Buy เมื่อ MACD ({p['fast']},{p['slow']},{p['signal']}) อยู่เหนือเส้นสัญญาณ และราคาอยู่เหนือ EMA {p['trend_n']}",
        "supertrend": lambda: f"Buy เมื่อ Supertrend (ATR {p['atr_n']} × {p['mult']:.1f}) กลับเป็นขาขึ้น ออกเมื่อกลับเป็นขาลง",
        "squeeze": lambda: f"รอให้ Bollinger {p['n']} แท่งแคบกว่า Keltner ×{p['kc_mult']:.1f} (ตลาดนิ่ง) แล้วเข้าทางเดียวกับโมเมนตัมตอนกรอบคลายออก ออกเมื่อราคากลับผ่านเส้นกลาง",
        "pullback": lambda: f"อยู่เหนือ EMA {p['trend_n']} แล้วรอ RSI {p['rsi_n']} ย่อต่ำกว่า {p['dip']:.0f} แล้วเด้งกลับค่อย Buy ขายเมื่อ RSI เกิน {p['take']:.0f} หรือหลุดเทรนด์",
        "triple_ema": lambda: f"Buy เมื่อ EMA {p['a']} > EMA {p['b']} > EMA {p['c']} เรียงครบ ออกเมื่อไม่เรียง",
        "stoch_trend": lambda: f"ราคาเหนือ EMA {p['trend_n']} และ Stochastic {p['k_n']} ตัดขึ้นในโซนต่ำกว่า {p['zone']:.0f} ค่อย Buy ออกเมื่อเข้าโซนสูง",
        "ensemble": lambda: f"5 สัญญาณ (EMA {p['fast']}/{p['slow']}, MACD, RSI 50, EMA {p['trend_n']}, กลางกรอบ Donchian) ต้องเห็นตรงกัน ≥ {p['need']} เสียงถึงเข้า",
        "asian_breakout": lambda: f"จดกรอบราคา 00:00–{p['london']:02d}:00 UTC (ช่วงเอเชีย) แล้วตามทิศที่ทะลุกรอบ (+{p['buffer']:.2f} ATR) ปิดทุกไม้ก่อน {p['cutoff']:02d}:00 UTC",
        "pdhl_breakout": lambda: f"Buy เมื่อราคาปิดเหนือ High เมื่อวาน{' และอยู่เหนือ EMA ' + str(p['trend_n']) if p['with_trend'] else ''} ออกเมื่อหลุดกลางกรอบของเมื่อวาน",
    }[st]()
    if g["strategist"]["allow_short"] and t.startswith("Buy"):
        t += " · ฝั่ง Sell ใช้กฎเดียวกันกลับด้าน"
    tr = g["trader"]
    flt = {"none": "", "trend_ema200": " · ฝ่ายวิเคราะห์ให้เข้าเฉพาะทิศเดียวกับ EMA200",
           "adx_trending": " · ฝ่ายวิเคราะห์ให้เข้าเฉพาะตอนตลาดมีเทรนด์", "adx_ranging": " · ฝ่ายวิเคราะห์ให้เข้าเฉพาะตอนตลาดไซด์เวย์",
           "volatility_band": " · ฝ่ายวิเคราะห์กรองช่วงผันผวนผิดปกติ"}[g["analyst"]["filter"]]
    return {"rule": t + flt, "side": side, "tf": g["timeframe"],
            "money": f"เสี่ยง {tr['risk_pct']:.1%} ของเงินต่อไม้ · SL {tr['stop_atr']:.1f} ATR · TP {tr['tp_atr']:.1f} ATR · ไม้ 0.01–0.05 lot"}


def review_team(args):
    t, test, span = args
    g, (start, end) = t["genome"], test
    team, cs = _run(g, start, end, span)
    rets, years = team["_rets"], (end - start) / (365 * 86_400_000)
    curve = team["curve"] + [[end, team["equity"]]]
    weeks = _weekly(curve, start, end)
    gw = _gold_weekly(cs, start, end)
    up = [w for (_, w), gm in zip(weeks, gw) if gm > 0.003]
    dn = [w for (_, w), gm in zip(weeks, gw) if gm < -0.003]
    mid = start + (end - start) // 2
    eq_mid = next((eq for tt, eq in reversed(curve) if tt <= mid), CAPITAL["gold"])
    h1, h2 = eq_mid / CAPITAL["gold"] - 1, team["equity"] / eq_mid - 1 if eq_mid else -1
    # robustness: nearby versions
    rng = random.Random(f"mgr-{t['key']}")
    near = []
    for _ in range(30):
        g2 = mutate(g, rng, strength=0.2)
        g2["symbol"], g2["analyst"]["filter"], g2["strategist"]["allow_short"] = g["symbol"], g["analyst"]["filter"], g["strategist"]["allow_short"]
        tm, _ = _run(g2, start, end, span)
        near.append(tm["equity"] / CAPITAL["gold"] - 1)
    streak = worst = 0
    for r in rets:
        streak = streak + 1 if r < 0 else 0
        worst = max(worst, streak)
    peak, mdd = curve[0][1], 0.0
    for _, eq in curve:
        peak = max(peak, eq)
        mdd = max(mdd, 1 - eq / peak)
    in_mkt = sum(team["_hold"]) / (end - start)
    per_lot = [p / l for p, l in zip(team["_pnls"], team["_lots"]) if l]
    mc = monte_carlo(per_lot, g["trader"], len(rets) / years)
    p_t, tr_t, fall = gold_worst_drop(cs, start, end)
    stress = _eq_at(curve, tr_t) / _eq_at(curve, p_t) - 1
    last13 = team["equity"] / _eq_at(curve, end - 13 * WEEK) - 1
    return {
        "key": t["key"], "name": t["name"], "logic": logic_text(g),
        "result": team["equity"] / CAPITAL["gold"] - 1, "equity": team["equity"], "train": t["train"]["return"],
        "trades": len(rets), "winrate": sum(r > 0 for r in rets) / len(rets) if rets else 0,
        "avg_win": statistics.mean([r for r in rets if r > 0] or [0]), "avg_loss": statistics.mean([r for r in rets if r < 0] or [0]),
        "near_median": statistics.median(near), "near_pos": sum(x > 0 for x in near) / len(near),
        "near_min": min(near), "near_max": max(near),
        "h1": h1, "h2": h2,
        "up_avg": statistics.mean(up) if up else 0, "dn_avg": statistics.mean(dn) if dn else 0,
        "up_n": len(up), "dn_n": len(dn),
        "max_dd": mdd, "worst_week": min(w for _, w in weeks), "loss_streak": worst,
        "stopouts": team["_reasons"].count("stopout"), "in_market": in_mkt,
        "max_lots": max(team["_lots"] or [0]), "mc": mc,
        "stress": stress, "gold_fall": fall, "last13": last13,
        "fall_from": datetime.fromtimestamp(p_t / 1000, BKK).strftime("%Y-%m-%d"),
        "fall_to": datetime.fromtimestamp(tr_t / 1000, BKK).strftime("%Y-%m-%d"),
        "short": g["strategist"]["allow_short"],
    }


def grade(r):
    """Sustainability score 0-100 and a risk level, from the measured numbers only."""
    parts = {
        "ทนต่อการปรับค่า": round(25 * r["near_pos"]),
        "ผลงานรอดตอนทองร่วงหนัก": 20 if r["stress"] > 0 else 10 if r["stress"] > -0.10 else 0,
        "กำไรทั้งปีแรกและปีหลัง": 10 if r["h1"] > 0 and r["h2"] > 0 else 4 if r["h1"] > 0 or r["h2"] > 0 else 0,
        "ไม่พึ่งแค่ทองขาขึ้น": 10 if r["dn_avg"] >= 0 else 5 if r["dn_avg"] > -0.005 else 0,
        "จำนวนไม้พอเชื่อถือ": 10 if r["trades"] >= 100 else 5 if r["trades"] >= 40 else 0,
        "กำไรรวม 2 ปี": 10 if r["result"] > 0 else 0,
        "สูตรข้างเคียงก็กำไร": round(15 * min(1, max(0, r["near_median"]) / 1.0)),
    }
    pb, ph = r["mc"]["p_bust"] or 0, r["mc"]["p_half"] or 0
    if pb > 0.10 or r["max_dd"] > 0.5 or r["stress"] < -0.5:
        risk = "สูงมาก"
    elif pb > 0.02 or ph > 0.30 or r["max_dd"] > 0.35 or r["stress"] < -0.3:
        risk = "สูง"
    elif ph > 0.10 or r["max_dd"] > 0.2:
        risk = "กลาง"
    else:
        risk = "ต่ำ"
    return sum(parts.values()), risk, parts


def run_review(study, workers=4):
    span = (study["train"][0], study["test"][1])
    jobs = [(t, study["test"], span) for t in study["teams"]]
    with ProcessPoolExecutor(workers) as ex:
        rows = list(ex.map(review_team, jobs))
    for r in rows:
        r["score"], r["risk"], r["parts"] = grade(r)
    return {"made": datetime.now(BKK).strftime("%Y-%m-%d %H:%M"), "test": study["test"], "teams": rows}
