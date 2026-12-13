# Daily sales report bot for Telegram

![cover](cover.png)

A Python bot that reads a day's sales data and sends a short summary to a Telegram chat. The data is made up.

The message gives units sold, revenue, the change against the day before, the top item and items running low on stock.

## Run it

```bash
python make_dummy_sales.py         # writes sales.csv (dummy data)
python report_bot.py sales.csv     # summary for the latest day
python report_bot.py sales.csv 2026-12-10
```

Without a bot token it prints the message instead of sending it (see `sample_output.txt`). To send it to Telegram, set two environment variables first:

```bash
export TELEGRAM_BOT_TOKEN=...   # from @BotFather
export TELEGRAM_CHAT_ID=...
```

To send it every day, run the same command on a schedule with cron or Windows Task Scheduler.
