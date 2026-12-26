"""Day-trade lab: short-term gold strategy families, every position closed the same day.

Selection is kept honest with three separate periods:
  TRAIN (first 2 years)  -> picks the settings of each family
  VALID (year 3)         -> picks which family wins
  FINAL (year 4)         -> only reported, never used to choose anything
Weekend candles are removed (PAXG trades 24/7, real gold does not). $0.35/oz cost per trade,
entry at the next candle's open, stop counted first when a candle touches both stop and target.

Ideas (logic read from public repositories and papers, rewritten here):
  asia_break / ny_orb  opening range breakout       asia_sweep  false break of the Asian range (ICT style)
  zrev                 Z-score mean reversion (MT5-Automation-Labs/mt5-gold-scalper-ea, MIT)
  fvg                  fair value gap + EMA trend (foeed/FvgGold-EA, MIT)
  rsi2                 Connors pullback in trend    vol_break   Larry Williams volatility breakout
  rf_day               Range Filter, flat at night  asia_drift  long during Asian hours (documented drift)
"""
import json
import sys
from datetime import datetime, timezone
from itertools import product
from zoneinfo import ZoneInfo

from .indicator_lab import adx, atr, ema, range_filter, rma, sma

COST = 0.35
FLAT_HOUR = 21                       # UTC: everything closed by here
NY = ZoneInfo("America/New_York")


