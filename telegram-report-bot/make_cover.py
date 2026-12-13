import pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from report_bot import build_summary
df = pd.read_csv("sales.csv", parse_dates=["date"])
msg = build_summary(df, df.date.max())
fig = plt.figure(figsize=(16, 12), dpi=100); fig.patch.set_facecolor("#e8eef3")
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 16); ax.set_ylim(0, 12); ax.axis("off")
ax.add_patch(FancyBboxPatch((0, 10.8), 16, 1.2, boxstyle="square", fc="#2b5278", ec="none"))
ax.text(0.6, 11.5, "Daily sales report bot for Telegram (Python)", color="white", fontsize=28, weight="bold", va="center")
ax.text(0.6, 11.05, "Message below is the script's real output on dummy data", color="#c9d9e8", fontsize=16, va="center")
ax.add_patch(FancyBboxPatch((0.8, 4.6), 8.4, 5.4, boxstyle="round,pad=0.2,rounding_size=0.4", fc="white", ec="#c9d3dc"))
for i, line in enumerate(msg.split("\n")):
    ax.text(1.3, 9.4 - i * 0.95, line, fontsize=21 if i else 23, weight="bold" if i == 0 else "normal", color="#1f2d3a", va="top")
daily = df.groupby("date").amount.sum()
cax = fig.add_axes([0.62, 0.40, 0.34, 0.42])
cax.bar(daily.index.strftime("%d %b"), daily.values, color="#4a90c2")
cax.set_title("Revenue per day (source data)", fontsize=17); cax.tick_params(axis="x", rotation=60, labelsize=11); cax.tick_params(axis="y", labelsize=12)
for s in ("top", "right"): cax.spines[s].set_visible(False)
ax.text(0.8, 3.4, "Reads a CSV export   >   builds the summary   >   sends it with the Telegram Bot API", fontsize=19, color="#2b5278")
ax.text(0.8, 2.6, "Can be run on a schedule with cron; prints the message when no bot token is set.", fontsize=16, color="#5b6b78")
fig.savefig("cover.png", facecolor=fig.get_facecolor())
