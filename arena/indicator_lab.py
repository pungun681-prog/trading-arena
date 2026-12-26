"""Indicator lab: popular open-source TradingView indicators, rewritten from their published logic
(read, never run), tested alone and with filters on 2 years of gold (PAXG as the XAUUSD proxy).

Fair test: for every indicator x filter x timeframe, parameters are chosen on YEAR 1 only, then the
chosen setting is scored on YEAR 2, which it never saw. Every trade pays $0.35/oz (spread+slippage).
Orders fill at the NEXT candle's open, so nothing peeks into the future.

Sources (logic only):
- SuperTrend, Chandelier Exit, NRTR, Parabolic SAR: everget/tradingview-pinescript-indicators (GPL-3.0)
- UT Bot Alerts (QuantNomad / Yo_adriiiiaan), Range Filter (DonovanWall / guikroth), SSL Channel (ErwinBeckers):
  public TradingView scripts, formulas as published
- Donchian, Hull MA, EMA cross, MACD, Volatility System: classic public-domain formulas
"""
import json
import sys
from itertools import product

COST = 0.35


# ------------------------------------------------------------------ helpers
def rma(x, n):
    out, a = [None] * len(x), None
    for i, v in enumerate(x):
        if i == n - 1:
            a = sum(x[:n]) / n
        elif i >= n:
            a = (a * (n - 1) + v) / n
        out[i] = a
    return out


def ema(x, n):
    out, a, k = [None] * len(x), None, 2 / (n + 1)
    for i, v in enumerate(x):
        if v is None:
            continue
        a = v if a is None else a + k * (v - a)
        out[i] = a
    return out


def sma(x, n):
    out, s = [None] * len(x), 0.0
    for i, v in enumerate(x):
        s += v
        if i >= n:
            s -= x[i - n]
        if i >= n - 1:
            out[i] = s / n
    return out


def wma(x, n):
    out, d = [None] * len(x), n * (n + 1) / 2
    for i in range(n - 1, len(x)):
        if None in x[i - n + 1:i + 1]:
            continue
        out[i] = sum(x[i - n + 1 + j] * (j + 1) for j in range(n)) / d
    return out


def atr(h, l, c, n):
    tr = [h[0] - l[0]] + [max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1])) for i in range(1, len(c))]
    return rma(tr, n)


def adx(h, l, c, n=14):
    pdm, ndm = [0.0], [0.0]
    for i in range(1, len(c)):
        u, d = h[i] - h[i - 1], l[i - 1] - l[i]
        pdm.append(u if u > d and u > 0 else 0.0)
        ndm.append(d if d > u and d > 0 else 0.0)
    a, p, m = atr(h, l, c, n), rma(pdm, n), rma(ndm, n)
    dx = [0.0 if a[i] in (None, 0) or p[i] is None else
          100 * abs(p[i] - m[i]) / max(p[i] + m[i], 1e-9) for i in range(len(c))]
    return rma(dx, n)


# ------------------------------------------------------------------ indicators -> direction (+1 / -1 / 0)
def supertrend(d, n, mult):
    h, l, c = d["h"], d["l"], d["c"]
    a = atr(h, l, c, n)
    out, ls, ss, dr = [0] * len(c), None, None, 1
    for i in range(len(c)):
        if a[i] is None:
            continue
        src = (h[i] + l[i]) / 2
        nl, ns = src - mult * a[i], src + mult * a[i]
        pl, ps = (ls if ls is not None else nl), (ss if ss is not None else ns)
        ls = max(nl, pl) if c[i - 1] > pl else nl
        ss = min(ns, ps) if c[i - 1] < ps else ns
        dr = 1 if dr == -1 and c[i] > ps else -1 if dr == 1 and c[i] < pl else dr
        out[i] = dr
    return out


