# ============================================================
# 03_aggregate_gold.py
# Reads Silver, computes the recovery summary, saves to Gold.
# ============================================================

import duckdb
from pathlib import Path

Path("data/gold").mkdir(parents=True, exist_ok=True)

con = duckdb.connect()

con.execute("""
    CREATE VIEW silver AS
    SELECT
        TRY_STRPTIME(time, '%b-%y') AS dt,
        sector,
        index_value
    FROM read_csv_auto('data/silver/retail_filtered.csv')
""")

con.execute("""
    COPY (
        WITH baseline AS (
            SELECT sector, AVG(index_value) AS baseline_2019
            FROM silver
            WHERE dt BETWEEN DATE '2019-01-01' AND DATE '2019-12-31'
            GROUP BY sector
        ),
        low AS (
            SELECT sector, index_value AS pandemic_low, dt AS low_month
            FROM (
                SELECT sector, index_value, dt,
                       ROW_NUMBER() OVER (PARTITION BY sector ORDER BY index_value ASC) AS rn
                FROM silver
                WHERE dt BETWEEN DATE '2020-01-01' AND DATE '2021-12-31'
            )
            WHERE rn = 1
        ),
        latest AS (
            SELECT sector, AVG(index_value) AS latest_value
            FROM (
                SELECT sector, index_value,
                       ROW_NUMBER() OVER (PARTITION BY sector ORDER BY dt DESC) AS rn
                FROM silver
            )
            WHERE rn <= 3
            GROUP BY sector
        )
        SELECT
            b.sector,
            ROUND(b.baseline_2019, 2) AS baseline_2019,
            ROUND(l.pandemic_low, 2) AS pandemic_low,
            STRFTIME(l.low_month, '%b-%y') AS low_month,
            ROUND((l.pandemic_low - b.baseline_2019) / b.baseline_2019 * 100, 1)
                AS pct_fall_from_baseline,
            ROUND(t.latest_value, 2) AS latest_value,
            ROUND((t.latest_value - b.baseline_2019) / b.baseline_2019 * 100, 1)
                AS pct_change_vs_baseline,
            ROUND(GREATEST(0, b.baseline_2019 - t.latest_value), 2)
                AS remaining_gap_points
        FROM baseline b
        JOIN low l USING (sector)
        JOIN latest t USING (sector)
        ORDER BY pct_fall_from_baseline ASC
    ) TO 'data/gold/recovery_summary.csv' (HEADER, DELIMITER ',')
""")

print("Gold written to data/gold/recovery_summary.csv")