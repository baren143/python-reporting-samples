import pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
raw = pd.read_csv("messy_sales_export.csv", dtype=str, keep_default_na=False).head(7)
clean = pd.read_excel("cleaned_sales_report.xlsx", sheet_name="Clean data").head(7)
clean["Date"] = pd.to_datetime(clean["Date"]).dt.strftime("%Y-%m-%d")
clean["Amount"] = clean["Amount"].map(lambda v: f"{v:,.0f}")
log = pd.read_excel("cleaned_sales_report.xlsx", sheet_name="Cleaning log")
fig = plt.figure(figsize=(16, 12), dpi=100); fig.patch.set_facecolor("white")
fig.text(0.04, 0.94, "Messy spreadsheet export to a clean Excel report (Python + Pandas)", fontsize=26, weight="bold", color="#1F4E78")
fig.text(0.04, 0.905, "Sample built on dummy data", fontsize=16, color="#555")
def table(ax, df, title, color):
    ax.axis("off"); ax.set_title(title, fontsize=20, loc="left", color=color, weight="bold")
    t = ax.table(cellText=df.values, colLabels=df.columns, loc="upper left", cellLoc="left")
    t.auto_set_font_size(False); t.set_fontsize(13); t.scale(1, 2.0)
    for (r, c), cell in t.get_celld().items():
        if r == 0: cell.set_facecolor(color); cell.set_text_props(color="white", weight="bold")
table(fig.add_axes([0.04, 0.52, 0.92, 0.33]), raw, "Before: raw export", "#B23B3B")
table(fig.add_axes([0.04, 0.15, 0.92, 0.33]), clean, "After: cleaned data", "#2E7D32")
summary = "   |   ".join(f"{r.Check}: {r.Count}" for r in log.itertuples())
fig.text(0.04, 0.06, summary, fontsize=15, color="#333")
fig.savefig("cover.png")
