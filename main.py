"""Hamza Trading AI.
  python main.py test      fariin tijaabo ah
  python main.py once      hal mar falanqee oo dir
  python main.py run       si joogto ah, waqtiyada SEND_TIMES
  python main.py history   u dir signals-kii la keydiyay
  python main.py backtest XAU/USD H1
"""
import csv, os, sys, time
from datetime import datetime, timedelta, timezone
import config, market, strategy
from discord_send import send

FIELDS = ["time", "symbol", "tf", "signal", "entry", "sl", "tp1", "tp2", "confidence"]
ICON = {"BUY": "🟢", "SELL": "🔴", "WAIT": "⏳", "XIRAN": "💤", "ERROR": "⚠️"}

def num(v):
    return f"{v:.2f}" if v >= 100 else f"{v:.5f}" if v < 10 else f"{v:.3f}"

def check_symbol(symbol):
    data, results = {}, {}
    for name, (interval, minutes, _) in config.TIMEFRAMES.items():
        try:
            data[name] = market.fetch(symbol, interval, minutes)
        except Exception as e:
            results[name] = {"signal": "ERROR", "reason": str(e)[:150]}
        time.sleep(config.REQUEST_PAUSE)
    now = datetime.now(timezone.utc)
    for name, (_, minutes, higher) in config.TIMEFRAMES.items():
        if name in results:
            continue
        c = data[name]
        if not c:
            results[name] = {"signal": "ERROR", "reason": "xog ma jirto"}
        elif name not in ("D1", "W1") and market.is_stale(c, minutes, now):
            results[name] = {"signal": "XIRAN", "reason": "Suuqu wuu xiran yahay / xog duug ah"}
        elif higher and higher not in data:
            results[name] = {"signal": "WAIT", "reason": f"Xogta {higher} lama helin"}
        else:
            ht = strategy.trend(data[higher]) if higher else None
            results[name] = strategy.analyze(c, ht, config.MIN_SCORE)
    return results

def signal_text(symbol, tf, r):
    side = "ka hooseeya" if r["signal"] == "BUY" else "ka sarreeya"
    label = "GOLD" if symbol == "XAU/USD" else symbol
    return (f"{ICON[r['signal']]} **Hamza, waa {label} {r['signal']}** | {tf} ({r['confidence']}%)\n"
            f"  📍 Entry: {num(r['entry'])}\n"
            f"  🛑 Stop Loss: {num(r['sl'])}\n"
            f"  🎯 Take Profit 1: {num(r['tp1'])}\n"
            f"  🎯 Take Profit 2: {num(r['tp2'])}\n"
            f"  Sabab: {r['reason']}\n"
            f"  Burin: candle xirma {side} SL")

cache = {}   # (symbol, tf) -> (lambarka candle-ka, candles)
last = {}    # (symbol, tf) -> signal-kii ugu dambeeyay
latest = {}  # (symbol, tf) -> natiijadii ugu dambeysay
seen = {}    # (symbol, tf) -> candle-kii ugu dambeeyay ee la falanqeeyay

