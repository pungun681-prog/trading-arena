"""Test of the "Buy Sell Signal" indicator the user supplied (EMA 5/13 cross, candle confirmation,
SL = signal candle extreme -/+ 0.5 ATR, TP = 3R, reversed by the opposite signal). Gold, weekends removed.
usage: python -m arena.ema_signal_test paxg_15m_4y.json paxg_5m.json
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import product

from . import daytrade_lab as L
from .indicator_lab import atr, ema


def agg(q, ms):
    d = {k: [] for k in "tohlc"}
    for i, t in enumerate(q["t"]):
        k = t // ms * ms
        if not d["t"] or d["t"][-1] != k:
            for a, v in (("t", k), ("o", q["o"][i]), ("h", q["h"][i]), ("l", q["l"][i]), ("c", q["c"][i])):
                d[a].append(v)
        else:
            d["h"][-1] = max(d["h"][-1], q["h"][i])
            d["l"][-1] = min(d["l"][-1], q["l"][i])
            d["c"][-1] = q["c"][i]
    return d


def sim(d, fast=5, slow=13, sl=0.5, rr=3.0, trend=0, cost=0.35, tp_first=False):
    o, h, l, c = (d[k] for k in "ohlc")
    f, s, A = ema(c, fast), ema(c, slow), atr(h, l, c, 14)
    T = ema(c, trend) if trend else None
    out, pos = [], 0
    for i in range(max(210, trend), len(c) - 1):
        if pos:
            hs = l[i] <= st if pos > 0 else h[i] >= st
            ht = tp is not None and (h[i] >= tp if pos > 0 else l[i] <= tp)
            x = None
            if ht and (tp_first or not hs):
                x = tp
            elif hs:
                x = min(st, o[i]) if pos > 0 else max(st, o[i])
            if x is not None:
                out.append((i0, (x - e) * pos - cost, ((x - e) * pos - cost) / R))
                pos = 0
        up, was = f[i] > s[i], f[i - 1] > s[i - 1]
        g = 1 if up and not was and c[i] > o[i] else -1 if was and not up and c[i] < o[i] else 0
        if g and g != pos:
            if pos:
                out.append((i0, (o[i + 1] - e) * pos - cost, ((o[i + 1] - e) * pos - cost) / R))
                pos = 0
            if T and (c[i] > T[i]) != (g > 0):
                continue
            st = l[i] - sl * A[i] if g > 0 else h[i] + sl * A[i]
            R = abs(c[i] - st)
            tp = c[i] + g * R * rr if rr else None
            pos, e, i0 = g, o[i + 1], i
    return out


def line(d, tr, parts):
    a, b = d["t"][0], d["t"][-1]
    per = [[] for _ in range(parts)]
    for x in tr:
        per[min(parts - 1, int((d["t"][x[0]] - a) * parts / (b - a + 1)))].append(x)
    s = L.stats(tr)
    return (f"n{s['n']:5d} win{100*s['win']:3.0f}% net{s['net']:+7.0f} PF{s['pf']:.2f} dd{s['dd']:5.0f} t{s['t']:+.1f} | "
            + " ".join(f"{L.stats(p)['net']:+.0f}" for p in per)), [L.stats(p) for p in per]


def grid(args):
    path, tf, ms = args
    d = agg(L.load(path), ms)
    rows = []
    for fs, sl, rr, tr in product([(5, 13), (9, 21), (20, 50), (20, 100)], [0.5, 1.5, 3.0], [1, 2, 3, 0], [0, 200]):
        r = sim(d, *fs, sl, rr, tr)
        txt, per = line(d, r, 4)
        rows.append(((tf, fs, sl, rr, tr), txt, per))
    return rows


if __name__ == "__main__":
    p15, p5 = sys.argv[1:3]
    q15 = L.load(p15)
    print("== exactly as supplied")
    for tf, d, n in (("5m", L.load(p5), 2), ("15m", q15, 4), ("1h", agg(q15, 3_600_000), 4), ("4h", agg(q15, 14_400_000), 4)):
        print(tf, "real   ", line(d, sim(d), n)[0])
        print(tf, "no cost", line(d, sim(d, cost=0, tp_first=True), n)[0])
    with ProcessPoolExecutor(3) as ex:
        rows = [r for x in ex.map(grid, [(p15, "15m", 900_000), (p15, "1h", 3_600_000), (p15, "4h", 14_400_000)]) for r in x]
    print("== tuned versions:", len(rows), "tried; positive in all 4 years:", sum(all(p["net"] > 0 for p in r[2]) for r in rows))
    score = lambda r, ys: min(r[2][y]["avgR"] if r[2][y]["n"] >= 15 else -9 for y in ys)
    print("-- top 8 by the worse of years 1-2 (years 3-4 not used to rank)")
    for r in sorted(rows, key=lambda r: -score(r, (0, 1)))[:8]:
        print(r[0], r[1])
    print("-- by setting group: share profitable in years 3+4 / mean net")
    for idx, nm in ((0, "tf"), (1, "ema"), (2, "sl"), (3, "rr"), (4, "trend")):
        for v in sorted({r[0][idx] for r in rows}, key=str):
            g = [r[2][2]["net"] + r[2][3]["net"] for r in rows if r[0][idx] == v]
            g0 = [r[2][0]["net"] + r[2][1]["net"] for r in rows if r[0][idx] == v]
            print(f"  {nm}={v}: y1-2 {sum(x>0 for x in g0)/len(g0):.0%} mean{sum(g0)/len(g0):+.0f} | y3-4 {sum(x>0 for x in g)/len(g):.0%} mean{sum(g)/len(g):+.0f}")
