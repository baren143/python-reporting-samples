# Data Automation Tool

Drop your Excel or CSV files into a folder, run the tool, and get one clean, combined Excel report with a summary, without doing it by hand.

**What it does on every run**
1. Reads every `.csv`, `.xlsx`, `.xls` and `.xlsm` file in the input folder (every sheet of each workbook).
2. Combines them and tidies column names (`Order Date` becomes `order_date`).
3. Cleans the data: trims spaces, removes empty rows and exact duplicates, turns text like `₹1,200` or `$3.50` into numbers, and reads mixed date formats.
4. Writes `output/report_<date_time>.xlsx` with three sheets: **Overview** (what was cleaned), **Summary** (totals by your chosen groups) and **Clean data**, plus a matching `clean_<date_time>.csv`.
5. Logs every run to `output/run.log`. A bad file is logged and skipped; the rest still process.

## Setup on Windows (one time)
1. Install Python 3.10 or newer from https://www.python.org/downloads/ and tick **"Add Python to PATH"**.
2. Open Command Prompt in this folder and run `pip install -r requirements.txt`.

## Run it
- Double-click `run.bat`, or run `python run_tool.py --config config.ini`.
- Try it first with the files in `sample_input` (two months of sample orders, with duplicates and messy values on purpose).

## Point it at your own data
Edit `config.ini`:
```
input_dir = C:\Data\incoming
output_dir = C:\Data\reports
group_by = Region, Product
sum_columns = Amount, Quantity
date_columns = Order Date
archive_processed = true
```
Column names can be in any case or spacing. Leave `group_by` empty if you only want the cleaned, combined file.

## Run it automatically every day
1. Open **Task Scheduler** > **Create Basic Task**.
2. Choose a daily time, then **Start a program**.
3. Program: the full path to `run.bat`. Start in: this folder.
With `archive_processed = true`, handled files move to `input\processed`, so each run only picks up new files.

## Tests
`pip install pytest` then `python -m pytest tests`
