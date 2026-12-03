# ============================================================
# 03_transform_silver.py
# Reads Bronze, cleans it and saves to Silver.
# ============================================================
import duckdb
from pathlib import Path

# Step 1: make sure the output folder exists
Path("data/silver").mkdir(parents=True, exist_ok=True)

# Step 2: connect to DuckDB (in-memory, same as your notebook)
con = duckdb.connect()

# Step 3: point it at the Bronze CSV (same as your notebook cell 1)
con.execute("""
    CREATE VIEW bronze AS
    SELECT * FROM read_csv_auto('data/bronze/retail-sales-index.csv')
""")

# Step 4: Silver query 
con.execute("""
    COPY (
        SELECT
            "Time" AS time,
            "UnofficialStandardIndustrialClassification" AS sector,
            "v4_1" AS index_value
        FROM bronze
        WHERE "Prices" = 'Chained volume of retail sales'
          AND "SeasonalAdjustment" = 'Seasonally Adjusted'
          AND "UnofficialStandardIndustrialClassification" IN (
                'Textile, clothing and footwear stores',
                'Household goods stores',
                'Non-store retailing',
                'Predominantly food stores',
                'All retailing excluding automotive fuel'
          )
    ) TO 'data/silver/retail_filtered.csv' (HEADER, DELIMITER ',')
""")

# Step 5: confirm it worked
result = con.sql("SELECT COUNT(*) AS n FROM read_csv_auto('data/silver/retail_filtered.csv')").fetchall()
print(f"Silver rows: {result[0][0]}")