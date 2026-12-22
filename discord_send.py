import json, os, time, urllib.error, urllib.request

def split(text, limit=1900):
    parts, part = [], ""
    for line in text.split("\n"):
        if part and len(part) + len(line) + 1 > limit:
            parts.append(part)
            part = ""
        part += ("\n" if part else "") + line[:limit]
    return parts + [part]

def send(text):
    url = os.environ.get("DISCORD_WEBHOOK_URL", "").strip()
    if not url:
        raise RuntimeError("DISCORD_WEBHOOK_URL ma jiro (.env)")
    url = url.rstrip("/").removesuffix("/github")
    for part in split(text):
        req = urllib.request.Request(url, data=json.dumps({"content": part}).encode(),
            headers={"Content-Type": "application/json", "User-Agent": "HamzaTradingAI/1.0"})
        for attempt in range(3):
            try:
                urllib.request.urlopen(req, timeout=15).close()
                break
            except urllib.error.HTTPError as e:
                if e.code != 429 or attempt == 2:
                    raise RuntimeError(f"Discord error {e.code}") from None
                time.sleep(float(e.headers.get("Retry-After", 5)))
        time.sleep(1)
