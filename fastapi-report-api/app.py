"""Small FastAPI service that serves sales report figures from a CSV.

Run: uvicorn app:app --reload   then open /docs for the interactive API page.
"""
from datetime import date
from fastapi import FastAPI, HTTPException
import pandas as pd

DATA = pd.read_csv("sales.csv", parse_dates=["date"])
app = FastAPI(title="Sales Report API", version="1.0", description="Sample API on dummy data")

@app.get("/health")
def health():
    return {"status": "ok", "rows": len(DATA)}

@app.get("/summary")
def summary(start: date | None = None, end: date | None = None):
    df = DATA
    if start: df = df[df.date >= pd.Timestamp(start)]
    if end: df = df[df.date <= pd.Timestamp(end)]
    if df.empty:
        raise HTTPException(404, "No rows in that date range")
    return {"from": df.date.min().date(), "to": df.date.max().date(),
            "units": int(df.qty.sum()), "revenue": int(df.amount.sum()),
            "by_item": {k: int(v) for k, v in df.groupby("item").amount.sum().items()}}

@app.get("/daily/{day}")
def daily(day: date):
    df = DATA[DATA.date == pd.Timestamp(day)]
    if df.empty:
        raise HTTPException(404, f"No sales on {day}")
    return {"date": day, "units": int(df.qty.sum()), "revenue": int(df.amount.sum()),
            "low_stock": df[df.stock_left < 10].item.tolist()}
