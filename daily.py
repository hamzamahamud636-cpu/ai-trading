"""Hamza AI MAALINLE: GOLD keliya. Kii weynaa waxba kama beddelo."""
import os
from datetime import datetime, timezone
import config, market, strategy
from discord_send import send

def analyze(m15, h1):
    """Trend H1 (EMA20/50) + gelitaan M15 (EMA9 oo ka gudbay EMA21)."""
    hc = [x["close"] for x in h1]
    e20, e50 = strategy.ema(hc, 20)[-1], strategy.ema(hc, 50)[-1]
    d = 1 if hc[-1] > e50 and e20 > e50 else -1 if hc[-1] < e50 and e20 < e50 else 0
    if d == 0:
        return {"signal": "WAIT", "reason": "H1 trend cad ma leh"}
    side = "BUY" if d == 1 else "SELL"
    c = [x["close"] for x in m15]
    fast, slow = strategy.ema(c, 9), strategy.ema(c, 21)
    gap = [(fast[-i] - slow[-i]) * d for i in range(1, 6)]   # 5-tii candle ee u dambeeyay
    r, a, price = strategy.rsi(c), strategy.atr(m15), c[-1]
    if not (gap[0] > 0 and min(gap[1:]) <= 0):
        return {"signal": "WAIT", "reason": f"Trend H1 waa {side}, sug gelitaan M15"}
    if not (45 <= r <= 70 if d == 1 else 30 <= r <= 55):
        return {"signal": "WAIT", "reason": f"RSI {r:.0f} ma taageerayo {side}"}
    risk = 1.5 * a
    return {"signal": side, "entry": price, "sl": price - d * risk,
            "tp1": price + d * 2 * risk, "tp2": price + d * 3 * risk,
            "reason": f"H1 trend + M15 EMA9/21, RSI {r:.0f}"}

def text(r):
    head = f"**⚡ Hamza MAALINLE | GOLD** | {datetime.now(config.TZ):%d/%m %H:%M}"
    if r["signal"] not in ("BUY", "SELL"):
        return f"{head}\n⏳ WAIT: {r['reason']}"
    icon = "🟢" if r["signal"] == "BUY" else "🔴"
    return (f"{head}\n{icon} **{r['signal']}**\n📍 Entry: {r['entry']:.2f}\n"
            f"🛑 Stop Loss: {r['sl']:.2f}\n🎯 TP1: {r['tp1']:.2f}\n🎯 TP2: {r['tp2']:.2f}\n"
            f"Sabab: {r['reason']}\n_Khatar ugu badnaan 0.5%. Ma aha talo maaliyadeed._")

def main():
    try:
        m15 = market.fetch("XAU/USD", "15min", 15)
        h1 = market.fetch("XAU/USD", "1h", 60)
        closed = market.is_stale(m15, 15, datetime.now(timezone.utc))
        if os.environ.get("OPENING") == "true":   # fariinta 08:12
            send("🔕 Hamza: suuqa GOLD wuu xiran yahay maanta." if closed else
                 "🔔 **Hamza, suuqa GOLD wuu furan yahay!** Diyaar garow.")
        if closed:
            r = {"signal": "WAIT", "reason": "Suuqu wuu xiran yahay"}
        else:
            r = analyze(m15, h1)
    except Exception as e:
        r = {"signal": "WAIT", "reason": f"⚠️ cilad: {str(e)[:150]}"}
    send(text(r))

if __name__ == "__main__":
    main()
