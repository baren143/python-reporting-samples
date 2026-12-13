"""Dummy daily sales data for 14 days (fictional products)."""
import random, csv, datetime as dt
random.seed(11)
items = {"Item A": 120, "Item B": 250, "Item C": 399, "Item D": 75}
with open("sales.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["date", "item", "qty", "amount", "stock_left"])
    for d in range(14):
        day = dt.date(2026, 11, 30) + dt.timedelta(days=d)
        for item, price in items.items():
            q = random.randint(5, 40)
            w.writerow([day.isoformat(), item, q, q * price, random.randint(3, 60)])
