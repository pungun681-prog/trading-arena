"""Market data: Binance public klines (no API key), or synthetic candles for offline tests."""
import json
import math
import random
import time
import urllib.request

BASE = "https://data-api.binance.vision/api/v3/klines"
TF_MS = {"1h": 3_600_000, "4h": 14_400_000}


def fetch_klines(symbol, tf, start_ms=None, end_ms=None):
    """Closed candles only, as dicts {t, o, h, l, c}. Paginates from start_ms."""
    out, now = [], int(time.time() * 1000)
    end_ms = end_ms or now
    cursor = start_ms
    while True:
        url = f"{BASE}?symbol={symbol}&interval={tf}&limit=1000"
        if cursor is not None:
            url += f"&startTime={cursor}"
        url += f"&endTime={end_ms}"
        for attempt in range(4):
            try:
                with urllib.request.urlopen(url, timeout=20) as r:
                    rows = json.load(r)
                break
            except Exception:
                if attempt == 3:
                    raise
                time.sleep(2 ** attempt)
        for k in rows:
            if k[6] < now:  # close time passed -> candle closed
                out.append({"t": k[0], "o": float(k[1]), "h": float(k[2]), "l": float(k[3]), "c": float(k[4])})
        if cursor is None or len(rows) < 1000:
            break
        cursor = rows[-1][0] + TF_MS[tf]
        if cursor >= end_ms:
            break
    dedup = {c["t"]: c for c in out}
    return [dedup[t] for t in sorted(dedup)]


def synthetic_klines(symbol, tf, start_ms, end_ms, seed=0):
    """Random-walk candles, for testing without network."""
    rng = random.Random(f"{symbol}-{tf}-{seed}")
    step = TF_MS[tf]
    price = {"BTCUSDT": 60000, "ETHUSDT": 3000, "SOLUSDT": 150, "BNBUSDT": 600, "XRPUSDT": 0.6}.get(symbol, 100)
    vol = 0.008 * math.sqrt(step / 3_600_000)
    out, t, drift = [], start_ms - start_ms % step, 0.0
    while t + step <= end_ms:
        if rng.random() < 0.02:
            drift = rng.gauss(0, vol / 3)
        o = price
        c = o * math.exp(drift + rng.gauss(0, vol))
        h = max(o, c) * (1 + abs(rng.gauss(0, vol / 2)))
        l = min(o, c) * (1 - abs(rng.gauss(0, vol / 2)))
        out.append({"t": t, "o": o, "h": h, "l": l, "c": c})
        price, t = c, t + step
    return out
