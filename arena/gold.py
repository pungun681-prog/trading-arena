"""Gold (XAUUSD) traded like a forex CFD account in US dollars.

Prices come from PAXGUSDT on Binance (a token backed 1:1 by an ounce of gold, so it tracks
XAUUSD closely). Candles from Friday 22:00 to Sunday 22:00 UTC are dropped, because the forex
gold market is closed then.

Account rules (edit GOLD or the "gold" block of config.json):
- 1 lot = 100 oz. 0.01 lot: gold +1 USD -> +1 USD profit. Lot size 0.01 to max_lot (0.05).
- Spread and slippage are paid on every open and close; swap is charged each night.
- Margin = lots x 100 oz x price / broker leverage. When equity falls to stop-out level x margin,
  the broker closes the position. When the balance can no longer pay the margin of 0.01 lot,
  the team is bust (เจ๊ง).
"""
import math
from datetime import datetime, timezone

GOLD = {
    "symbol": "PAXGUSDT",
    "usd_thb": 1.0,              # account currency is USD (set e.g. 33.0 to keep the account in baht)
    "oz_per_lot": 100,
    "min_lot": 0.01,
    "max_lot": 0.05,             # the user's limit
    "spread_usd": 0.30,          # per oz, typical XAUUSD retail spread
    "slippage_usd": 0.05,        # per oz, each fill
    "swap_usd_per_lot_night": -6.0,
    "broker_leverage": 100,      # 1:100
    "stopout_level": 0.5,        # margin level 50% -> forced close
}


def is_forex_open(t_ms):
    d = datetime.fromtimestamp(t_ms / 1000, timezone.utc)
    wd, h = d.weekday(), d.hour  # Mon=0 .. Sun=6
    if wd == 5:
        return False
    if wd == 4 and h >= 22:
        return False
    if wd == 6 and h < 22:
        return False
    return True


def forex_hours(candles):
    return [c for c in candles if is_forex_open(c["t"])]


def _cost(g=GOLD):
    return g["spread_usd"] / 2 + g["slippage_usd"]


def margin_thb(lots, price, g=GOLD):
    return lots * g["oz_per_lot"] * price / g["broker_leverage"] * g["usd_thb"]


def floating_thb(pos, price, g=GOLD):
    exit_px = price - pos["dir"] * _cost(g)
    return (exit_px - pos["entry"]) * pos["dir"] * pos["lots"] * g["oz_per_lot"] * g["usd_thb"] + pos.get("swap", 0.0)


def lot_size(balance, risk_pct, stop_dist, price, g=GOLD):
    """Risk a % of the balance on the stop distance, rounded down to 0.01 lot, capped by
    max_lot and by the margin the balance can pay. 0 means not even 0.01 lot is affordable."""
    risk_thb = balance * risk_pct
    per_lot = stop_dist * g["oz_per_lot"] * g["usd_thb"]
    lots = math.floor(risk_thb / per_lot / g["min_lot"] + 1e-9) * g["min_lot"] if per_lot > 0 else g["min_lot"]
    lots = max(lots, g["min_lot"])
    lots = min(lots, g["max_lot"])
    while lots >= g["min_lot"] - 1e-9 and margin_thb(lots, price, g) > balance:
        lots = round(lots - g["min_lot"], 2)
    return round(lots, 2) if lots >= g["min_lot"] - 1e-9 else 0.0


def open_fill(price, direction, g=GOLD):
    return price + direction * _cost(g)


def stopout_price(balance, pos, g=GOLD):
    """Price at which equity = stop-out level x margin."""
    m = margin_thb(pos["lots"], pos["entry"], g) * g["stopout_level"]
    per_usd = pos["lots"] * g["oz_per_lot"] * g["usd_thb"]
    # balance + swap + (exit - entry)*dir*per_usd = m   with exit = p - dir*cost
    move = (m - balance - pos.get("swap", 0.0)) / per_usd  # (exit-entry)*dir
    return pos["entry"] + pos["dir"] * move + pos["dir"] * _cost(g)


def can_trade(balance, price, g=GOLD):
    return balance >= margin_thb(g["min_lot"], price, g)


def crosses_rollover(t_open, step):
    """True if the candle [t_open, t_open+step) contains 22:00 UTC (the nightly swap time)."""
    day = 86_400_000
    roll = (t_open // day) * day + 22 * 3_600_000
    return t_open <= roll < t_open + step or t_open <= roll + day < t_open + step
