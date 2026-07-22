"""
Export a Power BI-ready star schema
====================================

Writes clean CSVs to powerbi/dataset/ shaped for direct import into Power BI
Desktop (Get Data -> Text/CSV, or Folder connector on powerbi/dataset/):

  fact_patient_indicators.csv   grain: patient  (the analytics spine)
  fact_care_gaps.csv            grain: patient x open gap (long form)
  fact_monthly_trends.csv       grain: month    (program KPIs)
  fact_encounters_monthly.csv   grain: month x encounter type
  dim_risk_tier.csv             tier sort order + target outreach SLA
  dim_date.csv                  monthly date dimension for time intelligence

Usage: python src/export_powerbi_dataset.py --db pophealth.duckdb
"""
from __future__ import annotations
import argparse, os
import duckdb, pandas as pd

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default="pophealth.duckdb")
    ap.add_argument("--out", default="powerbi/dataset")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    con = duckdb.connect(args.db, read_only=True)

    exports = {
        "fact_patient_indicators": """
            SELECT patient_id, age, sex, primary_payer, zip3, pcp_assigned,
                   chronic_count, encounter_count, ed_visits,
                   days_since_last_visit,
                   has_diabetes, has_hypertension, has_hyperlipidemia, has_ckd,
                   has_chf, has_copd, has_depression, has_obesity,
                   last_a1c, a1c_tested_12m, a1c_controlled,
                   last_sbp, bp_controlled, ckd_stage,
                   flu_vaccine_current, mammo_eligible, mammo_done,
                   colo_eligible, colo_done, wellness_visit_done,
                   open_care_gaps, risk_score, CAST(risk_tier AS VARCHAR) AS risk_tier
            FROM patient_indicators""",
        "fact_care_gaps": "SELECT * FROM v_open_gaps",
        "fact_monthly_trends": "SELECT * FROM monthly_trends",
        "fact_encounters_monthly": "SELECT * FROM v_encounters_monthly",
    }
    for name, q in exports.items():
        df = con.execute(q).df()
        df.to_csv(f"{args.out}/{name}.csv", index=False)
        print(f"  {name:<26} {len(df):>7,} rows")

    # Small dimension tables built in pandas.
    pd.DataFrame({
        "risk_tier": ["Critical", "High", "Moderate", "Low"],
        "tier_sort": [1, 2, 3, 4],
        "outreach_sla_days": [7, 14, 45, 180],
    }).to_csv(f"{args.out}/dim_risk_tier.csv", index=False)

    months = pd.date_range("2023-01-01", "2025-12-01", freq="MS")
    pd.DataFrame({
        "month": months,
        "year": months.year,
        "month_name": months.strftime("%b %Y"),
        "quarter": "Q" + months.quarter.astype(str) + " " + months.year.astype(str),
    }).to_csv(f"{args.out}/dim_date.csv", index=False)
    print(f"  dim_risk_tier              4 rows\n  dim_date                  {len(months)} rows")

    con.close()
    print(f"\nPower BI dataset ready in {args.out}/")

if __name__ == "__main__":
    main()
