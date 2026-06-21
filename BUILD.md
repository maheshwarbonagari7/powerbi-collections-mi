# BUILD GUIDE — Collections & Credit-Risk MI Dashboard

A step-by-step walkthrough to build the `.pbix` in Power BI Desktop from the files in
this repo. Allow ~30–45 minutes. No prior data needed beyond the three CSVs in `data/`.

---

## Step 0 — Prerequisites
- Power BI Desktop (free, Windows). Mac users: use a Windows VM or Power BI Service.
- The three CSVs from `data/`: `dim_account.csv`, `dim_date.csv`, `fact_arrears.csv`.

## Step 1 — Import the data
1. **Home → Get data → Text/CSV**. Import each of the three files in turn.
2. In the preview, click **Transform Data** (don't just Load) so you can set types.
3. In Power Query, confirm column types:
   - `fact_arrears`: `snapshot_date` → Date; `balance` → Decimal Number; `bucket_order`,
     `in_arrears`, `account_id` → Whole Number; the rest Text.
   - `dim_account`: `account_id` → Whole Number; `original_amount` → Decimal; `open_date` → Date.
   - `dim_date`: `snapshot_date` → Date; `year`, `month` → Whole Number.
4. **Close & Apply**.

## Step 2 — Build the model (relationships)
Go to **Model view**. Create these relationships (drag field to field):

| From (one side) | To (many side) | Cardinality | Cross-filter |
|---|---|---|---|
| `dim_date[snapshot_date]` | `fact_arrears[snapshot_date]` | 1 : * | Single |
| `dim_account[account_id]` | `fact_arrears[account_id]` | 1 : * | Single |

Then select `dim_date` → **Table tools → Mark as date table** → choose `snapshot_date`.

> Keep filters flowing **from** the dimensions **into** the fact. This is the standard
> star-schema setup and keeps the DAX simple and fast.

## Step 3 — Sort the DPD bucket correctly
So buckets display Current → 90+ rather than alphabetically:
1. Select `fact_arrears[dpd_bucket]` in the Data pane.
2. **Column tools → Sort by column → `bucket_order`**.

## Step 4 — Add the measures
Open `dax/measures.dax`. For each measure: **Modeling → New measure**, paste the
definition (the part after the measure name and `=`), and name it to match. Tip: create a
blank table called `_Measures` (Enter data → empty) and home all measures there to keep
the model tidy.

Start with the base measures (Total Book Balance, Account Count, Arrears Rate %), confirm
they return sensible numbers in a card, then add the bucket, IFRS 9 and transition measures.

## Step 5 — Page 1: Portfolio Overview
- **5 KPI cards** across the top: Total Book Balance, Arrears Rate %, % Balance in Arrears,
  Default Rate %, Stage 3 Coverage %. (Format Arrears/Default/Stage 3 as %.)
- **Line chart**: Axis = `dim_date[snapshot_date]`, Values = Arrears Rate %.
- **Stacked column chart**: Axis = `snapshot_date`, Legend = `dpd_bucket`,
  Values = Total Book Balance — shows bucket migration of balance over time.
- **Slicers**: `dim_account[product]`, `[region]`, `[risk_grade]`.

## Step 6 — Page 2: Roll-Rate & Migration
- **Cards / line charts**: Cure Rate %, Roll Rate Current to 1-30 %, Roll Rate 61-90 to
  Default % — each trended on `snapshot_date`.
- **Matrix**: Rows = `dpd_bucket`, Columns = `dim_date[month_name]`, Values =
  Account Count — a visual migration grid.
- Add a short text box explaining that roll/cure rates compare each account's bucket
  month-on-month (good talking point in interviews).

## Step 7 — Page 3: IFRS 9 & Risk Segmentation
- **Donut / stacked bar**: `ifrs9_stage` by Total Book Balance.
- **Clustered bar**: Stage 3 Coverage % by `product` and by `risk_grade`.
- **Matrix**: Rows = `region` + `product`, Values = Arrears Rate %, % Balance in Arrears.

## Step 8 — Polish
- Apply a consistent theme (**View → Themes**) — a restrained corporate palette reads best
  for MI. Navy/grey suits a credit-risk audience.
- Add a title bar and a "Data as of {latest snapshot}" card using
  `= "Data as of " & FORMAT(MAX(dim_date[snapshot_date]), "MMM yyyy")`.
- Check every visual responds to the slicers.

## Step 9 — Publish & capture
1. **File → Save** as `Collections-MI.pbix`.
2. **Home → Publish** to the Power BI Service (free account).
3. Screenshot each page → save into `screenshots/` in this repo.
4. In the repo README, embed the screenshots and add the published-report link.

---

### Talking points for interviews
- **Why a star schema:** keeps the model fast and the DAX readable; dimensions filter the fact.
- **Why roll/cure rates matter:** they're the leading indicators of default inflow — more
  actionable than a static arrears snapshot.
- **IFRS 9 link:** Stage 2/3 movement drives impairment; the dashboard makes that visible
  for both risk management and Consumer Duty outcomes monitoring.
