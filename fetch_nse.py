import os
import time
import requests

BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

# Your Bank Nifty + key NBFC watchlist
WATCHLIST = {
    "HDFCBANK", "ICICIBANK", "SBIN", "KOTAKBANK", "AXISBANK",
    "INDUSINDBK", "BANDHANBNK", "FEDERALBNK", "IDFCFIRSTB",
    "AUBANK", "PNB", "BANKBARODA", "CANBK", "BAJFINANCE", "BAJAJFINSV"
}

def send_telegram(message: str):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    # Telegram caps messages at 4096 chars
    for i in range(0, len(message), 4000):
        requests.post(
            url,
            json={"chat_id": CHAT_ID, "text": message[i:i+4000], "parse_mode": "Markdown"},
            timeout=15,
        )

def fetch_nse_large_deals():
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "en-US,en;q=0.9",
        "Referer": "https://www.nseindia.com/market-data/large-deals",
    }
    session = requests.Session()
    session.headers.update(headers)
    # Grab NSE session cookies first
    session.get("https://www.nseindia.com", timeout=15)
    time.sleep(2)
    resp = session.get("https://www.nseindia.com/api/snapshot-capital-market-largedeal", timeout=15)
    resp.raise_for_status()
    return resp.json()

def format_deals(data: dict) -> str:
    lines = ["*NSE Daily Large & Short Deals (Watchlist)*\n"]
    sections = [
        ("SHORT_DEALS_DATA", "Short Selling"),
        ("BULK_DEALS_DATA", "Bulk Deals"),
        ("BLOCK_DEALS_DATA", "Block Deals"),
    ]
    found_any = False
    for key, label in sections:
        rows = data.get(key, []) or []
        matches = [r for r in rows if r.get("symbol", "").upper() in WATCHLIST]
        if matches:
            found_any = True
            lines.append(f"*{label}:*")
            for r in matches:
                sym = r.get("symbol", "")
                qty = r.get("qty", "")
                price = r.get("watp", "") or r.get("price", "")
                client = r.get("clientName", "")
                buy_sell = r.get("buySell", "")
                line = f"• *{sym}* {buy_sell} | Qty: {qty}"
                if price:
                    line += f" | Avg: ₹{price}"
                if client:
                    line += f" ({client})"
                lines.append(line)
            lines.append("")

    if not found_any:
        lines.append("No bulk, block, or short-selling disclosures for your watchlist today.")
    return "\n".join(lines)

def main():
    try:
        data = fetch_nse_large_deals()
        msg = format_deals(data)
    except Exception as e:
        msg = f"⚠️ NSE fetch failed today: `{e}`"
    send_telegram(msg)

if __name__ == "__main__":
    main()
