"""docs/live.json: the arena's current state for the live web page (docs/index.html).

The page reloads this file every minute and fetches the gold price itself every few seconds,
so open positions show a live floating profit between the hourly runs.
"""
import json

from . import gold as gx
from .engine import currency, fmt
from .learning import FILTER_TH, next_learning_time
from .library import CREDITS, LIBRARY
from .playbooks import PLAYBOOKS

REASON_TH = {"stop": "ตัดขาดทุน (SL)", "tp": "ทำกำไร (TP)", "signal": "ปิดตามสัญญาณ", "stopout": "โบรกบังคับปิด",
             "disband": "ยุบทีม", "bust": "เงินหมด"}


def _team(t, cap, alive):
    g = t["genome"]
    pos = t.get("position")
    conf = g["strategist"].get("confirm")
    trades = t.get("trades", [])
    week_start = t.get("period_start_equity", cap)
    return {
        "id": t["id"], "key": g["strategist"]["strategy"], "alive": alive, "gen": t["generation"], "parent": t.get("parent"),
        "name": PLAYBOOKS[g["strategist"]["strategy"]]["name"], "tf": g["timeframe"],
        "idea": PLAYBOOKS[g["strategist"]["strategy"]]["idea"],
        "short": g["strategist"]["allow_short"], "filter": FILTER_TH.get(g["analyst"]["filter"], g["analyst"]["filter"]),
        "confirm": f"{PLAYBOOKS[conf['strategy']]['name']} · {PLAYBOOKS[conf['strategy']].get('by', '')}" if conf else None,
        "risk": g["trader"].get("risk_pct"), "sl": g["trader"]["stop_atr"], "tp": g["trader"]["tp_atr"],
        "trail": g["trader"].get("trail_atr"),
        "balance": round(t["cash"], 2), "equity": round(t["equity"], 2), "week_start": round(week_start, 2),
        "pos": ({"dir": pos["dir"], "lots": pos["lots"], "entry": round(pos["entry"], 2), "sl": round(pos["stop"], 2),
                 "tp": round(pos["tp"], 2), "swap": round(pos.get("swap", 0.0), 2), "since": pos["t"]} if pos else None),
        "n_trades": t["n_trades"], "wins": t["wins"],
        "trades": [{"open": x["open"], "close": x["close"], "dir": x["dir"], "lots": x.get("lots"), "entry": x["entry"],
                    "exit": x["exit"], "pnl": x["pnl"], "why": REASON_TH.get(x["reason"], x["reason"])} for x in trades[-30:]],
        "curve": t["curve"][-60:], "learned": t.get("learned", 0),
        "journal": [{"t": e["t"], "adopted": e["adopted"], "base": [e["base_recent"], e["base_long"]],
                     "tested": [{"role": x["role"], "source": x["source"], "what": x["what"], "recent": x["recent"],
                                 "long": x["long"], "passed": x["passed"]} for x in e["tested"]]}
                    for e in t.get("journal", [])[-5:]][::-1],
        "died": t.get("died"), "cause": t.get("cause"),
    }


def build(st):
    cfg = st["config"]
    cap = cfg["capital"]
    return {
        "updated": st["clock"], "started": st["created"], "week": st["week"],
        "next_review": st["next_review"], "next_learn": st.get("next_learn") or next_learning_time(st["clock"]),
        "capital": cap, "currency": currency(cfg), "simulated": st.get("simulated", False),
        "gold": {"symbol": gx.GOLD["symbol"], "oz_per_lot": gx.GOLD["oz_per_lot"], "spread": gx.GOLD["spread_usd"],
                 "slippage": gx.GOLD["slippage_usd"], "max_lot": gx.GOLD["max_lot"], "leverage": gx.GOLD["broker_leverage"],
                 "last_price": next((t.get("last_price") for t in st["teams"] if t.get("last_price")), None)},
        "rules": {"spawn": cfg["spawn_rules"]},
        "teams": [_team(t, cap, True) for t in st["teams"]] + [_team(t, cap, False) for t in st["graveyard"]],
        "reviews": [{"week": r["week"], "t": r["t"], "bust": r.get("bust", []), "spawned": r["spawned"],
                     "alive": r["alive_after"]} for r in st["reviews"][-10:]],
        "events": [{"t": e["t"], "msg": e["msg"]} for e in st["events"][-30:]][::-1],
        "library": [{"name": v["name"], "by": v["by"], "source": v["source"], "idea": v["idea"]} for v in LIBRARY.values()]
                   + [{"name": PLAYBOOKS[k]["name"], "by": by, "source": src, "idea": PLAYBOOKS[k]["idea"]} for k, (by, src) in CREDITS.items()],
    }


def write(st, path):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(build(st), fh, ensure_ascii=False, separators=(",", ":"))
