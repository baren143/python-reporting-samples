# Sales Analytics Dashboard and Insights

End-to-end sales analysis: data cleaning, SQL queries, Python analysis with written insights, an Excel dashboard and a Power BI dashboard.

## What's inside
| Folder | Contents |
|---|---|
| `data/raw/` | Raw sales file (sample data; replace with your own file) |
| `data/clean/` | Cleaned data plus star-schema tables for SQL and Power BI |
| `sql/queries.sql` | KPIs, best-selling products, monthly trend, year-on-year, region x category, top cities, channel mix, discount impact, repeat customers |
| `scripts/` | `clean_data.py`, `run_sql.py`, `analysis.py`, `make_sample_data.py` |
| `outputs/` | `insights.md`, `sales_dashboard.xlsx` (KPI tiles + 4 charts + data sheets), PNG charts, SQL results, cleaning log |
| `powerbi/` | `POWER_BI_BUILD_GUIDE.md`, `measures.dax` (17 measures incl. YoY, YTD, rank, repeat rate), `theme.json` |

## Run it
1. Install Python 3.10+ and run `pip install -r requirements.txt`.
2. Put your sales file at `data/raw/sales_raw.csv` (or keep the sample).
3. Run `python run_all.py`. It cleans the data, builds a SQLite database, runs every query and writes all outputs.
4. Build the Power BI report from `data/clean/` with `powerbi/POWER_BI_BUILD_GUIDE.md`.

## Adapting to your own data
Column names expected by `clean_data.py`: Order ID, Order Date, Region, City, Channel, Category, Product, Unit Price, Quantity, Discount %, Sales Amount, Customer ID. If your file uses other names, add a rename map at the top of `clean()`; everything after that works unchanged.

## Cleaning steps
Trims spaces and fixes case, removes duplicate orders, reads mixed date formats (2025-01-05, 05/01/2025, 05-Jan-2025), converts text amounts like ₹1,200.00 to numbers, fills missing quantity from amount / net price, marks missing city as Unknown. Every count is logged in `outputs/cleaning_log.csv`.

## Tests
`pip install pytest` then `python -m pytest tests`
