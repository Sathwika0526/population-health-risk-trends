# 🩺 Population Health Risk Trend Analysis

> End-to-end SQL + Python + Power BI pipeline that identifies high-risk patient
> segments across a **10,000-patient** cohort, enabling care managers to
> prioritize outreach and intervention planning.

![Python](https://img.shields.io/badge/python-Pandas%20%7C%20NumPy-green)
![SQL](https://img.shields.io/badge/SQL-DuckDB-blue)
![Power BI](https://img.shields.io/badge/Power%20BI-dashboard-yellow)
![License](https://img.shields.io/badge/license-MIT-lightgrey)

---

## Overview

Population health programs live or die on three questions: **who is at risk**,
**which care gaps are open**, and **how demand is trending**. This project
answers all three with a reproducible pipeline that turns raw EHR-style
extracts into risk tiers, care-gap worklists, screening-compliance KPIs, and a
five-page Power BI dashboard.

**Coverage:**
- **Preventive care** — flu vaccination, mammogram, colonoscopy, and annual
  wellness visit compliance against eligibility-based (HEDIS-style) denominators
- **Chronic-condition monitoring** — A1c testing & control for diabetics, blood
  pressure control for hypertensives, LDL testing, KDIGO-style CKD staging
- **Screening compliance & care gaps** — seven engineered care-gap flags rolled
  into per-patient gap counts and a prioritized outreach worklist

> **Privacy note:** all data is fully synthetic, generated locally by
> `src/generate_ehr_data.py`. No real patient information is used anywhere.

---

## Architecture — where each tool does its job

```
┌─────────────────────────────┐
│  generate_ehr_data.py       │  PYTHON — synthetic EHR extracts:
│                             │  patients · conditions · encounters ·
│                             │  labs · screenings  (→ Parquet)
└──────────────┬──────────────┘
┌──────────────▼──────────────┐
│  prepare_indicators.py      │  PYTHON (Pandas/NumPy) — the data-prep
│                             │  workflows: screening compliance, chronic
│                             │  control, care-gap engineering, risk
│                             │  scoring → patient_indicators spine
└──────────────┬──────────────┘
┌──────────────▼──────────────┐
│  DuckDB warehouse           │  SQL — 6 analyses: risk segments, gap
│  + sql/01..06               │  prevalence, screening compliance,
│                             │  chronic control, utilization trends,
│                             │  outreach worklist
└──────────────┬──────────────┘
┌──────────────▼──────────────┐
│  export_powerbi_dataset.py  │  → star schema CSVs (4 facts + 2 dims)
└──────────────┬──────────────┘
┌──────────────▼──────────────┐
│  POWER BI                   │  5-page dashboard: exec overview,
│  powerbi/                   │  screening compliance, chronic control,
│                             │  utilization trends, outreach worklist
└─────────────────────────────┘
```

Division of labor is deliberate: **Python** handles data preparation and
feature/indicator engineering (where row-wise clinical logic lives naturally),
**SQL** handles set-based population analytics (readable, portable,
warehouse-ready), and **Power BI** handles the interactive layer care managers
actually use.

---

## Dataset at a glance (default run: `--patients 10000 --seed 42`)

| Extract | Rows | Description |
|---|---:|---|
| patients | 10,000 | Demographics, payer, PCP assignment |
| conditions | 5,854 | Chronic diagnoses (8 conditions, ICD-10) |
| encounters | 67,111 | Visits across 5 encounter types, 2023–2025 |
| labs | 12,234 | HbA1c, systolic BP, LDL, eGFR results |
| screenings | 27,862 | Flu, mammogram, colonoscopy, wellness visits |
| **patient_indicators** | **10,000 × 48** | **Python-engineered analytics spine** |

---

## Quickstart

```bash
make install     # pip install -r requirements.txt
make all         # data → prep → build → analyze → powerbi
```

Individual stages: `make data` · `make prep` · `make build` · `make analyze` ·
`make powerbi`. Scale up with `make all PATIENTS=50000`.

Then open Power BI Desktop and follow
[`powerbi/DASHBOARD_GUIDE.md`](powerbi/DASHBOARD_GUIDE.md) (~30 min) using the
exported dataset in `powerbi/dataset/` and the measures in
[`powerbi/DAX_MEASURES.md`](powerbi/DAX_MEASURES.md).

---

## Key results (default run)

### Risk stratification (`sql/01_risk_segments.sql`)

| Tier | Patients | % of pop | Avg age | Avg chronic | Avg open gaps | Avg ED visits |
|---|---:|---:|---:|---:|---:|---:|
| Critical | 78 | 0.8% | 72.8 | 3.01 | 2.44 | 2.14 |
| High | 714 | 7.1% | 67.8 | 2.03 | 1.59 | 1.38 |
| Moderate | 2,464 | 24.6% | 61.3 | 1.11 | 1.16 | 0.86 |
| Low | 6,744 | 67.4% | 46.6 | 0.21 | 0.55 | 0.30 |

**~8% of the population (High + Critical) carries 3–15× the chronic burden and
ED utilization of the Low tier** — the outreach panel worth prioritizing.

### Care-gap targeting (`sql/02_care_gap_prevalence.sql`)

The clinical-control gaps concentrate sharply in high-risk tiers — **67.6% of
uncontrolled-A1c gaps and 55.1% of overdue-A1c gaps sit in High/Critical
patients** — validating that the risk model surfaces actionable clinical need,
not just volume. Population-wide screening gaps (colonoscopy due: 24.6%, no
PCP: 18.1%) are broader but shallower.

### Screening compliance (`sql/03_screening_compliance.sql`)

| Measure | Eligible | Compliance |
|---|---:|---:|
| Flu vaccine (2025 season) | 10,000 | 55.3% |
| Colonoscopy (ages 45–75) | 5,854 | 58.1% |
| A1c test in 12mo (diabetics) | 733 | 60.2% |
| Mammogram (F 50–74) | 2,453 | 61.6% |
| Annual wellness visit | 10,000 | 64.1% |

### Chronic control (`sql/04_chronic_control.sql`)

A1c control (<8.0) among diabetics: **53.8%** · BP control (<140) among
hypertensives: **53.1%** — both leave a large improvement runway that the
outreach worklist (`sql/06`) turns into a ranked, gap-annotated call list.

---

## Power BI dashboard

Five pages, specified visual-by-visual in the build guide:

1. **Executive Overview** — population KPIs, risk-tier donut, gaps by tier
2. **Screening Compliance** — HEDIS-style rates vs. 70% target, payer equity matrix
3. **Chronic Condition Control** — A1c/BP control, A1c distribution, CKD staging
4. **Utilization Trends** — monthly encounters + 3-mo average, ED trend, YoY
5. **Outreach Worklist** — ranked High/Critical patients with conditional
   formatting and a care-gap slicer

The `powerbi/` folder ships the star-schema dataset (4 fact + 2 dimension
tables), 25+ DAX measures, a custom theme, and the step-by-step guide. Build
the `.pbix` in Power BI Desktop and commit it alongside.

---

## Project structure

```
population-health-risk-trends/
├── README.md · LICENSE · Makefile · requirements.txt
├── sql/
│   ├── 00_schema.sql                  care-gap & calendar views
│   ├── 01_risk_segments.sql
│   ├── 02_care_gap_prevalence.sql
│   ├── 03_screening_compliance.sql
│   ├── 04_chronic_control.sql
│   ├── 05_utilization_trends.sql
│   └── 06_outreach_worklist.sql
├── src/
│   ├── generate_ehr_data.py           synthetic EHR extracts
│   ├── prepare_indicators.py          Pandas/NumPy indicator pipeline
│   ├── build_database.py              Parquet → DuckDB + schema
│   ├── run_analysis.py                SQL runner → CSV + summary.md
│   └── export_powerbi_dataset.py      star-schema export for Power BI
├── powerbi/
│   ├── dataset/                       committed CSVs (BI handoff)
│   ├── DAX_MEASURES.md                25+ measures, grouped by page
│   ├── DASHBOARD_GUIDE.md             visual-by-visual build steps
│   └── theme.json                     custom report theme
├── data/ · outputs/                   generated (git-ignored)
└── docs/
```

---

## Design notes

- **Eligibility-based denominators.** Compliance rates only count eligible
  patients (e.g., mammogram: women 50–74), mirroring HEDIS measure discipline.
- **Transparent risk model.** The score weights chronic burden, ED reliance,
  open gaps, age, CKD severity, and uncontrolled A1c — every point is
  explainable to a clinician, and the structure accepts an HCC/ML swap later.
- **Committed BI dataset.** `powerbi/dataset/` is versioned on purpose: it's
  the contract between the data pipeline and the dashboard, so the report is
  buildable without running Python.
- **Reproducible.** Fixed seed → identical data and results on every run.

---

## Tech stack

**Python** (Pandas, NumPy, PyArrow) · **SQL** (DuckDB — window functions,
CTEs, `STRING_AGG`, portable to Snowflake/Postgres) · **Power BI** (star
schema, DAX, custom theme) · **Parquet** · **Make**

## License

MIT — see [LICENSE](LICENSE).
