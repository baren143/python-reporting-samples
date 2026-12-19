# Python reporting samples

Small, working Python samples for everyday business reporting. All data in this repository is made up for demonstration.

| Folder | What it does |
| --- | --- |
| [excel-cleaner](excel-cleaner) | Turns a messy sales export (CSV) into a clean, formatted Excel report |
| [telegram-report-bot](telegram-report-bot) | Sends a daily sales summary to a Telegram chat |
| [fastapi-report-api](fastapi-report-api) | Serves sales figures as JSON through a small, tested FastAPI service |
| [file-integrity-scanner](file-integrity-scanner) | Scans a folder, records SHA-256 hashes in SQLite, finds changed and duplicate files, writes JSON, CSV or text reports |
| [batch-image-resizer](batch-image-resizer) | Resizes a folder of images to a set size, with a double-click Windows launcher |
| [data-automation-tool](data-automation-tool) | Combines messy Excel and CSV files into one clean Excel report with a summary |
| [sales-analytics-dashboard](sales-analytics-dashboard) | Data cleaning, SQL queries, written insights, an Excel dashboard and a Power BI build guide |

## Setup

```bash
pip install -r requirements.txt
```

Then follow the README in each folder. The four newer folders each have their own `requirements.txt`.
