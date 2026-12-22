"""Hamza Trading AI: xeerarka price action."""

def ema(values, n):
    k, out = 2 / (n + 1), [sum(values[:n]) / n]
    for v in values[n:]:
        out.append(v * k + out[-1] * (1 - k))
    return out

def rsi(closes, n=14):
    diffs = [b - a for a, b in zip(closes, closes[1:])]
    up = sum(max(d, 0) for d in diffs[:n]) / n
    down = sum(max(-d, 0) for d in diffs[:n]) / n
    for d in diffs[n:]:
        up = (up * (n - 1) + max(d, 0)) / n
        down = (down * (n - 1) + max(-d, 0)) / n
    if down == 0:
        return 100.0 if up else 50.0
    return 100 - 100 / (1 + up / down)

def atr(c, n=14):
    tr = [max(b["high"] - b["low"], abs(b["high"] - a["close"]), abs(b["low"] - a["close"]))
          for a, b in zip(c, c[1:])]
    value = sum(tr[:n]) / n
    for t in tr[n:]:
        value = (value * (n - 1) + t) / n
    return value

def swings(c, w=3):
    """Swing highs iyo swing lows."""
    highs, lows = [], []
    for i in range(w, len(c) - w):
        part = c[i - w:i + w + 1]
        if c[i]["high"] == max(x["high"] for x in part):
            highs.append(c[i]["high"])
        if c[i]["low"] == min(x["low"] for x in part):
            lows.append(c[i]["low"])
    return highs, lows

def structure(highs, lows):
    if len(highs) < 2 or len(lows) < 2:
        return 0
    if highs[-1] > highs[-2] and lows[-1] > lows[-2]:
        return 1
    if highs[-1] < highs[-2] and lows[-1] < lows[-2]:
        return -1
    return 0

def trend(c):
    if len(c) < 200:
        return 0
    closes = [x["close"] for x in c]
    fast, slow = ema(closes, 50)[-1], ema(closes, 200)[-1]
    if closes[-1] > slow and fast > slow:
        return 1
    if closes[-1] < slow and fast < slow:
        return -1
    return 0

def pattern(c):
    p, x = c[-2], c[-1]
    body = abs(x["close"] - x["open"])
    top = x["high"] - max(x["open"], x["close"])
    bottom = min(x["open"], x["close"]) - x["low"]
    if x["close"] > x["open"] and p["close"] < p["open"] and x["close"] >= p["open"] and x["open"] <= p["close"]:
        return 1, "Bullish engulfing"
    if x["close"] < x["open"] and p["close"] > p["open"] and x["close"] <= p["open"] and x["open"] >= p["close"]:
        return -1, "Bearish engulfing"
    if body > 0 and bottom >= 2 * body and top <= body:
        return 1, "Bullish pin bar"
    if body > 0 and top >= 2 * body and bottom <= body:
        return -1, "Bearish pin bar"
    return 0, ""

def zone(c, a):
    """Supply/demand: saldhig yar oo ay ka dambeyso dhaqdhaqaaq xoog leh."""
    price = c[-1]["close"]
    for i in range(len(c) - 3, max(len(c) - 80, 1), -1):
        base, move = c[i - 1], c[i]
        size = move["close"] - move["open"]
        if abs(base["close"] - base["open"]) < 0.5 * a and abs(size) > 1.5 * a:
            if base["low"] - 0.2 * a <= price <= base["high"] + 0.2 * a:
                return 1 if size > 0 else -1
    return 0

def breakout_retest(c, highs, lows, a):
    recent, x = c[-10:-1], c[-1]
    if highs:
        level = highs[-1]
        if any(r["close"] > level for r in recent) and abs(x["low"] - level) <= 0.5 * a and x["close"] > level:
            return 1
    if lows:
        level = lows[-1]
        if any(r["close"] < level for r in recent) and abs(x["high"] - level) <= 0.5 * a and x["close"] < level:
            return -1
    return 0

def analyze(c, higher_trend=None, min_score=6):
    """Soo celi BUY / SELL / WAIT. higher_trend: 1, -1, 0 ama None (ma jiro)."""
    if len(c) < 210:
        return {"signal": "WAIT", "reason": "Xog ku filan ma jirto", "confidence": 0}
    closes = [x["close"] for x in c]
    price, a, r = closes[-1], atr(c), rsi(closes)
    if a <= 0:
        return {"signal": "WAIT", "reason": "Suuqu ma dhaqaaqayo", "confidence": 0}
    highs, lows = swings(c)
    t, s = trend(c), structure(highs, lows)
    p_dir, p_name = pattern(c)
    z, br = zone(c, a), breakout_retest(c, highs, lows, a)
    avg_vol = sum(x["volume"] for x in c[-21:-1]) / 20
    strong_vol = avg_vol > 0 and c[-1]["volume"] > 1.2 * avg_vol

    def score(d):
        points, why = 0, []
        checks = [
            (t == d, 2, "EMA50/200 trend"),
            (s == d, 2, "Market structure"),
            (br == d, 2, "Breakout-retest"),
            (z == d, 1, "Demand zone" if d == 1 else "Supply zone"),
            (p_dir == d, 1, p_name),
            (50 < r < 70 if d == 1 else 30 < r < 50, 1, f"RSI {r:.0f}"),
            (strong_vol and (c[-1]["close"] - c[-1]["open"]) * d > 0, 1, "Volume xoog leh"),
        ]
        for ok, value, name in checks:
            if ok:
                points += value
                why.append(name)
        return points, why

    d = 1 if score(1)[0] >= score(-1)[0] else -1
    points, why = score(d)
    base = {"confidence": points * 10, "rsi": round(r), "price": price}
    if points < min_score:
        return {**base, "signal": "WAIT", "reason": "Shuruudo ku filan ma buuxsamin"}
    if higher_trend is not None and higher_trend != d:
        return {**base, "signal": "WAIT", "reason": "Timeframe-ka sare ma xaqiijin"}
    if higher_trend is None and t != d:
        return {**base, "signal": "WAIT", "reason": "Trend-ku ma xaqiijin"}

    # SL: ka dambeeya swing-ga ugu dhow, ugu yaraan 1 ATR
    levels = [v for v in (lows if d == 1 else highs) if (price - v) * d > 0]
    swing = levels[-1] if levels else price - d * 1.5 * a
    risk = max((price - swing) * d + 0.2 * a, a)
    if risk > 4 * a:
        return {**base, "signal": "WAIT", "reason": "SL aad ayuu u fog yahay"}
    # R:R: resistance/support u dhow waa inuusan ka hor istaagin 1:2
    walls = [(v - price) * d for v in (highs if d == 1 else lows)[-5:] if (v - price) * d > 0.2 * a]
    if walls and min(walls) < 2 * risk:
        return {**base, "signal": "WAIT", "reason": "Support/resistance ayaa u dhow (R:R < 1:2)"}
    return {**base, "signal": "BUY" if d == 1 else "SELL", "entry": price,
            "sl": price - d * risk, "tp1": price + d * 2 * risk, "tp2": price + d * 3 * risk,
            "reason": ", ".join(why)}
