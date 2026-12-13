# Messy sales export to clean Excel report

![cover](cover.png)

A Python script that cleans a messy sales export and writes a formatted Excel workbook. The data is made up.

## What it does

- Puts dates written in different formats (`2026-11-02`, `02/11/2026`, `02-Nov-2026`) into one format
- Fixes inconsistent shop and product names (`lake view`, `LAKE VIEW` become `Lake View`)
- Cleans amounts and removes duplicate rows
- Moves rows with a missing quantity to a **Needs review** sheet instead of guessing
- Writes sheets for clean data, totals by shop, totals by product, rows to review and a cleaning log

On the sample file: 232 rows in, 12 duplicates removed, 8 rows set aside, 212 clean rows out.

## Run it

```bash
python make_messy_data.py          # writes messy_sales_export.csv (dummy data)
python clean_report.py messy_sales_export.csv cleaned_sales_report.xlsx
```

`cleaned_sales_report.xlsx` in this folder is the output from that run.
