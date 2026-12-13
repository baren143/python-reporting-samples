"""Builds a daily sales summary from a CSV and sends it to Telegram.

Set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID to send. Without them the
message is printed (dry run), which is how this sample was tested.

Usage: python report_bot.py sales.csv [YYYY-MM-DD]
"""
import os, sys, json, urllib.request
import pandas as pd

LOW_STOCK = 10

def build_summary(df, day):
    day = pd.Timestamp(day)
    today = df[df.date == day]; prev = df[df.date == day - pd.Timedelta(days=1)]
    if today.empty:
        return f"No sales rows for {day:%d %b %Y}."
    def change(a, b):
        return f"{(a - b) / b * 100:+.0f}%" if b else "n/a"
    qty, amt = today.qty.sum(), today.amount.sum()
    top = today.sort_values("qty", ascending=False).iloc[0]
    low = today[today.stock_left < LOW_STOCK].item.tolist()
    lines = [
        f"Daily summary for {day:%a %d %b %Y}",
        f"Units sold: {qty} ({change(qty, prev.qty.sum())} vs day before)",
        f"Revenue: {amt:,.0f} ({change(amt, prev.amount.sum())})",
        f"Top item: {top['item']} ({top.qty} sold)",
        f"Low stock: {', '.join(low) if low else 'none'}",
    ]
    return "\n".join(lines)

def send_telegram(text):
    token, chat = os.getenv("TELEGRAM_BOT_TOKEN"), os.getenv("TELEGRAM_CHAT_ID")
    if not (token and chat):
        print("[dry run, no token set]\n" + text); return False
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/sendMessage",
        data=json.dumps({"chat_id": chat, "text": text}).encode(),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r).get("ok", False)

if __name__ == "__main__":
    data = pd.read_csv(sys.argv[1], parse_dates=["date"])
    day = sys.argv[2] if len(sys.argv) > 2 else data.date.max().date().isoformat()
    send_telegram(build_summary(data, day))
