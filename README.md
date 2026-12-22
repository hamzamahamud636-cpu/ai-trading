# Hamza Trading AI

Bot xeerar ku shaqeeya (price action) oo BUY / SELL / WAIT ugu soo dira Discord.
Python 3.9+; wax package ah looma baahna.

## Bilow
1. Key bilaash ah ka qaado https://twelvedata.com
2. Discord: Channel > Edit > Integrations > Webhooks > New Webhook > Copy URL (ha ku darin /github)
3. Koobi `.env.example` una bixi `.env`, labada qiime geli
4. `python main.py test`
5. `python main.py once`

## Signals isla markay yimaadaan (M5, M15, M30, H1)
`python main.py run` computer daaran oo internet leh. Dahab (XAU/USD) ayuu si joogto ah u baaraa,
qiyaastii 460 credits maalintii (+240 warbixinnada jadwalka). GitHub Actions tan ma sameeyo:
wuxuu soo diraa waqtiyada jadwalka keliya, ee ha wada shaqeysiin labada.

## Adigoon computer daarin (GitHub Actions)
Repo > Settings > Secrets and variables > Actions > New repository secret:
`TWELVEDATA_API_KEY` iyo `DISCORD_WEBHOOK_URL`.
Kadib Actions > Hamza AI signals > Run workflow.
Waqtiga GitHub wuu daahi karaa dhowr daqiiqo.

Hal meel oo keliya ka shaqeysii: GitHub Actions AMA `python main.py run`.

## Strategy (dhibco, ugu badnaan 10; BUY/SELL = 6+)
EMA50/200 (2), market structure (2), breakout-retest (2), supply/demand (1),
candlestick (1), RSI14 (1), volume (1). Xaqiijin timeframe sare, SL ku salaysan
swing + ATR14, TP1 = 1:2, TP2 = 1:3.

## Digniin
Strategy-gan faa'iido lama xaqiijin. Marka hore backtest iyo demo account ku tijaabi.
