import os
import time
import requests

BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

# Extended liquid F&O watchlist (Banking, NBFCs & Nifty 50 heavyweights)
WATCHLIST = {
    # Core Private & PSU Banks
    "HDFCBANK", "ICICIBANK", "KOTAKBANK", "AXISBANK", "INDUSINDBK",
    "FEDERALBNK", "IDFCFIRSTB", "AUBANK", "BANDHANBNK", "RBLBANK",
    "SBIN", "PNB", "BANKBARODA", "CANBK", "UNIONBANK", "INDIANB",
    # NBFCs, Insurers & Capital Markets
    "BAJFINANCE", "BAJAJFINSV", "SHRIRAMFIN", "CHOLAFIN", "MUTHOOTFIN",
    "RECLTD", "PFC", "LICHSGFIN", "LTF", "JIOFIN",
    "HDFCLIFE", "SBILIFE", "ICICIGI", "ICICIPRULI", "BSE", "MCX", "CDSL",
    # IT, Energy & Conglomerates
    "TCS", "INFY", "HCLTECH", "WIPRO", "TECHM", "LTIM",
    "RELIANCE", "ONGC", "NTPC", "POWERGRID", "COALINDIA", "ADANIENT", "ADANIPORTS",
    # Auto, Metals & Industrials
    "TATAMOTORS", "M&M", "MARUTI", "BAJAJ-AUTO", "EICHERMOT", "HEROMOTOCO",
    "LT", "TATASTEEL", "JSWSTEEL", "HINDALCO", "ULTRACEMCO", "GRASIM", "BEL", "HAL",
    # FMCG, Telecom & Pharma
    "BHARTIARTL", "ITC", "HINDUNILVR", "TITAN", "ASIANPAINT",
    "SUNPHARMA", "CIPLA", "DRREDDY", "APOLLOHOSP", "DIVISLAB", "TRENT",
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

def fetch_nse_large_deals():
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "en-US,en;q=0.9",
        "Referer": "https://www.nseindia.com/market-data/large-deals",
    }
    session = requests.Session()
    session.headers.update(headers)
    session.get("https://www.nseindia.com", timeout=15)
    time.sleep(2)
    resp = session.get("https://www.nseindia.com/api/snapshot-capital-market-largedeal", timeout=15)
    resp.raise_for_status()
    return resp.json()

def parse_qty(val) -> float:
    try:
        return float(str(val).replace(",", "").strip())
    except (ValueError, TypeError):
        return 0.0

def format_deals(data: dict) -> str:
    lines = ["NSE Top 20 Biggest Shorts & Watchlist Deals\n"]
    found_any = False

    # 1. Short Selling — sorted biggest quantity first, capped at Top 20
    short_rows = data.get("SHORT_DEALS_DATA", []) or []
    short_matches = [r for r in short_rows if r.get("symbol", "").upper() in WATCHLIST]
    short_matches.sort(key=lambda r: parse_qty(r.get("qty", 0)), reverse=True)
    top_shorts = short_matches[:20]

    if top_shorts:
        found_any = True
        lines.append("TOP SHORT SELLING (By Quantity):")
        for idx, r in enumerate(top_shorts, start=1):
            sym = r.get("symbol", "")
            qty = r.get("qty", "")
            price = r.get("watp", "") or r.get("price", "")
            client = r.get("clientName", "")
            line = f"{idx}. {sym} | Qty: {qty}"
            if price:
                line += f" | Avg: ₹{price}"
            if client:
                line += f" ({client})"
            lines.append(line)
        lines.append("")

    # 2. Bulk & Block Deals for the extended watchlist
    for key, label in [("BULK_DEALS_DATA", "BULK DEALS"), ("BLOCK_DEALS_DATA", "BLOCK DEALS")]:
        rows = data.get(key, []) or []
        matches = [r for r in rows if r.get("symbol", "").upper() in WATCHLIST]
        if matches:
            found_any = True
            lines.append(f"{label}:")
            for r in matches:
                sym = r.get("symbol", "")
                qty = r.get("qty", "")
                price = r.get("watp", "") or r.get("price", "")
                client = r.get("clientName", "")
                buy_sell = r.get("buySell", "")
                line = f"- {sym} {buy_sell} | Qty: {qty}"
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
        msg = f"NSE fetch failed today: {e}"
    print(msg)
    send_telegram(msg)

if __name__ == "__main__":
    main()
