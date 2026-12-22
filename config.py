"""Dejimaha oo dhan. Halkan oo keliya wax ka beddel."""
import os
from datetime import timedelta, timezone

def load_env(path=".env"):
    if os.path.exists(path):
        for line in open(path, encoding="utf-8-sig"):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

load_env()

TZ = timezone(timedelta(hours=3))  # East Africa Time (UTC+3)

STATUS_MESSAGE = "💪 Hamza, weli shaqada waa wadnaa!"

# Waqtiyada signals-ka la diro (HH:MM). BEDDEL: ku qor waqtiyadaada saxda ah.
# Haddii aad beddesho, sidoo kale beddel .github/workflows/signals.yml
SEND_TIMES = ["01:00", "05:00", "07:00", "17:00", "19:00", "21:00"]

SYMBOLS = ["XAU/USD", "EUR/USD", "BTC/USD", "ETH/USD", "XRP/USD"]

# Magaca: (interval Twelve Data, daqiiqado, timeframe-ka sare ee xaqiijiya)
TIMEFRAMES = {
    "M1":  ("1min", 1, "M15"),
    "M5":  ("5min", 5, "H1"),
    "M15": ("15min", 15, "H1"),
    "M30": ("30min", 30, "H4"),
    "H1":  ("1h", 60, "H4"),
    "H4":  ("4h", 240, "D1"),
    "D1":  ("1day", 1440, "W1"),
    "W1":  ("1week", 10080, None),
}

# Baaritaan joogto ah (python main.py run): signal isla markuu fursad helo
SCAN_SYMBOLS = ["XAU/USD"]   # plan-ka bilaashka ah (800/maalin) dahab keliya ayuu qaadaa
SCAN_TIMEFRAMES = ["M5", "M15", "M30", "H1"]

STATUS_EVERY = 3              # daqiiqo: warbixin BUY/SELL/WAIT ah

CANDLES = 300           # inta candle ee la soo qaado
MIN_SCORE = 6           # dhibcaha ugu yar ee BUY/SELL (ugu badnaan 10)
RISK_PERCENT = 1.0      # 0.5 - 1
REQUEST_PAUSE = 8       # ilbiriqsi; plan-ka bilaashka ah = 8 codsi daqiiqaddii
LOG_FILE = "signals.csv"