def load(path):
    raw = json.load(open(path))
    keep = []
    for x in raw:
        w = datetime.fromtimestamp(x["t"] / 1000, timezone.utc)
        if w.weekday() == 5 or (w.weekday() == 4 and w.hour >= 21) or (w.weekday() == 6 and w.hour < 22):
            continue
        keep.append(x)
    d = {k: [x[k] for x in keep] for k in ("t", "o", "h", "l", "c")}
    dt = [datetime.fromtimestamp(t / 1000, timezone.utc) for t in d["t"]]
    d["hr"] = [x.hour + x.minute / 60 for x in dt]
    d["day"] = [(t + 3 * 3_600_000) // 86_400_000 for t in d["t"]]      # trading day starts 21:00 UTC
    ny = [x.astimezone(NY) for x in dt]
    d["ny"] = [x.hour + x.minute / 60 for x in ny]
    d["atr"] = atr(d["h"], d["l"], d["c"], 14)
    d["adx"] = adx(d["h"], d["l"], d["c"])
    d["e200"], d["e800"] = ema(d["c"], 200), ema(d["c"], 800)
    return d


# Each strategy returns {i: (direction, stop distance, target distance or None, last hour)}, decided at close of i.
def _range_break(d, clock, a, b, end, rr, stop, fade):
    out, day, hi, lo, done, xh, xl = {}, None, None, None, False, None, None
    for i in range(len(d["c"])):
        if d["day"][i] != day:
            day, hi, lo, done, xh, xl = d["day"][i], None, None, False, None, None
        u, c, A = clock[i], d["c"][i], d["atr"][i]
        if a <= u < b:
            hi = d["h"][i] if hi is None else max(hi, d["h"][i])
            lo = d["l"][i] if lo is None else min(lo, d["l"][i])
        elif hi is not None and b <= u < end and not done and A:
            w = hi - lo
            if w < A:
                continue
            if not fade:
                s = 1 if c > hi else -1 if c < lo else 0
                if s:
                    dist = w * stop
                    out[i] = (s, dist, dist * rr if rr else None, FLAT_HOUR)
                    done = True
            else:
                if d["h"][i] > hi:
                    xh = max(xh or 0, d["h"][i])
                if d["l"][i] < lo:
                    xl = min(xl or 1e9, d["l"][i])
                s = -1 if xh and c < hi else 1 if xl and c > lo else 0
                if s:
                    dist = abs((xh if s < 0 else xl) - c) + stop * A
                    out[i] = (s, dist, dist * rr if rr else None, FLAT_HOUR)
                    done = True
    return out


def asia_break(d, rr, stop):
    return _range_break(d, d["hr"], 0, 7, 13, rr, stop, False)


def ny_orb(d, length, rr, stop):
    return _range_break(d, d["ny"], 9.5, 9.5 + length, 13, rr, stop, False)


def asia_sweep(d, rr, stop):
    return _range_break(d, d["hr"], 0, 7, 16, rr, stop, True)


def zrev(d, n, z, sl):
    c, m = d["c"], sma(d["c"], n)
    m2 = sma([x * x for x in c], n)
    out = {}
    for i in range(n, len(c)):
        sd = max(m2[i] - m[i] ** 2, 0) ** .5
        if sd < COST or not 7 <= d["hr"][i] < 20 or (d["adx"][i] or 99) > 22:
            continue
        q = (c[i] - m[i]) / sd
        gap = abs(c[i] - m[i])
        if gap < 4 * COST:
            continue
        if q < -z and c[i] > c[i - 1]:
            out[i] = (1, sl * d["atr"][i], gap, FLAT_HOUR)
        elif q > z and c[i] < c[i - 1]:
            out[i] = (-1, sl * d["atr"][i], gap, FLAT_HOUR)
    return out


def fvg(d, gap, rr):
    h, l, c, A = d["h"], d["l"], d["c"], d["atr"]
    out, zones = {}, []
    for i in range(800, len(c)):
        up = d["e200"][i] > d["e800"][i]
        zones = [z for z in zones if i - z[3] < 48 and (c[i] > z[1] if z[0] > 0 else c[i] < z[2])]
        if 7 <= d["hr"][i] < 17:
            for z in zones:
                if (z[0] > 0) == up and (l[i] <= z[2] if z[0] > 0 else h[i] >= z[1]):
                    dist = (c[i] - z[1] if z[0] > 0 else z[2] - c[i]) + 0.5 * A[i]
                    out[i] = (z[0], dist, dist * rr, FLAT_HOUR)
                    zones.remove(z)
                    break
        if l[i] - h[i - 2] > gap * A[i]:
            zones.append((1, h[i - 2], l[i], i))
        elif l[i - 2] - h[i] > gap * A[i]:
            zones.append((-1, h[i], l[i - 2], i))
    return out


def rsi2(d, lvl, sl, tp):
    c = d["c"]
    up = rma([0.0] + [max(c[i] - c[i - 1], 0) for i in range(1, len(c))], 2)
    dn = rma([0.0] + [max(c[i - 1] - c[i], 0) for i in range(1, len(c))], 2)
    out = {}
    for i in range(800, len(c)):
        if not 7 <= d["hr"][i] < 19:
            continue
        r = 100 * up[i] / max(up[i] + dn[i], 1e-9)
        A = d["atr"][i]
        if c[i] > d["e200"][i] > d["e800"][i] and r < lvl:
            out[i] = (1, sl * A, tp * A, FLAT_HOUR)
        elif c[i] < d["e200"][i] < d["e800"][i] and r > 100 - lvl:
            out[i] = (-1, sl * A, tp * A, FLAT_HOUR)
    return out


def vol_break(d, k, stop):
    out, day, o, hi, lo, prev, done = {}, None, None, None, None, None, False
    for i in range(len(d["c"])):
        if d["day"][i] != day:
            if day is not None:
                prev = hi - lo
            day, o, hi, lo, done = d["day"][i], d["o"][i], d["h"][i], d["l"][i], False
        hi, lo = max(hi, d["h"][i]), min(lo, d["l"][i])
        if prev and not done and d["hr"][i] < 18:
            m = d["c"][i] - o
            if abs(m) > k * prev:
                out[i] = (1 if m > 0 else -1, stop * prev, None, FLAT_HOUR)
                done = True
    return out


def rf_day(d, per, mult):
    s = range_filter(d, per, mult)
    return {i: (s[i], 4 * d["atr"][i], None, FLAT_HOUR) for i in range(1, len(s))
            if s[i] and s[i] != s[i - 1] and d["atr"][i] and (d["hr"][i] < 19 or d["hr"][i] >= 22)}


def asia_drift(d, start, end):
    return {i: (1, 8 * d["atr"][i], None, end) for i in range(len(d["c"]))
            if d["hr"][i] == start and d["atr"][i]}


FAMILIES = {
    "asia_break": (asia_break, {"rr": [0, 1, 2, 3], "stop": [0.5, 1.0]}),
    "ny_orb": (ny_orb, {"length": [0.25, 0.5, 1.0], "rr": [0, 1, 2], "stop": [0.5, 1.0]}),
    "asia_sweep": (asia_sweep, {"rr": [0, 1, 2, 3], "stop": [0.25, 1.0]}),
    "zrev": (zrev, {"n": [20, 50], "z": [2.0, 2.4], "sl": [2.5, 4.0]}),
    "fvg": (fvg, {"gap": [0.2, 0.5], "rr": [1.0, 1.5, 2.0]}),
    "rsi2": (rsi2, {"lvl": [5, 10], "sl": [2.0, 4.0], "tp": [1.0, 2.0]}),
    "vol_break": (vol_break, {"k": [0.3, 0.5, 0.7], "stop": [0.5, 1.0]}),
    "rf_day": (rf_day, {"per": [50, 100], "mult": [3.0, 4.0, 6.0]}),
    "asia_drift": (asia_drift, {"start": [22, 0], "end": [7, 13]}),
}


def trades(d, sig, flip=False):
    """One position at a time. Returns [(entry index, $ per oz after cost, R)]."""
    o, h, l, c, out, n = d["o"], d["h"], d["l"], d["c"], [], len(d["c"])
    busy = -1
    for i in sorted(sig):
        if i <= busy or i + 1 >= n or d["day"][i + 1] != d["day"][i]:
            continue
        s, sd, td, last = sig[i]
        e = o[i + 1]
        stop, tp = e - s * sd, (e + s * td if td else None)
        j = i + 1
        while True:
            if (l[j] <= stop) if s > 0 else (h[j] >= stop):
                x = min(stop, o[j]) if s > 0 else max(stop, o[j])       # a gap fills at the worse open
                break
            if tp is not None and ((h[j] >= tp) if s > 0 else (l[j] <= tp)):
                x = tp
                break
            nxt = j + 1
            if nxt >= n or d["day"][nxt] != d["day"][i] or (d["hr"][nxt] >= last and d["hr"][nxt] < 21):
                x = c[j]
                break
            if flip and nxt < n and j in sig and sig[j][0] == -s:
                x = c[j]
                break
            j += 1
        busy = j - 1 if flip else j
        r = (x - e) * s - COST
        out.append((i, r, r / sd))
    return out


def stats(tr):
    if not tr:
        return {"n": 0, "win": 0, "net": 0, "pf": 0, "avgR": 0, "dd": 0, "t": 0}
    p = [x[1] for x in tr]
    R = [x[2] for x in tr]
    eq = peak = dd = 0
    for v in p:
        eq += v
        peak = max(peak, eq)
        dd = max(dd, peak - eq)
    m = sum(R) / len(R)
    sdv = (sum((x - m) ** 2 for x in R) / max(len(R) - 1, 1)) ** .5
    gl = -sum(v for v in p if v < 0)
    return {"n": len(p), "win": sum(v > 0 for v in p) / len(p), "net": sum(p),
            "pf": sum(v for v in p if v > 0) / gl if gl else 0, "avgR": m, "dd": dd,
            "t": m / (sdv / len(R) ** .5) if sdv else 0}


def run(path):
    d = load(path)
    t0, t1 = d["t"][0], d["t"][-1]
    cut = [t0 + (t1 - t0) * k // 4 for k in (2, 3)]
    rows = []
    for name, (fn, grid) in FAMILIES.items():
        res = []
        for combo in product(*grid.values()):
            tr = trades(d, fn(d, *combo), flip=name == "rf_day")
            seg = ([x for x in tr if d["t"][x[0]] < cut[0]],
                   [x for x in tr if cut[0] <= d["t"][x[0]] < cut[1]],
                   [x for x in tr if d["t"][x[0]] >= cut[1]])
            res.append((dict(zip(grid, combo)), [stats(s) for s in seg]))
        best = max(res, key=lambda r: r[1][0]["avgR"])
        rows.append({"family": name, "params": best[0], "train": best[1][0], "valid": best[1][1], "final": best[1][2],
                     "tried": len(res), "positive_all3": sum(all(s["net"] > 0 for s in r[1]) for r in res),
                     "max_win_any": max(r[1][k]["win"] for r in res for k in range(3))})
    rows.sort(key=lambda r: -r["valid"]["avgR"])
    return rows


if __name__ == "__main__":
    rows = run(sys.argv[1])
    json.dump(rows, open(sys.argv[2], "w"), indent=1)
    for r in rows:
        print(f'{r["family"]:11s} {r["params"]}  positive in all 3 periods: {r["positive_all3"]}/{r["tried"]}')
        for k in ("train", "valid", "final"):
            s = r[k]
            print(f'   {k:5s} n{s["n"]:5d} win{100*s["win"]:4.0f}% net${s["net"]:+7.0f} PF{s["pf"]:.2f} '
                  f'avgR{s["avgR"]:+.3f} t{s["t"]:+.1f} dd${s["dd"]:.0f}')
