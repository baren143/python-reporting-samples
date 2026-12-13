"""Creates a messy dummy sales export (fictional shops and products)."""
import random, csv
random.seed(7)
shops = ["north store", "North Store ", "NORTH STORE", "Lake View", "lake view", "Hill Top", "hilltop", "River Side"]
products = ["Item A", "item a", "Item B", "ITEM C", "Item D"]
fmts = ["%d/%m/%Y", "%Y-%m-%d", "%d-%b-%Y"]
import datetime as dt
rows = []
for i in range(220):
    d = dt.date(2026, 11, 1) + dt.timedelta(days=random.randint(0, 29))
    qty = random.randint(1, 12)
    price = random.choice([120, 250, 399, 75, 640])
    amount = qty * price
    amt_txt = random.choice([str(amount), f"{amount:,}", f"{amount}.00", f" {amount} "])
    row = [f"INV{1000+i}", d.strftime(random.choice(fmts)), random.choice(shops), random.choice(products), qty if random.random() > 0.04 else "", amt_txt]
    rows.append(row)
rows += random.sample(rows, 12)  # duplicates
random.shuffle(rows)
with open("messy_sales_export.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["Invoice", "Date", "Shop", "Product", "Qty", "Amount"]); w.writerows(rows)
print(len(rows), "rows written")
