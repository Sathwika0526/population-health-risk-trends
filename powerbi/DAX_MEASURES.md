# DAX Measures — Population Health Risk Trends

Copy each measure into Power BI Desktop (**Modeling → New measure**), created on
the `fact_patient_indicators` table unless noted. Measures are grouped by
dashboard page.

> Model relationships to set first (Model view):
> - `fact_care_gaps[patient_id]` → `fact_patient_indicators[patient_id]` (many-to-one)
> - `fact_patient_indicators[risk_tier]` → `dim_risk_tier[risk_tier]` (many-to-one)
> - `fact_monthly_trends[month]` → `dim_date[month]` (one-to-one or many-to-one)
> - `fact_encounters_monthly[month]` → `dim_date[month]` (many-to-one)
> - In Data view, set `dim_risk_tier[risk_tier]` **Sort by column** → `tier_sort`.

---

## Page 1 — Executive Overview

```dax
Total Patients = COUNTROWS(fact_patient_indicators)
```

```dax
High Risk Patients =
CALCULATE(
    [Total Patients],
    fact_patient_indicators[risk_tier] IN {"High", "Critical"}
)
```

```dax
High Risk % =
DIVIDE([High Risk Patients], [Total Patients])
```

```dax
Avg Risk Score = AVERAGE(fact_patient_indicators[risk_score])
```

```dax
Total Open Care Gaps = SUM(fact_patient_indicators[open_care_gaps])
```

```dax
Avg Open Gaps per Patient =
DIVIDE([Total Open Care Gaps], [Total Patients])
```

```dax
Patients Without PCP =
CALCULATE([Total Patients], fact_patient_indicators[pcp_assigned] = 0)
```

## Page 2 — Screening Compliance

Each compliance rate divides compliant patients by the **eligible** denominator
— the HEDIS-style discipline that keeps rates honest.

```dax
Mammogram Compliance % =
DIVIDE(
    CALCULATE([Total Patients],
        fact_patient_indicators[mammo_done] = 1),
    CALCULATE([Total Patients],
        fact_patient_indicators[mammo_eligible] = 1)
)
```

```dax
Colonoscopy Compliance % =
DIVIDE(
    CALCULATE([Total Patients],
        fact_patient_indicators[colo_done] = 1),
    CALCULATE([Total Patients],
        fact_patient_indicators[colo_eligible] = 1)
)
```

```dax
Flu Vaccine Rate % =
DIVIDE(
    CALCULATE([Total Patients],
        fact_patient_indicators[flu_vaccine_current] = 1),
    [Total Patients]
)
```

```dax
Wellness Visit Rate % =
DIVIDE(
    CALCULATE([Total Patients],
        fact_patient_indicators[wellness_visit_done] = 1),
    [Total Patients]
)
```

```dax
A1c Testing Rate % =
DIVIDE(
    CALCULATE([Total Patients],
        fact_patient_indicators[a1c_tested_12m] = 1),
    CALCULATE([Total Patients],
        fact_patient_indicators[has_diabetes] = 1)
)
```

## Page 3 — Chronic Condition Control

```dax
Diabetic Patients =
CALCULATE([Total Patients], fact_patient_indicators[has_diabetes] = 1)
```

```dax
A1c Control Rate % =
DIVIDE(
    CALCULATE([Total Patients],
        fact_patient_indicators[a1c_controlled] = 1),
    [Diabetic Patients]
)
```

```dax
Hypertensive Patients =
CALCULATE([Total Patients], fact_patient_indicators[has_hypertension] = 1)
```

```dax
BP Control Rate % =
DIVIDE(
    CALCULATE([Total Patients],
        fact_patient_indicators[bp_controlled] = 1),
    [Hypertensive Patients]
)
```

```dax
Avg Last A1c =
CALCULATE(
    AVERAGE(fact_patient_indicators[last_a1c]),
    fact_patient_indicators[has_diabetes] = 1
)
```

## Page 4 — Utilization Trends (on fact_monthly_trends / fact_encounters_monthly)

```dax
Monthly Encounters = SUM(fact_monthly_trends[encounters])
```

```dax
Monthly ED Visits = SUM(fact_monthly_trends[ed_visits])
```

```dax
ED Visits per 1K = AVERAGE(fact_monthly_trends[ed_per_1k])
```

```dax
Encounters 3Mo Avg =
AVERAGEX(
    DATESINPERIOD(dim_date[month], MAX(dim_date[month]), -3, MONTH),
    CALCULATE(SUM(fact_monthly_trends[encounters]))
)
```

```dax
Encounters YoY % =
VAR Curr = [Monthly Encounters]
VAR Prev = CALCULATE([Monthly Encounters],
               DATEADD(dim_date[month], -12, MONTH))
RETURN DIVIDE(Curr - Prev, Prev)
```

## Page 5 — Outreach Worklist

```dax
Worklist Patients =
CALCULATE(
    [Total Patients],
    fact_patient_indicators[risk_tier] IN {"High", "Critical"},
    fact_patient_indicators[open_care_gaps] > 0
)
```

```dax
Gaps in High Risk =
CALCULATE(
    COUNTROWS(fact_care_gaps),
    fact_patient_indicators[risk_tier] IN {"High", "Critical"}
)
```

Formatting tips: set every `%` measure to **Percentage, 1 decimal**; set
counts to **Whole number with thousands separator**.
