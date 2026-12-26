"""Method learned from the video course of the Thai gold trader "โยนเหรียญ" (EP.01-08, EP.10),
watched from video files the user supplied. The lessons are drawn on a whiteboard; the rules
below are our reading of them, made testable. Credit: โยนเหรียญ (video course, EP.01-10).

What the course teaches, and how it is coded here (1-hour gold candles):
- EP01 market structure: swings make HH/HL (up) or LH/LL (down). A swing low that holds = PTB.
- EP03/EP04 key levels and high-quality zones (ZHQ): several old swing levels stacked close
  together make a zone. -> zones = clusters of confirmed swing highs AND lows within zw x ATR.
- EP07/EP08 a zone weakens each time it is used (1st touch ~90%, 3rd ~50%, 5th ~20%), and a
  broken zone flips role (old resistance becomes support). -> a zone counts only with
  qmin..qmax swing points in it; zones below price act as support, above price as resistance,
  whatever they were before.
- EP06 Buy: PTB, rally, then pull back into a KLB zone above the PTB and buy; EP07 Sell mirrors it.
  EP07 confirm: the candle must test the zone and close back out of it (rejection).
  -> buy when the candle's low dips into a support zone and it closes above the zone top,
     optionally only when structure is up (last swing low higher than the one before, or
     price has broken the last swing high = BOS). Sell mirrors.
- EP10 TP/SL: TP at the nearest earlier swing before the next resistance; SL just past the
  zone. -> stop = zone edge -/+ buf x ATR; target = nearest swing on the other side that is at
  least min_tp x ATR away, else tp_atr x ATR.
- Day trading ("วันต่อวัน"): optionally flat at exit_hour UTC.
Not coded: EP02 money management (the arena's own lot rules apply), EP05 liquidity sweeps,
EP09 (the file sent was a copy of EP07).
"""
from . import indicators as ind


def _hour(t):
    return (t // 3_600_000) % 24


def _zones(levels, width, qmin, qmax):
    """Cluster sorted swing levels; keep clusters with qmin..qmax points as (low, high)."""
    out, grp = [], []
    for v in sorted(levels):
        if grp and v - grp[0] > width:
            if qmin <= len(grp) <= qmax:
                out.append((grp[0], grp[-1]))
            grp = []
        grp.append(v)
    if grp and qmin <= len(grp) <= qmax:
        out.append((grp[0], grp[-1]))
    return out


def f_yon(cd, p):
    n = len(cd)
    h = [x["h"] for x in cd]
    l = [x["l"] for x in cd]
    c = [x["c"] for x in cd]
    o = [x["o"] for x in cd]
    t = [x["t"] for x in cd]
    atr = ind.atr(h, l, c, 14)
    k, look = int(p["k"]), int(p["look"])
    qmin, qmax = int(p["qmin"]), int(p["qmax"])
    entry, exit_ = [0] * n, [False] * n
    highs, lows = [], []                 # confirmed swings: (index, price)
    pos, stop, tp = 0, None, None        # our own mirror of the trade, for exits
    for i in range(n):
        j = i - k                        # a swing at j is known once k candles have closed after it
        if j >= k:
            if h[j] == max(h[j - k:i + 1]):
                highs.append((j, h[j]))
            if l[j] == min(l[j - k:i + 1]):
                lows.append((j, l[j]))
        a = atr[i]
        if a is None or i < 1:
            continue
        # ---- exits of the trade we are in
        if pos:
            day_end = p["exit_hour"] < 24 and _hour(t[i]) >= p["exit_hour"]
            hit_stop = l[i] <= stop if pos == 1 else h[i] >= stop
            hit_tp = h[i] >= tp if pos == 1 else l[i] <= tp
            if hit_stop or hit_tp or day_end:
                exit_[i], pos = True, 0
            continue
        if p["exit_hour"] < 24 and _hour(t[i]) >= p["exit_hour"] - 1:
            continue                      # no new trades in the last hour of the day
        hs = [v for (idx, v) in highs if idx >= i - look]
        ls = [v for (idx, v) in lows if idx >= i - look]
        if len(hs) < 2 or len(ls) < 2:
            continue
        zones = _zones(hs + ls, p["zw"] * a, qmin, qmax)
        up = ls[-1] > ls[-2] or c[i] > hs[-1]          # HL held, or BOS above the last swing high
        dn = hs[-1] < hs[-2] or c[i] < ls[-1]
        for lo, hi in zones:
            pad = 0.1 * a
            if p.get("max_touch"):                      # EP07: only fresh zones (1st..max_touch visit)
                last = max([idx for (idx, v) in highs + lows if lo <= v <= hi] or [i])
                visits, inside = 0, False
                for b in range(last + k + 1, i):
                    now_in = l[b] <= hi and h[b] >= lo
                    if now_in and not inside:
                        visits += 1
                    inside = now_in
                if visits >= p["max_touch"]:
                    continue
            if l[i] <= hi + pad and c[i] > hi and c[i] > o[i] and (up or not p["trend"]):
                above = [v for v in hs if v > c[i] + p["min_tp"] * a]
                pos, stop = 1, lo - p["buf"] * a
                tp = min(above) if above else c[i] + p["tp_atr"] * a
                entry[i] = 1
                break
            if h[i] >= lo - pad and c[i] < lo and c[i] < o[i] and (dn or not p["trend"]):
                below = [v for v in ls if v < c[i] - p["min_tp"] * a]
                pos, stop = -1, hi + p["buf"] * a
                tp = max(below) if below else c[i] - p["tp_atr"] * a
                entry[i] = -1
                break
    return {"yon_entry": entry, "yon_exit": exit_}


def s_yon(p, f, i, cur):
    """Enter on our zone-rejection candle; leave when our own stop, target or day end is hit."""
    if cur and f["yon_exit"][i]:
        return 0
    if not cur and f["yon_entry"][i]:
        return f["yon_entry"][i]
    return cur


YON = {
    "yon_zone": {"name": "โซนโยนเหรียญ", "by": "โยนเหรียญ (คอร์สวิดีโอ EP.01-10)",
                 "source": "วิดีโอคอร์สที่ผู้ใช้ส่งให้ (EP.01-08, EP.10)", "license": "เรียนจากวิดีโอ ไม่ได้คัดลอกโค้ด",
                 "idea": "รวมจุดกลับตัวเก่าที่ซ้อนกันเป็นโซน (ZHQ) ใช้โซนที่ยังไม่ช้ำ รอราคาจิ้มโซนแล้วปิดกลับ (confirm) "
                         "เข้าตามโครงสร้าง (PTB/BOS) TP ที่ swing ก่อนหน้า SL หลังโซน",
                 "ranges": {"k": (2, 5, True), "look": (120, 480, True), "zw": (0.3, 1.2, False),
                            "qmin": (2, 3, True), "qmax": (3, 6, True), "trend": (1, 1, True),
                            "buf": (0.1, 0.8, False), "min_tp": (0.5, 2.0, False), "tp_atr": (1.5, 4.0, False),
                            "exit_hour": (20, 24, True), "max_touch": (1, 3, True)},
                 "features": f_yon, "signal": s_yon, "tf": ["1h"]},
}