def chandelier(d, n, mult):
    h, l, c = d["h"], d["l"], d["c"]
    a = atr(h, l, c, n)
    out, ls, ss, dr = [0] * len(c), None, None, 1
    for i in range(n, len(c)):
        if a[i] is None:
            continue
        nl = max(c[i - n + 1:i + 1]) - mult * a[i]
        ns = min(c[i - n + 1:i + 1]) + mult * a[i]
        pl, ps = (ls if ls is not None else nl), (ss if ss is not None else ns)
        ls = max(nl, pl) if c[i - 1] > pl else nl
        ss = min(ns, ps) if c[i - 1] < ps else ns
        dr = 1 if c[i] > ps else -1 if c[i] < pl else dr
        out[i] = dr
    return out


def utbot(d, n, key):
    h, l, c = d["h"], d["l"], d["c"]
    a = atr(h, l, c, n)
    out, st, dr = [0] * len(c), None, 0
    for i in range(1, len(c)):
        if a[i] is None:
            continue
        loss = key * a[i]
        p = st if st is not None else c[i] - loss
        if c[i] > p and c[i - 1] > p:
            st = max(p, c[i] - loss)
        elif c[i] < p and c[i - 1] < p:
            st = min(p, c[i] + loss)
        else:
            st = c[i] - loss if c[i] > p else c[i] + loss
        if c[i] > st and c[i - 1] <= p:
            dr = 1
        elif c[i] < st and c[i - 1] >= p:
            dr = -1
        out[i] = dr
    return out


def range_filter(d, per, mult):
    c = d["c"]
    diff = [0.0] + [abs(c[i] - c[i - 1]) for i in range(1, len(c))]
    sm = ema(ema(diff, per), per * 2 - 1)
    out, f, dr = [0] * len(c), None, 0
    for i in range(len(c)):
        if sm[i] is None:
            continue
        r = sm[i] * mult
        pf = f if f is not None else c[i]
        f = max(pf, c[i] - r) if c[i] > pf else min(pf, c[i] + r)
        if f > pf:
            dr = 1
        elif f < pf:
            dr = -1
        out[i] = dr if (dr == 1 and c[i] > f) or (dr == -1 and c[i] < f) else out[i - 1]
    return out


def nrtr(d, pct):
    c = d["c"]
    out, tr, hp, lp = [0] * len(c), 1, c[0], c[0]
    for i in range(len(c)):
        if tr >= 0:
            hp = max(hp, c[i])
            if c[i] <= hp * (1 - pct / 100):
                tr, lp = -1, c[i]
        else:
            lp = min(lp, c[i])
            if c[i] >= lp * (1 + pct / 100):
                tr, hp = 1, c[i]
        out[i] = tr
    return out


def psar(d, step, mx):
    h, l = d["h"], d["l"]
    out = [0] * len(h)
    up, sar, ep, af = True, l[0], h[0], step
    for i in range(1, len(h)):
        sar = sar + af * (ep - sar)
        if up:
            sar = min(sar, l[i - 1], l[i - 2] if i > 1 else l[i - 1])
            if l[i] < sar:
                up, sar, ep, af = False, ep, l[i], step
            elif h[i] > ep:
                ep, af = h[i], min(af + step, mx)
        else:
            sar = max(sar, h[i - 1], h[i - 2] if i > 1 else h[i - 1])
            if h[i] > sar:
                up, sar, ep, af = True, ep, h[i], step
            elif l[i] < ep:
                ep, af = l[i], min(af + step, mx)
        out[i] = 1 if up else -1
    return out


def ssl(d, n):
    h, l, c = d["h"], d["l"], d["c"]
    sh, sl = sma(h, n), sma(l, n)
    out, dr = [0] * len(c), 0
    for i in range(len(c)):
        if sh[i] is None:
            continue
        dr = 1 if c[i] > sh[i] else -1 if c[i] < sl[i] else dr
        out[i] = dr
    return out


def donchian(d, n):
    h, l, c = d["h"], d["l"], d["c"]
    out, dr = [0] * len(c), 0
    for i in range(n, len(c)):
        if c[i] > max(h[i - n:i]):
            dr = 1
        elif c[i] < min(l[i - n:i]):
            dr = -1
        out[i] = dr
    return out


