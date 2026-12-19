# Power BI dashboard: build guide (about 45 to 60 minutes)

Everything the dashboard needs is ready: clean star-schema tables, DAX measures, a colour theme and the page layout below. The `.pbix` file is built in Power BI Desktop (free, Windows) from these files.

## 1. Load the data
1. Power BI Desktop > **Get data** > **Text/CSV**. Load these four files from `data/clean/`:
   `fact_sales.csv`, `dim_product.csv`, `dim_geo.csv`, `dim_date.csv`.
2. In Power Query, check types: `order_date` and `date` = Date; `sales_amount` = Decimal; `quantity`, `discount_pct`, ids = Whole number. **Close & Apply**.

## 2. Model (Model view)
| From (many) | To (one) |
|---|---|
| fact_sales[product_id] | dim_product[product_id] |
| fact_sales[geo_id] | dim_geo[geo_id] |
| fact_sales[order_date] | dim_date[date] |
- Single direction, one-to-many. Right-click `dim_date` > **Mark as date table** > `date`.
- `dim_date[month]`: Column tools > **Sort by column** > `month_num`.
- Hide the id columns in report view.

## 3. Measures
Create a blank table named `_Measures` (Enter data, then delete the column) and add every measure from `measures.dax`. Format revenue measures as Currency (₹, 0 decimals) and the % measures as Percentage.

## 4. Theme
View > Themes > **Browse for themes** > `theme.json`.

## 5. Page 1: Overview
| Area | Visual | Fields |
|---|---|---|
| Top row | 5 **Cards** | Total Revenue, Total Orders, Units Sold, Customers, Avg Order Value |
| Top right | Card | Revenue YoY % (conditional colour: green > 0, red < 0) |
| Left | **Clustered bar** | Axis dim_product[product], Value Total Revenue, sorted descending |
| Right | **Line chart** | Axis dim_date[year_month], Values Total Revenue and Revenue LY |
| Bottom left | **Stacked column** | Axis dim_geo[region], Legend dim_product[category], Value Total Revenue |
| Bottom right | **Donut** | Legend fact_sales[channel], Value Total Revenue |
| Left edge | **Slicers** | dim_date[year], dim_date[quarter], dim_geo[region], dim_product[category], fact_sales[channel] |

## 6. Page 2: Product deep dive
- **Table**: product, category, Units Sold, Total Revenue, Revenue Share %, Product Rank (data bars on revenue).
- **Matrix**: rows dim_product[category] > product, columns dim_date[year], values Total Revenue.
- **Scatter**: X Units Sold, Y Total Revenue, details product (shows volume vs value).

## 7. Page 3: Trends and customers
- Line: Revenue 3M Rolling by date.
- Clustered column: dim_date[month] x Total Revenue, legend dim_date[year] (festive peak shows in Oct/Nov).
- Cards: Repeat Customers, Repeat Rate %. Column: Avg Order Value by discount_pct.
- Map or filled map: dim_geo[city] sized by Total Revenue.

## 8. Finish
- Add **drill-through** from Overview to Product deep dive on `product`.
- Turn on **Edit interactions** so clicking a bar filters the other visuals.
- Save as `sales_dashboard.pbix`. Publish to Power BI Service if you want it online.

## Check your numbers
With the sample data, the cards should show Revenue ₹2,67,30,961, Orders 6,000, Units 16,554, Customers 1,740, Avg Order Value ₹4,455. These match `outputs/sql_results/kpis.csv`.
