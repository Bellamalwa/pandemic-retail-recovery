# ============================================================
# 04_chart.py
# Reads the Gold table and saves a grouped bar chart showing,
# for each sector: 2019 baseline, pandemic low, latest value.
# ============================================================

import duckdb
import matplotlib.pyplot as plt
import numpy as np
from pathlib import Path

Path("output").mkdir(parents=True, exist_ok=True)

con = duckdb.connect()
df = con.sql("""
    SELECT sector, baseline_2019, pandemic_low, latest_value
    FROM read_csv_auto('data/gold/recovery_summary.csv')
    ORDER BY pct_fall_from_baseline ASC
""").df()

sectors = df["sector"].tolist()
baseline = df["baseline_2019"].tolist()
low = df["pandemic_low"].tolist()
latest = df["latest_value"].tolist()

x = np.arange(len(sectors))
width = 0.25

fig, ax = plt.subplots(figsize=(11, 6))
ax.bar(x - width, baseline, width, label="2019 baseline", color="#4C72B0")
ax.bar(x,         low,      width, label="Pandemic low",  color="#C44E52")
ax.bar(x + width, latest,   width, label="Latest value",  color="#55A868")

ax.set_ylabel("Index (2019 average = each sector's own baseline)")
ax.set_title("Pandemic Retail Recovery: hit and rebound by sector")
ax.set_xticks(x)
ax.set_xticklabels(sectors, rotation=20, ha="right")
ax.legend()
ax.grid(axis="y", alpha=0.3)

plt.tight_layout()
plt.savefig("output/recovery_chart.png", dpi=150)
print("Chart saved to output/recovery_chart.png")