def hull(d, n):
    c = d["c"]
    w1, w2 = wma(c, n // 2), wma(c, n)
    raw = [None if a is None or b is None else 2 * a - b for a, b in zip(w1, w2)]
    first = next(i for i, v in enumerate(raw) if v is not None)
    hm = [None] * first + wma(raw[first:], max(2, int(n ** 0.5)))
    return [0 if i == 0 or hm[i] is None or hm[i - 1] is None else (1 if hm[i] > hm[i - 1] else -1) for i in range(len(c))]


def ema_cross(d, f, s):
    a, b = ema(d["c"], f), ema(d["c"], s)
    return [1 if a[i] > b[i] else -1 for i in range(len(a))]


def macd(d, f, s):
    a, b = ema(d["c"], f), ema(d["c"], s)
    line = [x - y for x, y in zip(a, b)]
    sig = ema(line, 9)
    return [1 if line[i] > sig[i] else -1 for i in range(len(line))]


def volsys(d, n, mult):
    h, l, c = d["h"], d["l"], d["c"]
    a = atr(h, l, c, 14)
    out, dr = [0] * len(c), 0
    for i in range(n + 1, len(c)):
        if a[i - 1] is None:
            continue
        mv = c[i] - c[i - n]
        if mv > mult * a[i - 1]:
            dr = 1
        elif mv < -mult * a[i - 1]:
            dr = -1
        out[i] = dr
    return out


INDICATORS = {
    "SuperTrend": (supertrend, {"n": [10, 14, 22], "mult": [2.0, 3.0, 4.0]}),
    "Chandelier Exit": (chandelier, {"n": [14, 22], "mult": [2.0, 3.0, 4.0]}),
    "UT Bot": (utbot, {"n": [10, 14], "key": [1.0, 2.0, 3.0]}),
    "Range Filter": (range_filter, {"per": [50, 100], "mult": [2.0, 3.0, 4.0]}),
    "NRTR": (nrtr, {"pct": [0.5, 1.0, 2.0]}),
    "Parabolic SAR": (psar, {"step": [0.01, 0.02], "mx": [0.1, 0.2]}),
    "SSL Channel": (ssl, {"n": [10, 20, 50]}),
    "Donchian": (donchian, {"n": [20, 55, 100]}),
    "Hull MA": (hull, {"n": [20, 55, 100]}),
    "EMA cross": (ema_cross, {"f": [9, 20], "s": [50, 100, 200]}),
    "MACD": (macd, {"f": [12], "s": [26]}),
    "Volatility System": (volsys, {"n": [2, 3, 5], "mult": [2.0, 3.0]}),
}


# ------------------------------------------------------------------ filters
def make_filters(d, d4):
    c, h, l, t = d["c"], d["h"], d["l"], d["t"]
    e200 = ema(c, 200)
    ax = adx(h, l, c)
    st4 = supertrend(d4, 10, 3.0)           # 4-hour trend, known only after each 4h candle closes
    idx4, j, htf = [], 0, []
    for ti in t:
        while j + 1 < len(d4["t"]) and d4["t"][j + 1] + 4 * 3_600_000 <= ti + 1:
            j += 1
        htf.append(st4[j] if d4["t"][j] + 4 * 3_600_000 <= ti + 1 else 0)
    hour = [(x // 3_600_000) % 24 for x in t]
    return {
        "none": lambda i, s: True,
        "EMA200": lambda i, s: e200[i] is not None and (c[i] > e200[i]) == (s > 0),
        "ADX>20": lambda i, s: ax[i] is not None and ax[i] > 20,
        "London+NY": lambda i, s: 7 <= hour[i] < 20,
        "4H trend": lambda i, s: htf[i] == s,
    }


# ------------------------------------------------------------------ simulator
def simulate(d, sig, flt, a, b):
    """Trade sig (with filter) on candles a..b-1; fills at next open; returns stats."""
    o, c = d["o"], d["c"]
    pos, entry, pnl, eq, peak, dd, n, wins, gw, gl = 0, 0.0, 0.0, 0.0, 0.0, 0.0, 0, 0, 0.0, 0.0
    for i in range(a, b - 1):
        s = sig[i]
        want = s if s != 0 and flt(i, s) else 0
        if pos and want != pos:
            r = (o[i + 1] - entry) * pos - COST
            pnl += r
            n += 1
            wins += r > 0
            gw += max(r, 0)
            gl += max(-r, 0)
            pos = 0
        if not pos and want:
            pos, entry = want, o[i + 1]
        eq = pnl + ((c[i] - entry) * pos if pos else 0)
        peak = max(peak, eq)
        dd = max(dd, peak - eq)
    if pos:
        r = (c[b - 1] - entry) * pos - COST
        pnl += r
        n += 1
        wins += r > 0
        gw += max(r, 0)
        gl += max(-r, 0)
    return {"net": pnl, "n": n, "win": wins / n if n else 0, "pf": gw / gl if gl else 0, "dd": dd}


def to4h(d):
    out = {"t": [], "o": [], "h": [], "l": [], "c": []}
    for i, t in enumerate(d["t"]):
        k = t // (4 * 3_600_000) * 4 * 3_600_000
        if not out["t"] or out["t"][-1] != k:
            for key, v in (("t", k), ("o", d["o"][i]), ("h", d["h"][i]), ("l", d["l"][i]), ("c", d["c"][i])):
                out[key].append(v)
        else:
            out["h"][-1] = max(out["h"][-1], d["h"][i])
            out["l"][-1] = min(out["l"][-1], d["l"][i])
            out["c"][-1] = d["c"][i]
    return out


def run(path, path1h, tf):
    raw = json.load(open(path))
    d = {k: [x[k] for x in raw] for k in ("t", "o", "h", "l", "c")}
    r1 = json.load(open(path1h))
    d4 = to4h({k: [x[k] for x in r1] for k in ("t", "o", "h", "l", "c")})
    flts = make_filters(d, d4)
    n = len(d["c"])
    mid = next(i for i, t in enumerate(d["t"]) if t >= d["t"][0] + (d["t"][-1] - d["t"][0]) // 2)
    rows = []
    for name, (fn, grid) in INDICATORS.items():
        keys = list(grid)
        sigs = {combo: fn(d, *combo) for combo in product(*[grid[k] for k in keys])}
        for fname, flt in flts.items():
            res = [(combo, simulate(d, s, flt, 300, mid), simulate(d, s, flt, mid, n)) for combo, s in sigs.items()]
            ok = [r for r in res if r[1]["n"] >= 20] or res
            combo, y1, y2 = max(ok, key=lambda r: r[1]["net"])
            robust = sum(r[2]["net"] > 0 for r in res) / len(res)
            rows.append({"tf": tf, "indicator": name, "filter": fname,
                         "params": dict(zip(keys, combo)), "year1": y1, "year2": y2, "robust": robust})
    return rows


if __name__ == "__main__":
    out = []
    for tf in sys.argv[3:]:
        out += run(f"{sys.argv[1]}/paxg_{tf}.json", f"{sys.argv[1]}/paxg_1h.json", tf)
    json.dump(out, open(sys.argv[2], "w"), indent=1)
    out.sort(key=lambda r: -r["year2"]["net"])
    for r in out[:25]:
        print(f'{r["tf"]:4s} {r["indicator"]:18s} {r["filter"]:10s} y1 ${r["year1"]["net"]:+7.0f} '
              f'y2 ${r["year2"]["net"]:+7.0f} PF{r["year2"]["pf"]:.2f} n{r["year2"]["n"]:4d} '
              f'win{100*r["year2"]["win"]:3.0f}% dd${r["year2"]["dd"]:5.0f} robust{100*r["robust"]:3.0f}% {r["params"]}')
