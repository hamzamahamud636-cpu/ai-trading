"""Hamza DEGDEG | GOLD: M15 entry, ugu badnaan 2 signal maalintii.
daily.py iyo main.py waxba kama beddelo.

  python degdeg.py test   fariin tijaabo ah
  python degdeg.py        si joogto ah u shaqee (computer shidan ama VPS)
"""
import csv, os, sys, time
from datetime import datetime, timezone
import config, market, strategy
from discord_send import send

NAME = "Hamza DEGDEG | GOLD"
MAX_TRADES = 2    # maalintii (saacadda EAT)
MAX_AGE = 120     # ilbiriqsi: signal ka duug ah lama diro
MIN_GAP = 3600    # 1 saac u dhexeeya 2 signal
LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "degdeg_signals.csv")

def analyze(m15, h1):
    """H1 EMA50/200 = jihada. M15 EMA9/21 (gudub ama dib-u-noqosho) = gelitaan."""
    d = strategy.trend(h1)
    if d == 0:
        return None
    closes = [x["close"] for x in m15]
    fast, slow = strategy.ema(closes, 9), strategy.ema(closes, 21)
    x, r = m15[-1], strategy.rsi(closes)
    cross = (fast[-2] - slow[-2]) * d <= 0
    touch = x["low"] <= fast[-1] if d == 1 else x["high"] >= fast[-1]
    pullback = touch and (x["close"] - fast[-1]) * d > 0
    momentum = 50 < r < 70 if d == 1 else 30 < r < 50
    if not ((fast[-1] - slow[-1]) * d > 0 and (x["close"] - x["open"]) * d > 0
            and momentum and (cross or pullback)):
        return None
    price, risk = x["close"], 1.5 * strategy.atr(m15)
    return {"signal": "BUY" if d == 1 else "SELL", "entry": price, "sl": price - d * risk,
            "tp1": price + d * 2 * risk, "tp2": price + d * 3 * risk, "rsi": r}

def sent_times():
    if not os.path.exists(LOG):
        return []
    with open(LOG, encoding="utf-8") as f:
        return [datetime.fromisoformat(row["time"]) for row in csv.DictReader(f)]

def allowed(now, sent):
    today = [t for t in sent if t.astimezone(config.TZ).date() == now.astimezone(config.TZ).date()]
    return len(today) < MAX_TRADES and (not today or (now - today[-1]).total_seconds() >= MIN_GAP)

def check(boundary):
    """Sug candle-ka hadda xirmay, falanqee, dir haddii ay shuruudaha buuxsamaan."""
    while True:
        m15 = market.fetch("XAU/USD", "15min", 15)
        if m15 and m15[-1]["time"].timestamp() + 900 >= boundary:
            break
        if time.time() - boundary > 90:
            return print("Candle cusub ma iman (suuqa xiran ama xog daahday)")
        time.sleep(20)
    r = analyze(m15, market.fetch("XAU/USD", "1h", 60))
    now = datetime.now(config.TZ)
    age = now.timestamp() - boundary
    if not r or age > MAX_AGE or not allowed(now, sent_times()):
        return print(f"{now:%H:%M} WAIT" + (f" (daahay {age:.0f}s)" if r and age > MAX_AGE else ""))
    candle = datetime.fromtimestamp(boundary, config.TZ)
    icon = "🟢" if r["signal"] == "BUY" else "🔴"
    send(f"**⚡ {NAME}**\n{icon} **{r['signal']}**\n📍 Entry: {r['entry']:.2f}\n"
         f"🛑 Stop Loss: {r['sl']:.2f}\n🎯 TP1: {r['tp1']:.2f}\n🎯 TP2: {r['tp2']:.2f}\n"
         f"Sabab: H1 trend + M15 EMA9/21, RSI {r['rsi']:.0f}\n"
         f"Candle: {candle:%d/%m %H:%M} | La diray: {now:%H:%M:%S}\n"
         "_Khatar ugu badnaan 0.5%. Ma aha talo maaliyadeed._")
    new = not os.path.exists(LOG)
    with open(LOG, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["time", "signal", "entry", "sl", "tp1", "tp2"])
        w.writerow([now.isoformat(timespec="seconds"), r["signal"]]
                   + [round(r[k], 2) for k in ("entry", "sl", "tp1", "tp2")])

def main():
    if "test" in sys.argv[1:]:
        price = market.fetch("XAU/USD", "15min", 15)[-1]["close"]
        send(f"✅ {NAME} tijaabo. Gold: {price:.2f}")
        return print("Tijaabadu way guulaysatay")
    missing = [k for k in ("TWELVEDATA_API_KEY", "DISCORD_WEBHOOK_URL") if not os.environ.get(k)]
    if missing:
        sys.exit("Ka maqan .env: " + ", ".join(missing))
    print(NAME, "wuu shaqeynayaa. Daaqaddan ha xirin.")
    while True:
        boundary = (time.time() // 900 + 1) * 900
        time.sleep(max(0, boundary + 10 - time.time()))
        try:
            check(boundary)
        except Exception as e:
            print("Cilad:", str(e)[:150])

if __name__ == "__main__":
    main()
