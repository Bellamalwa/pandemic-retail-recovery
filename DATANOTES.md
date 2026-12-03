# Data Notes — Pandemic Retail Recovery

Working notes on the data, the decisions taken.

## 1. What the data is

- Source: ONS Beta API, `https://api.beta.ons.gov.uk/v1`
- Dataset: `retail-sales-index`, edition `time-series`
- Latest version at time of writing: **45**
- Raw file: `data/bronze/retail-sales-index.csv` — **45,700 rows × 12 columns**
- Coverage: **January 1988 – January 2026**, monthly, Great Britain

### Confirmed data facts

- The `Prices` column mixes **index levels** and **percentage changes**
  in the same column. There are 10 distinct values, each with 4,570 rows.
- `v4_1` is the numeric value column. It holds index levels (e.g. 113.7,
  105.6, 104.0) for level series and percentages (e.g. 3.0, −2.1) for
  change series. It was renamed to `index_value` in Silver.
- `Time` is formatted `Jan-26`, i.e. `%b-%y`. Parsed with
  `TRY_STRPTIME(time, '%b-%y')`.
- `SeasonalAdjustment` has a single value: `'Seasonally Adjusted'`.
- `Geography` has a single value: `'Great Britain'` (Northern Ireland is
  not included).
- Data is sorted newest-first in the raw file, so rows cannot be selected
  by position — always filter by date.

## 2. Why chained volume, not value

- **Value** = money taken. It rises with inflation, so a shop selling
  fewer items at higher prices can still look healthy.
- **Volume** = quantity of goods sold, with price changes removed. This
  is the right base for asking whether a sector has really recovered.

**Interview answer:** *"I used chained volume because it measures how many
things were sold, not how much money was taken. Money goes up with
inflation; volume doesn't. That's why volume is the right measure for
asking whether a sector has really recovered."*

## 3. Why the index level, not the percentage change

- **Level** = where a sector has landed (e.g. 104 = 4% more stuff sold
  than in 2019). Comparable to a baseline.
- **Change** = how fast it is moving (e.g. +2.1% since last month). Not
  comparable to a baseline.

**answer:** *"I used the index level, not the percentage change,
because I need to know where each sector has landed, not how fast it's
moving."*

## 4. What "2019 = 100" means

2019 is the fixed reference point: every month is expressed relative to
it, because it is the last full year before the pandemic. So "100" means
"normal, pre-pandemic" — though each sector's own 2019 average sits
slightly above or below 100, which is why each sector's own average is
used as its baseline (see §6).

## 5. The five sectors and why

| Sector | Role |
|---|---|
| Textile, clothing and footwear stores | discretionary — people can delay buying |
| Household goods stores | discretionary — people can delay buying |
| Predominantly food stores | essential need — people can't skip it |
| Non-store retailing | ecommerce proxy (also includes market stalls) |
| All retailing excluding automotive fuel | benchmark — "the average shop" |

**answer:** *"Clothing and household goods are things people can
delay, food is the thing they can't, non-store is the online stand-in, and
all-retail-excluding-fuel is the average to compare against."*

## 6. Each sector's own 2019 baseline, not a hard-coded 100

The sectors do **not** share the same 2019 base:

| Sector | 2019 average |
|---|---|
| All retailing excluding automotive fuel | 102.78 |
| Household goods stores | 110.97 |
| Non-store retailing | 89.49 |
| Predominantly food stores | 104.63 |
| Textile, clothing and footwear stores | 103.01 |

**answer:** *"Each sector's 2019 average differs (household goods
averaged 111, non-store 89), so I used each sector's own 2019 average as
its baseline rather than assuming a common 100. Otherwise pre-existing
differences would be mistaken for pandemic recovery."*

## 7. Percentage change from own baseline, not raw index points

Because the baselines differ, raw index points would unfairly penalise
high-baseline sectors. Falls and gaps are therefore expressed as a
percentage of each sector's own baseline.

**answer:** *"Because the sectors had different 2019 baselines
(111 vs 89), I measured falls as a percentage of each sector's own
baseline, so pre-existing differences don't distort the comparison."*

## 8. Gold-layer metric definitions (decisions taken)

- **2019 baseline** = average of the 12 monthly values in 2019.
  - Why: a single month can be a seasonal outlier; 12 months is robust.
- **Pandemic low** = the single lowest month in 2020–2021, with the month
  recorded.
  - Why: simple and defensible — "the worst month of the pandemic".
- **Latest value** = average of the 3 most recent months (Nov 2025 –
  Jan 2026).
  - Why: one month can be a one-off; a 3-month average is a more stable
    "current state".
- **Remaining gap** = `max(0, own 2019 average − latest value)`.
  - Why: zero for recovered sectors; positive only for those still below.

## 9. The three sub-questions, restated against the final method

- **Which sectors were hit hardest?** The sector with the biggest
  *percentage* fall from *its own 2019 average* was hit hardest.
- **Which have recovered?** Every sector is checked: `latest value ≥ own
  2019 average` = recovered; below = still below.
- **How large is the remaining gap?** For every sector still below its
  own 2019 average, gap = own 2019 average − latest value.

## 10. Headline findings

- **Clothing** was hit hardest: −68.6% from its 2019 average, bottoming in
  April 2020. It has almost recovered, but is still 2.5% below 2019.
  You can't try on clothes in lockdown.
- **Household goods** fell −51.1% and is closer to recovery, but still
  7.3% below its 2019 baseline.
- **Food** was barely affected at the pandemic low (+0.4% versus baseline),
  but is now trending down — 5.1% below its 2019 baseline today, possibly
  as people returned to eating out.
- **Non-store retail** was not hit by the pandemic and has climbed
  steadily: it is now +22.2% above its 2019 baseline — the "ecommerce grew
  during the pandemic and stayed grown" story.
- **All retailing excluding fuel** has recovered, sitting at roughly 2019
  levels (+0.1%).

## 11. How the Gold query works 

Gold splits the problem into three small questions — what was 2019, what
was the low, what's the latest — computes each separately as a named
temporary result (a CTE, or "sticky note"), then joins them by sector and
does the percentage maths.

- `ROW_NUMBER() OVER (PARTITION BY sector ORDER BY index_value ASC)` ranks
  each sector's 2020–2021 months from lowest to highest; keeping rank 1
  gives the single lowest month per sector.
- `ROW_NUMBER() OVER (PARTITION BY sector ORDER BY dt DESC)` ranks months
  newest-first; keeping ranks 1–3 gives the three most recent months.

## 12. Limitations to state openly

- **Great Britain only.** Northern Ireland is not in the dataset.
- **Non-store retailing is a proxy.** It includes market stalls, not just
  online retailers.
- **The 2019 baseline is a choice.** It is the last full pre-pandemic
  year, but it is a choice, and an unusual year for some sectors.
- **Sector-level indices are not all centred on 100.** Each sector's own
  2019 average is used instead of assuming a common 100.