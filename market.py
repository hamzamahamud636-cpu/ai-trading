"""Qiimaha suuqa (Twelve Data)."""
import json, os, time, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone
import config

def closed_only(rows, minutes, now):
    """Ka saar candle-ka aan weli xirmin."""
    return [r for r in rows if r["time"] + timedelta(minutes=minutes) <= now]

def is_stale(candles, minutes, now):
    """Suuqu ma xiran yahay / xogtu ma duug baa?"""
    age = now - (candles[-1]["time"] + timedelta(minutes=minutes))
    return age > timedelta(minutes=max(3 * minutes, 30))

def fetch(symbol, interval, minutes):
    key = os.environ.get("TWELVEDATA_API_KEY")
    if not key:
        raise RuntimeError("TWELVEDATA_API_KEY ma jiro (.env)")
    query = urllib.parse.urlencode({"symbol": symbol, "interval": interval,
        "outputsize": config.CANDLES, "timezone": "UTC", "order": "ASC", "apikey": key})
    for attempt in range(3):
        try:
            with urllib.request.urlopen("https://api.twelvedata.com/time_series?" + query, timeout=30) as r:
                data = json.load(r)
        except OSError as e:
            data = {"code": getattr(e, "code", 0), "message": "cilad internet: " + type(e).__name__}
        if "values" in data:
            break
        if attempt == 2 or data.get("code") not in (0, 429, 500, 502, 503):
            raise RuntimeError(data.get("message", "xog lama helin"))
        time.sleep(60 if data.get("code") == 429 else 5)
    rows = []
    for v in data["values"]:
        rows.append({"time": datetime.fromisoformat(v["datetime"]).replace(tzinfo=timezone.utc),
                     "open": float(v["open"]), "high": float(v["high"]), "low": float(v["low"]),
                     "close": float(v["close"]), "volume": float(v.get("volume") or 0)})
    return closed_only(rows, minutes, datetime.now(timezone.utc))
