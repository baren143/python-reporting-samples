"""Creates a realistic, deliberately messy sample sales file so the pipeline can be shown
for demos. Replace data/raw/sales_raw.csv with your own file."""
import random
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

random.seed(42)
ROOT = Path(__file__).resolve().parents[1]
products = {
    "Electronics": [("Wireless Earbuds", 1499), ("Smart Watch", 3999), ("Power Bank 20000mAh", 1299), ("Bluetooth Speaker", 2499)],
    "Home & Kitchen": [("Steel Water Bottle", 399), ("Non-stick Pan", 899), ("Mixer Grinder", 3299)],
    "Fashion": [("Cotton T-Shirt", 499), ("Running Shoes", 2199), ("Backpack", 1199)],
    "Personal Care": [("Hair Dryer", 1099), ("Trimmer", 1499)],
}
regions = {"North": ["Delhi", "Lucknow", "Jaipur"], "South": ["Bengaluru", "Chennai", "Hyderabad"],
           "East": ["Kolkata", "Bhubaneswar", "Patna"], "West": ["Mumbai", "Pune", "Ahmedabad"]}
channels = ["Online", "Retail", "Distributor"]
rows, start = [], date(2025, 1, 1)
for i in range(6000):
    d = start + timedelta(days=random.randint(0, 729))
    season = 1.6 if d.month in (10, 11) else 1.0  # festive peak
    cat = random.choices(list(products), weights=[4, 3, 3, 2])[0]
    name, price = random.choice(products[cat])
    reg = random.choice(list(regions))
    qty = max(1, int(random.expovariate(1 / (2 * season))) + 1)
    disc = random.choice([0, 0, 0, 5, 10, 15])
    amount = round(qty * price * (1 - disc / 100), 2)
    date_txt = random.choice([d.strftime("%Y-%m-%d"), d.strftime("%d/%m/%Y"), d.strftime("%d-%b-%Y")])
    rows.append({"Order ID": f"ORD{100000 + i}", "Order Date": date_txt, "Region": reg if random.random() > .03 else reg.lower() + " ",
                 "City": random.choice(regions[reg]), "Channel": random.choice(channels), "Category": cat, "Product": name,
                 "Unit Price": price, "Quantity": qty, "Discount %": disc,
                 "Sales Amount": f"₹{amount:,.2f}" if random.random() < .2 else amount,
                 "Customer ID": f"C{random.randint(1, 1800):05d}"})
df = pd.DataFrame(rows)
df.loc[df.sample(frac=.01, random_state=1).index, "Quantity"] = None
df.loc[df.sample(frac=.01, random_state=2).index, "City"] = None
df = pd.concat([df, df.sample(80, random_state=3)])  # duplicates
df.to_csv(ROOT / "data/raw/sales_raw.csv", index=False)
print(f"wrote {len(df)} rows")
