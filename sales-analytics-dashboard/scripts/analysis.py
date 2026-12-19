"""Step 3: Python analysis -> written insights, PNG charts and the Excel dashboard workbook."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from openpyxl import load_workbook
from openpyxl.chart import BarChart, LineChart, PieChart, Reference
from openpyxl.styles import Alignment, Font, PatternFill

ROOT = Path(__file__).resolve().parents[1]
R = ROOT / "outputs/sql_results"
CH = ROOT / "outputs/charts"
INR = lambda v: f"₹{v:,.0f}"


def load():
    return {p.stem: pd.read_csv(p) for p in R.glob("*.csv")}


def insights(q) -> str:
    k = q["kpis"].iloc[0]; tp = q["top_products"]; mt = q["monthly_trend"].copy()
    mt["year"] = mt.year_month.str[:4]
    by_year = mt.groupby("year").revenue.sum()
    yoy = (by_year.iloc[-1] / by_year.iloc[0] - 1) * 100 if len(by_year) > 1 else 0
    best_m = mt.loc[mt.revenue.idxmax()]; worst_m = mt.loc[mt.revenue.idxmin()]
    cr = q["category_by_region"]; reg = cr.groupby("region").revenue.sum().sort_values(ascending=False)
    cat = cr.groupby("category").revenue.sum().sort_values(ascending=False)
    top3 = tp.head(3); share3 = top3.revenue_share_pct.sum()
    ch = q["channel_mix"]; rc = q["repeat_customers"].iloc[0]; di = q["discount_impact"]
    lines = [
        "# Sales insights", "",
        f"- **Revenue:** {INR(k.total_revenue)} from {int(k.total_orders):,} orders and {int(k.units_sold):,} units; average order value {INR(k.avg_order_value)}.",
        f"- **Growth:** {by_year.index[-1]} revenue was {yoy:+.1f}% versus {by_year.index[0]} ({INR(by_year.iloc[-1])} vs {INR(by_year.iloc[0])}).",
        f"- **Best sellers:** {', '.join(top3['product'])} bring in {share3:.1f}% of revenue. {tp.iloc[0]['product']} alone is {tp.iloc[0].revenue_share_pct:.1f}%.",
        f"- **Most units:** {tp.sort_values('units', ascending=False).iloc[0]['product']} sells the most units; high volume does not always mean high revenue.",
        f"- **Weakest products:** {', '.join(tp.tail(2)['product'])} together are {tp.tail(2).revenue_share_pct.sum():.1f}% of revenue.",
        f"- **Seasonality:** best month {best_m.year_month} ({INR(best_m.revenue)}), weakest {worst_m.year_month} ({INR(worst_m.revenue)}).",
        f"- **Categories:** {cat.index[0]} leads with {cat.iloc[0] / cat.sum() * 100:.1f}% of revenue; {cat.index[-1]} is smallest ({cat.iloc[-1] / cat.sum() * 100:.1f}%).",
        f"- **Regions:** {reg.index[0]} is the top region ({INR(reg.iloc[0])}); {reg.index[-1]} is lowest ({INR(reg.iloc[-1])}).",
        f"- **Channels:** {ch.iloc[0].channel} leads with {INR(ch.iloc[0].revenue)}; channel split is " + ", ".join(f"{r.channel} {r.revenue / ch.revenue.sum() * 100:.0f}%" for r in ch.itertuples()) + ".",
        f"- **Customers:** {rc.repeat_rate_pct:.1f}% of {int(rc.customers):,} customers ordered more than once.",
        f"- **Discounts:** average order value is {INR(di[di.discount_pct == 0].avg_order_value.iloc[0])} with no discount and {INR(di.iloc[-1].avg_order_value)} at {int(di.iloc[-1].discount_pct)}% off.",
        "", "## Suggested actions",
        f"1. Keep {tp.iloc[0]['product']} and {tp.iloc[1]['product']} well stocked before the peak months.",
        f"2. Review pricing or promotion for {tp.iloc[-1]['product']}, the lowest-revenue product.",
        f"3. Target {reg.index[-1]} with region-specific campaigns to close the gap to {reg.index[0]}.",
        "4. Build a repeat-purchase offer, since repeat customers are the cheapest revenue to grow.",
    ]
    return "\n".join(lines) + "\n"


def charts(q):
    CH.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"figure.dpi": 120, "axes.spines.top": False, "axes.spines.right": False})
    tp = q["top_products"].sort_values("revenue")
    fig, ax = plt.subplots(figsize=(8, 5)); ax.barh(tp["product"], tp.revenue / 1e5, color="#2f6fb3")
    ax.set_xlabel("Revenue (₹ lakh)"); ax.set_title("Revenue by product"); fig.tight_layout(); fig.savefig(CH / "top_products.png"); plt.close(fig)
    mt = q["monthly_trend"]
    fig, ax = plt.subplots(figsize=(10, 4)); ax.plot(mt.year_month, mt.revenue / 1e5, marker="o", color="#2f6fb3")
    ax.set_ylabel("Revenue (₹ lakh)"); ax.set_title("Monthly revenue trend"); ax.tick_params(axis="x", rotation=60)
    fig.tight_layout(); fig.savefig(CH / "monthly_trend.png"); plt.close(fig)
    cr = q["category_by_region"].pivot(index="region", columns="category", values="revenue") / 1e5
    fig, ax = plt.subplots(figsize=(8, 5)); cr.plot(kind="bar", stacked=True, ax=ax, colormap="tab20c")
    ax.set_ylabel("Revenue (₹ lakh)"); ax.set_title("Revenue by region and category"); ax.tick_params(axis="x", rotation=0)
    ax.legend(title="Category", bbox_to_anchor=(1.02, 1), loc="upper left", frameon=False)
    fig.tight_layout(); fig.savefig(CH / "region_category.png"); plt.close(fig)


def excel(q):
    path = ROOT / "outputs/sales_dashboard.xlsx"
    clean = pd.read_csv(ROOT / "data/clean/sales_clean.csv", parse_dates=["order_date"])
    cr = q["category_by_region"].pivot(index="region", columns="category", values="revenue").reset_index()
    with pd.ExcelWriter(path, engine="openpyxl") as xw:
        pd.DataFrame().to_excel(xw, sheet_name="Dashboard")
        q["top_products"].to_excel(xw, sheet_name="Top products", index=False)
        q["monthly_trend"].to_excel(xw, sheet_name="Monthly trend", index=False)
        cr.to_excel(xw, sheet_name="Region x Category", index=False)
        q["channel_mix"].to_excel(xw, sheet_name="Channels", index=False)
        q["top_cities"].to_excel(xw, sheet_name="Top cities", index=False)
        clean.to_excel(xw, sheet_name="Clean data", index=False)
    wb = load_workbook(path)
    for ws in wb.worksheets[1:]:
        ws.freeze_panes = "A2"
        for c in ws[1]:
            c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor="2F6FB3")
        for col in ws.columns:
            ws.column_dimensions[col[0].column_letter].width = 16
    d = wb["Dashboard"]; d.sheet_view.showGridLines = False
    d["B2"] = "Sales Dashboard"; d["B2"].font = Font(size=20, bold=True)
    k = q["kpis"].iloc[0]
    tiles = [("Revenue", INR(k.total_revenue)), ("Orders", f"{int(k.total_orders):,}"), ("Units", f"{int(k.units_sold):,}"),
             ("Customers", f"{int(k.customers):,}"), ("Avg order", INR(k.avg_order_value))]
    for i, (label, val) in enumerate(tiles):
        col = 2 + i * 3
        lc = d.cell(row=4, column=col, value=label); vc = d.cell(row=5, column=col, value=val)
        lc.font = Font(color="666666"); vc.font = Font(size=16, bold=True, color="2F6FB3")
        for c in (lc, vc): c.alignment = Alignment(horizontal="left")
    tp_ws, mt_ws, cr_ws, ch_ws = wb["Top products"], wb["Monthly trend"], wb["Region x Category"], wb["Channels"]
    n = tp_ws.max_row
    bar = BarChart(); bar.type = "bar"; bar.title = "Revenue by product"; bar.style = 10
    bar.add_data(Reference(tp_ws, min_col=4, min_row=1, max_row=n), titles_from_data=True)
    bar.set_categories(Reference(tp_ws, min_col=1, min_row=2, max_row=n)); bar.height, bar.width = 9, 16; bar.legend = None
    d.add_chart(bar, "B8")
    line = LineChart(); line.title = "Monthly revenue"; line.style = 12
    line.add_data(Reference(mt_ws, min_col=2, min_row=1, max_row=mt_ws.max_row), titles_from_data=True)
    line.set_categories(Reference(mt_ws, min_col=1, min_row=2, max_row=mt_ws.max_row)); line.height, line.width = 9, 18; line.legend = None
    d.add_chart(line, "L8")
    stack = BarChart(); stack.grouping = "stacked"; stack.overlap = 100; stack.title = "Region x Category"
    stack.add_data(Reference(cr_ws, min_col=2, max_col=cr_ws.max_column, min_row=1, max_row=cr_ws.max_row), titles_from_data=True)
    stack.set_categories(Reference(cr_ws, min_col=1, min_row=2, max_row=cr_ws.max_row)); stack.height, stack.width = 9, 16
    d.add_chart(stack, "B27")
    pie = PieChart(); pie.title = "Channel mix"
    pie.add_data(Reference(ch_ws, min_col=2, min_row=1, max_row=ch_ws.max_row), titles_from_data=True)
    pie.set_categories(Reference(ch_ws, min_col=1, min_row=2, max_row=ch_ws.max_row)); pie.height, pie.width = 9, 12
    d.add_chart(pie, "L27")
    wb.save(path)
    return path


if __name__ == "__main__":
    q = load()
    text = insights(q); (ROOT / "outputs/insights.md").write_text(text, encoding="utf-8"); print(text)
    charts(q); print("Excel:", excel(q))
