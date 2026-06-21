# Collections & Credit-Risk MI Dashboard (Power BI)

A Power BI management-information dashboard for a consumer-lending **collections** book —
tracking arrears, DPD-bucket migration, **roll rates**, **cure rates** and **IFRS 9**
staging across a monthly loan-book snapshot.

> **Stack:** Power BI · DAX · star-schema data modelling
> **Domain:** consumer credit risk / collections MI (DPD buckets, roll/cure rates, IFRS 9, Consumer Duty)
> **Skills shown:** dimensional modelling, advanced DAX (set-based transition measures),
> time-intelligence, and MI dashboard design.

---

## What this repo contains

Power BI `.pbix` files are a proprietary binary that can't be meaningfully version-
controlled or reviewed on GitHub, so this repo ships the **reproducible, reviewable
components** — the data model, the DAX, and the build spec — so anyone can rebuild the
dashboard in Power BI Desktop in minutes.

```
powerbi-collections-mi/
├── README.md
├── data/                       ← star-schema CSVs, ready to import
│   ├── dim_account.csv
│   ├── dim_date.csv
│   └── fact_arrears.csv
├── dax/
│   └── measures.dax            ← documented DAX measures library
├── docs/
│   └── data_dictionary.md      ← schema + modelling notes
├── scripts/
│   └── generate_loanbook.py    ← regenerates the dataset (seeded)
└── screenshots/                ← add your dashboard images here after building
```

## The data

A synthetic 3,000-account book over **18 monthly snapshots** (54,000 fact rows), with
realistic month-on-month delinquency transitions (Markov-style roll between DPD buckets,
including cures and defaults), varied by origination risk grade. See
[`docs/data_dictionary.md`](docs/data_dictionary.md) for the full schema.

Indicative figures from the latest snapshot (computed from the data):

| Metric | Value |
|--------|-------|
| Total book balance | ~£95.1m |
| Arrears rate (accounts) | 23.7% |
| Bucket mix | 76% Current · 5% 1-30 · 2% 31-60 · 2% 61-90 · 14% 90+ |
| IFRS 9 Stage 3 (balance) | 21.4% |
| Cure rate (delinquent → current) | ~16.9% |
| Roll rate, Current → 1-30 | ~3.8% |
| Roll rate, 61-90 → Default | ~34.9% |

## Build the dashboard (Power BI Desktop)

1. **Get data → Text/CSV** and import the three files from `data/`.
2. In **Model view**, create relationships:
   - `dim_date[snapshot_date]` → `fact_arrears[snapshot_date]` (1-to-many)
   - `dim_account[account_id]` → `fact_arrears[account_id]` (1-to-many)
3. Mark `dim_date` as the date table (`snapshot_date`).
4. Add the measures from [`dax/measures.dax`](dax/measures.dax) (*Modeling → New measure*).
5. Build the pages below, then **publish to the Power BI Service** and add screenshots to
   `screenshots/` and a published-report link here.

## Suggested dashboard pages

**Page 1 — Portfolio overview**
KPI cards: Total Book Balance, Arrears Rate %, % Balance in Arrears, Default Rate %,
Stage 3 Coverage %. A line chart of Arrears Rate % over `snapshot_date`, and a stacked
column of balance by DPD bucket over time. Slicers: product, region, risk grade.

**Page 2 — Roll-rate & migration**
The transition measures (Current→1-30, 61-90→Default) trended over time; a matrix of
bucket migration; Cure Rate % trend. This is the early-warning view collections teams
care about most.

**Page 3 — IFRS 9 & risk segmentation**
Stage 1/2/3 balance split, Stage 3 coverage by product and risk grade, and a
region/product breakdown of arrears — supporting impairment and Consumer Duty reporting.

## Why this design

The measures aren't just sums — the **roll-rate and cure-rate measures compare each
account's bucket month-on-month using set logic** (`INTERSECT` over account-id tables),
which is the realistic, non-trivial way collections migration is modelled in DAX. The
star schema keeps the model fast and the measures readable.

---

*All data is synthetic and for demonstration only.*
