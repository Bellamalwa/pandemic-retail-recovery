# Pandemic Retail Recovery

## What this project is

A pipeline that pulls the ONS Retail Sales Index from the ONS Beta
API, cleans it and answers:

Which retail sectors were hit hardest during the pandemic, and which
have fully recovered to their 2019 sales levels?

![Pandemic Retail Recovery chart](output/recovery_chart.png)

Supporting questions it also answers:
- How far did each sector fall from its 2019 baseline during the pandemic?
- Which sectors have fully recovered, and which are still below?
- How large is the remaining gap for sectors that haven't recovered?

## The problem it solves

National retail headlines say things like "retail sales rose 0.3%". They
don't tell a category manager whether their sector was hit harder than
average, or whether it has recovered to its pre-pandemic level. This
pipeline computes each sector's own 2019 baseline, its pandemic low, and
its latest value, so the comparison is fair and explicit.

## Who it's for

A retail analyst or category manager who wants a quick, evidence-based
answer to "how badly was my sector hit, and has it recovered?" — without
wrangling the ONS API themselves.


## Architecture

The pipeline follows a medallion architecture (Bronze → Silver → Gold):
```text
ONS Beta API 
│ (01_extract_bronze.py)
▼
┌─────────────┐ raw CSV, untouched, version 45
│ BRONZE │ 45,700 rows × 12 columns
└─────────────┘
│ (02_transform_silver.py)
▼
┌─────────────┐ filtered to chained volume, seasonally adjusted,
│ SILVER │ 5 sectors; time, sector, index_value
└─────────────┘ 2,285 rows
│ (03_aggregate_gold.py)
▼
┌─────────────┐    one row per sector, 8 columns
│ GOLD │ baseline, pandemic low, latest, % fall,
└─────────────┘    % change vs baseline, remaining gap
│ (04_chart.py)
|output/recovery_chart.png
```

**Bronze** is the audit trail — the exact bytes the ONS returned. Every later
layer can be rebuilt from it without calling the API again.

**Silver** is where the cleaning decisions live: one filter on `Prices`,
one on `SeasonalAdjustment`, five sectors selected. Nothing is aggregated
here; it is still one row per sector per month.

**Gold** is the business-ready table. It answers the three sub-questions
in eight columns, one row per sector.

Each layer is a separate script, so one can re-run Gold without re-downloading
Bronze, or re-download Bronze without touching Silver.

## How it works

**Bronze** — the raw CSV pulled from the ONS Beta API, saved untouched
in `data/bronze/`. The script reads the latest version number from the
API response, so a new ONS release is picked up automatically.

**Silver** — filtered to chained volume index level, seasonally adjusted,
and the five chosen sectors. Columns renamed to `time`, `sector`,
`index_value`. One row per sector per month.

**Gold** — one table, one row per sector, eight columns: 2019 baseline,
pandemic low, low month, percentage fall, latest value, percentage change
vs baseline, and remaining gap. Answers all three sub-questions.

**Data source** — `https://api.beta.ons.gov.uk/v1`, dataset
`retail-sales-index`, edition `time-series`. The extraction script reads
the latest version's CSV link from the API, not a hard-coded URL.

## Key cleaning decisions

1. **Chained volume, not value.** Volume counts things sold; value counts
   money taken and rises with inflation. A category manager cares about
   real demand, so volume is the right lens.
2. **Index level, not percentage change.** The `Prices` column mixes
   index levels with month-on-month and year-on-year changes. Only the
   level can be compared to a 2019 baseline.
3. **Seasonally adjusted.** Retail spikes every December; unadjusted data
   would make December look like recovery and January like a crash.
4. **Each sector's own 2019 average as baseline, not a hard-coded 100.**
   The sectors do not share the same 2019 base (household goods averaged
   111, non-store 89). Using a common 100 would mistake pre-existing
   differences for pandemic recovery.
5. **Percentage change from own baseline, not raw index points.** Because
   baselines differ, raw points would unfairly penalise high-baseline
   sectors.
6. **Pandemic low = single lowest month in 2020–2021.** Simple and
   defensible: "the worst month of the pandemic."
7. **Latest value = average of the most recent 3 months.** One month can
   be a one-off; a 3-month average is a more stable "current state."
8. **Great Britain scope.** The dataset covers GB, not the UK — Northern
   Ireland is excluded. Stated as a limitation.
9. **Non-store retailing as an ecommerce proxy.** It's the closest
   available series, but it also includes market stalls.

## What the results show

- **Clothing was hit hardest**: −68.6% from its 2019 average, bottoming in
  April 2020. It has almost recovered, but is still 2.5% below 2019.
- **Household goods** fell −51.1% and is closer to recovery, but still
  7.3% below its 2019 baseline.
- **Food** was barely affected at the pandemic low, but is now trending
  down — 5.1% below its 2019 baseline today.
- **Non-store retail** was not hit by the pandemic and has climbed steadily:
  it is now **22.2% above** its 2019 baseline, consistent with more people
  shopping online.
- **All retailing excluding fuel** has recovered, sitting at roughly 2019
  levels (+0.1%).

## How to run it

```bash
git clone https://github.com/bellamalwa/pandemic-retail-recovery.git
cd pandemic-retail-recovery
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 1. pull the latest CSV from the ONS API (needs network)
python src/01_extract_bronze.py

# 2. filter to chained volume, 5 sectors (no network)
python src/02_transform_silver.py

# 3. compute the recovery summary (no network)
python src/03_aggregate_gold.py

# 4. build the chart (no network)
python src/04_chart.py
```

## PROJECT STRUCTURE 
```text
pandemic-retail-recovery/
├── src/
│   ├── 01_extract_bronze.py      # ONS API → data/bronze/
│   ├── 02_transform_silver.py    # filter + clean → data/silver/
│   ├── 03_aggregate_gold.py      # recovery summary → data/gold/
│   └── 04_chart.py               # → output/recovery_chart.png
├── data/
│   ├── bronze/                   # raw ONS CSV (untouched)
│   ├── silver/                   # filtered, 5 sectors
│   └── gold/                     # recovery_summary.csv
├── output/
│   └── recovery_chart.png
├── .gitignore
├── README.md
├── DATANOTES.md
├── scratch.ipynb
└── requirements.txt
```

### What I'd explore next

- Add ONS inflation data for each sector to test whether the remaining
gaps are volume-driven or price-driven.
- Regional breakdowns, if the ONS publishes finer geography for this
index.
- A small Streamlit app so a user can pick a sector and see its series.
- Scheduling the extract to run monthly, so the Gold table updates
automatically when a new ONS version is released.