def candles(symbol, tf, now):
    """Codsi cusub keliya marka candle cusub xirmo (si loo badbaadiyo credits)."""
    interval, minutes, _ = config.TIMEFRAMES[tf]
    slot = int(now.timestamp() // (minutes * 60))
    old = cache.get((symbol, tf))
    if old and old[0] == slot:
        return old[1]
    data = market.fetch(symbol, interval, minutes)
    time.sleep(config.REQUEST_PAUSE)
    cache[(symbol, tf)] = (slot, data)
    return data

def scan():
    now = datetime.now(timezone.utc)
    for symbol in config.SCAN_SYMBOLS:
        for tf in config.SCAN_TIMEFRAMES:
            try:
                c = candles(symbol, tf, now)
                _, minutes, higher = config.TIMEFRAMES[tf]
                if not c or market.is_stale(c, minutes, now) or seen.get((symbol, tf)) == c[-1]["time"]:
                    continue
                trend = strategy.trend(candles(symbol, higher, now))
                r = strategy.analyze(c, trend, config.MIN_SCORE)
                # dir keliya marka signal cusub yimaado
                if r["signal"] in ("BUY", "SELL") and last.get((symbol, tf)) != r["signal"]:
                    send(signal_text(symbol, tf, r))
                    log(symbol, {tf: r})
                last[(symbol, tf)] = r["signal"]
                seen[(symbol, tf)] = c[-1]["time"]
                latest[(symbol, tf)] = r
            except Exception as e:
                print(f"Cilad {symbol} {tf}: {e}")

def status():
    for symbol in config.SCAN_SYMBOLS:
        label = "GOLD" if symbol == "XAU/USD" else symbol
        lines = [f"**Hamza, {label}** | {datetime.now(config.TZ):%H:%M}"]
        for tf in config.SCAN_TIMEFRAMES:
            r = latest.get((symbol, tf))
            _, minutes, _ = config.TIMEFRAMES[tf]
            data = cache.get((symbol, tf), (0, []))[1]
            if not data or market.is_stale(data, minutes, datetime.now(timezone.utc)):
                lines.append(f"{ICON['XIRAN']} {tf}: xog cusub ma jirto (suuqa xiran?)")
            elif r and r["signal"] in ("BUY", "SELL"):
                lines.append(f"{ICON[r['signal']]} {tf} {r['signal']} @ {num(r['entry'])} | "
                             f"SL {num(r['sl'])} | TP1 {num(r['tp1'])} | TP2 {num(r['tp2'])}")
            else:
                lines.append(f"{ICON['WAIT']} {tf} WAIT")
        send("\n".join(lines))

def check():
    """Hal baaritaan M5-H1 oo dir (GitHub Actions 15 daqiiqo kasta)."""
    now = datetime.now(timezone.utc)
    for symbol in config.SCAN_SYMBOLS:
        for tf in config.SCAN_TIMEFRAMES:
            try:
                higher = config.TIMEFRAMES[tf][2]
                c = candles(symbol, tf, now)
                trend = strategy.trend(candles(symbol, higher, now))
                latest[(symbol, tf)] = strategy.analyze(c, trend, config.MIN_SCORE)
            except Exception as e:
                send(f"⚠️ {symbol} {tf}: {str(e)[:150]}")
    status()

def message(symbol, results):
    now = datetime.now(config.TZ).strftime("%d/%m %H:%M")
    lines = [f"**📊 {symbol}** | {now} EAT"]
    for tf in config.TIMEFRAMES:
        r = results[tf]
        s = r["signal"]
        if s in ("BUY", "SELL"):
            lines.append(signal_text(symbol, tf, r))
        else:
            lines.append(f"{ICON[s]} {tf} {s}: {r['reason']}")
    lines.append(f"_Khatar {config.RISK_PERCENT}% trade kasta. Ma aha talo maaliyadeed._")
    return "\n".join(lines)

def log(symbol, results):
    new = not os.path.exists(config.LOG_FILE)
    with open(config.LOG_FILE, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, FIELDS, extrasaction="ignore")
        if new:
            w.writeheader()
        for tf, r in results.items():
            if r["signal"] in ("BUY", "SELL"):
                w.writerow({**r, "time": datetime.now(config.TZ).isoformat(timespec="minutes"),
                            "symbol": symbol, "tf": tf})

def once():
    send(config.STATUS_MESSAGE + f"\n🕒 Waqtiga: {datetime.now(config.TZ):%H:%M}\n⏳ Suuqa ayaa la falanqeynayaa, sug signals-ka (~6 daqiiqo)")
    for symbol in config.SYMBOLS:
        results = check_symbol(symbol)
        log(symbol, results)
        send(message(symbol, results))

def next_time(now):
    options = []
    for t in config.SEND_TIMES:
        h, m = map(int, t.split(":"))
        x = now.replace(hour=h, minute=m, second=0, microsecond=0)
        options.append(x if x > now else x + timedelta(days=1))
    return min(options)

def run():
    send("✅ Hamza AI wuu daaran yahay: M5, M15, M30, H1 ayaa la baarayaa")
    target = next_time(datetime.now(config.TZ))
    scanned = reported = None
    while True:
        try:
            now = datetime.now(config.TZ)
            if now >= target:
                target = next_time(now)
                once()
            # baar 30 ilbiriqsi kadib marka candle 5-daqiiqo ahi xirmo
            slot = int((time.time() - 30) // 300)
            if slot != scanned:
                scanned = slot
                scan()
            tick = int((time.time() - 40) // (config.STATUS_EVERY * 60))
            if tick != reported:
                reported = tick
                status()
        except Exception as e:
            print("Cilad:", e)
        time.sleep(5)

def history():
    if not os.path.exists(config.LOG_FILE):
        return send("Weli signal lama keydin.")
    with open(config.LOG_FILE, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    send("**📜 Signals-kii hore**\n" + "\n".join(
        f"{r['time'][:16]} {r['symbol']} {r['tf']} {r['signal']} @ {num(float(r['entry']))} "
        f"SL {num(float(r['sl']))} TP1 {num(float(r['tp1']))}" for r in rows))

def simulate(c, min_score):
    """TP1 (+2R) ama SL (-1R). Haddii labaduba hal candle ku jiraan = SL."""
    wins = losses = 0
    i = 210
    while i < len(c) - 1:
        r = strategy.analyze(c[max(0, i - config.CANDLES):i + 1], None, min_score)
        if r["signal"] == "WAIT":
            i += 1
            continue
        d = 1 if r["signal"] == "BUY" else -1
        for j in range(i + 1, len(c)):
            if (c[j]["low"] <= r["sl"]) if d == 1 else (c[j]["high"] >= r["sl"]):
                losses += 1
                break
            if (c[j]["high"] >= r["tp1"]) if d == 1 else (c[j]["low"] <= r["tp1"]):
                wins += 1
                break
        else:
            break
        i = j + 1
    return wins, losses

def backtest(symbol, tf):
    interval, minutes, _ = config.TIMEFRAMES[tf]
    config.CANDLES, size = 5000, config.CANDLES
    c = market.fetch(symbol, interval, minutes)
    config.CANDLES = size
    w, l = simulate(c, config.MIN_SCORE)
    total = w + l
    print(f"{symbol} {tf}: {total} trades, {w} guul, {l} khasaare, "
          f"win rate {100 * w / total if total else 0:.0f}%, natiijo {2 * w - l:+}R")
    print("Fiiro: spread/commission iyo filter-ka timeframe-ka sare laguma darin.")

if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "once"
    if cmd == "test":
        send("✅ Hamza Trading AI waa ku xiran yahay Discord")
    elif cmd == "once":
        once()
    elif cmd == "check":
        check()
    elif cmd == "run":
        run()
    elif cmd == "history":
        history()
    elif cmd == "backtest" and len(sys.argv) == 4:
        backtest(sys.argv[2], sys.argv[3].upper())
    else:
        print(__doc__)
