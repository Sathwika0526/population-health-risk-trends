# Power BI Dashboard Build Guide

Step-by-step instructions to build the 5-page **Population Health Risk Trends**
dashboard from the exported dataset. Budget ~30-40 minutes in Power BI Desktop.

## 1. Import the data

1. Open Power BI Desktop → **Get Data → Folder** → select `powerbi/dataset/`
   (or import each CSV via **Text/CSV**).
2. In Power Query, verify types: `month` columns = Date, `risk_score` =
   Decimal, flag columns (`has_*`, `*_done`, `*_eligible`) = Whole Number.
3. **Close & Apply**.

## 2. Model relationships (Model view)

| From | To | Cardinality |
|---|---|---|
| fact_care_gaps[patient_id] | fact_patient_indicators[patient_id] | Many-to-one |
| fact_patient_indicators[risk_tier] | dim_risk_tier[risk_tier] | Many-to-one |
| fact_monthly_trends[month] | dim_date[month] | Many-to-one |
| fact_encounters_monthly[month] | dim_date[month] | Many-to-one |

Set `dim_risk_tier[risk_tier]` → **Sort by column** → `tier_sort` so tiers
order Critical → Low everywhere.

## 3. Apply the theme

**View → Themes → Browse for themes** → select `theme.json` from this folder.

## 4. Create measures

Copy every measure from `DAX_MEASURES.md` (grouped by page).

## 5. Build the pages

### Page 1 — Executive Overview
- **Cards (top row):** Total Patients · High Risk Patients · High Risk % ·
  Avg Open Gaps per Patient · Patients Without PCP
- **Donut:** patients by `risk_tier` (legend from dim_risk_tier)
- **Stacked bar:** Total Open Care Gaps by `risk_tier`
- **Slicers (right rail):** primary_payer · sex · age (numeric range)

### Page 2 — Screening Compliance
- **Gauge or KPI cards:** the five compliance measures, target line at 70%
- **Clustered bar:** compliance % by measure (create a small table via
  Enter Data, or use 5 cards side-by-side)
- **Matrix:** compliance measures by `primary_payer` — shows equity gaps

### Page 3 — Chronic Condition Control
- **Cards:** Diabetic Patients · A1c Control Rate % · Hypertensive Patients ·
  BP Control Rate %
- **Histogram (clustered column):** `last_a1c` binned (Data view → New group,
  bin size 0.5) with a constant line at 8.0
- **Column chart:** patients by `ckd_stage`

### Page 4 — Utilization Trends
- **Line chart:** Monthly Encounters + Encounters 3Mo Avg by dim_date[month]
- **Line chart:** Monthly ED Visits by month
- **Stacked area:** fact_encounters_monthly `encounters` by month, legend =
  `encounter_type`
- **KPI:** Encounters YoY %

### Page 5 — Outreach Worklist
- **Table:** patient_id, age, sex, risk_tier, risk_score, chronic_count,
  open_care_gaps, ed_visits — filtered (page filter) to risk_tier = High or
  Critical, sorted by risk_score descending
- **Conditional formatting:** background color on risk_score (red gradient);
  data bars on open_care_gaps
- **Slicer:** care_gap (from fact_care_gaps) — lets a care manager pull, e.g.,
  "everyone high-risk with an uncontrolled A1c"

## 6. Finish

- Page navigation buttons (Insert → Buttons → Navigator)
- Save as `population_health_dashboard.pbix` in this folder and commit it
- Optional: File → Export → PDF for a shareable snapshot; screenshot pages
  as PNGs into `powerbi/screenshots/` and embed them in the repo README

## Publishing note

If you publish to the Power BI Service, the CSVs are static — refresh simply
means re-running `make all` and re-importing. For a live pipeline you would
point Power BI at a database (the DuckDB → Postgres/Snowflake swap this
project's SQL is written to support).
