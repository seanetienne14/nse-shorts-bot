import os
import time
import requests

BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://www.nseindia.com/market-data/large-deals",
}

def send_telegram(message: str):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    for i in range(0, len(message), 4000):
        resp = requests.post(
            url,
            json={"chat_id": CHAT_ID, "text": message[i:i+4000]},
            timeout=15,
        )
        print("Telegram status:", resp.status_code, resp.text)

def get_nse_session():
    session = requests.Session()
    session.headers.update(HEADERS)
    session.get("https://www.nseindia.com", timeout=15)
    time.sleep(2)
    return session

def fetch_fno_symbols(session) -> set:
    url = "https://www.nseindia.com/api/equity-stockIndices?index=SECURITIES%20IN%20F%26O"
    resp = session.get(url, timeout=15)
    resp.raise_for_status()
    data = resp.json().get("data", [])
    return {item.get("symbol", "").upper() for item in data if item.get("symbol")}

def fetch_nse_large_deals(session) -> dict:
    resp = session.get(
        "https://www.nseindia.com/api/snapshot-capital-market-largedeal",
        timeout=15,
    )
    resp.raise_for_status()
    return resp.json()

def parse_qty(val) -> float:
    try:
        return float(str(val).replace(",", "").strip())
    except (ValueError, TypeError):
        return 0.0

def format_top_fno_shorts(data: dict, fno_symbols: set) -> str:
    short_rows = data.get("SHORT_DEALS_DATA", []) or []
    fno_shorts = [
        r for r in short_rows
        if r.get("symbol", "").upper() in fno_symbols
    ]
    fno_shorts.sort(key=lambda r: parse_qty(r.get("qty", 0)), reverse=True)
    top_20 = fno_shorts[:20]

    lines = ["NSE Top 20 F&O Short Selling (By Quantity)\n"]
    if not top_20:
        lines.append("No F&O short-selling disclosures published today.")
        return "\n".join(lines)

    for idx, r in enumerate(top_20, start=1):
        sym = r.get("symbol", "")
        qty = r.get("qty", "")
        lines.append(f"{idx}. {sym} | Qty: {qty}")

    return "\n".join(lines)

def main():
    try:
        session = get_nse_session()
        fno_symbols = fetch_fno_symbols(session)
        data = fetch_nse_large_deals(session)
        msg = format_top_fno_shorts(data, fno_symbols)
    except Exception as e:
        msg = f"NSE fetch failed today: {e}"
    print(msg)
    send_telegram(msg)

if __name__ == "__main__":
    main()
