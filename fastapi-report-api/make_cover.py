import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
blocks = open("sample_responses.txt").read().strip().split("GET ")[1:]
fig = plt.figure(figsize=(16, 12), dpi=100); fig.patch.set_facecolor("#f4f6f8")
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 16); ax.set_ylim(0, 12); ax.axis("off")
ax.add_patch(FancyBboxPatch((0, 10.8), 16, 1.2, boxstyle="square", fc="#05998b", ec="none"))
ax.text(0.6, 11.5, "Sales report API with FastAPI (Python)", color="white", fontsize=28, weight="bold", va="center")
ax.text(0.6, 11.05, "Real responses from the sample on dummy data", color="#d8f3ef", fontsize=16, va="center")
eps = [("GET", "/health", "service check"), ("GET", "/summary?start=&end=", "totals for a date range, by item"), ("GET", "/daily/{date}", "one day's figures and low-stock items")]
ax.text(0.8, 10.1, "Endpoints", fontsize=20, weight="bold", color="#1f2d3a")
for i, (m, p, d) in enumerate(eps):
    y = 9.4 - i * 0.6
    ax.add_patch(FancyBboxPatch((0.8, y - 0.2), 0.9, 0.42, boxstyle="round,pad=0.02", fc="#61affe", ec="none"))
    ax.text(1.25, y, m, fontsize=14, color="white", weight="bold", ha="center", va="center")
    ax.text(1.95, y, p, fontsize=16, family="DejaVu Sans Mono", va="center", color="#1f2d3a")
    ax.text(7.2, y, d, fontsize=15, va="center", color="#5b6b78")
for j, b in enumerate(blocks):
    x = 0.8 + j * 7.4
    url, body = b.split("\n", 1)
    ax.add_patch(FancyBboxPatch((x, 1.2), 6.9, 6.0, boxstyle="round,pad=0.1,rounding_size=0.2", fc="#1e2a35", ec="none"))
    ax.text(x + 0.3, 6.85, "GET " + url, fontsize=13, family="DejaVu Sans Mono", color="#7fdbca", va="top")
    ax.text(x + 0.3, 6.25, body, fontsize=13, family="DejaVu Sans Mono", color="#e6edf3", va="top", linespacing=1.4)
ax.text(0.8, 0.55, "Includes automated tests (pytest, 3 passing) and an interactive /docs page.", fontsize=16, color="#1f2d3a")
fig.savefig("cover.png", facecolor=fig.get_facecolor())
