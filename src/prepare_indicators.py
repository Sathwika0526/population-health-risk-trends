"""
Population-health indicator preparation (Pandas / NumPy)
=========================================================

Transforms raw EHR extracts into patient-level population-health indicators and
a monthly trend table. This is the Python data-prep workflow at the center of
the project:

  1. Screening compliance   -- flu vaccine (annual), mammogram, colonoscopy,
                               annual wellness visit, per eligibility rules
  2. Chronic monitoring     -- A1c tested & controlled (<8%), BP controlled
                               (<140 systolic), LDL tested, eGFR staging
  3. Care-gap engineering   -- one boolean per gap + total open-gap count
  4. Risk scoring & tiers   -- transparent weighted score -> Low/Moderate/
                               High/Critical tiers for outreach prioritization
  5. Monthly trend table    -- encounter volume + rolling screening compliance
                               by month, for trend dashboards

Outputs:
  data/patient_indicators.parquet   (one row per patient -- the analytics spine)
  data/monthly_trends.parquet       (program-level monthly KPIs)

Usage:
    python src/prepare_indicators.py
"""

from __future__ import annotations

import argparse
import os

import numpy as np
import pandas as pd

AS_OF = pd.Timestamp("2025-12-31")   # program "as of" date for gap logic


# --------------------------------------------------------------------------- #
# Indicator builders
# --------------------------------------------------------------------------- #

def latest_lab(labs: pd.DataFrame, test: str) -> pd.DataFrame:
    """Most recent result per patient for one test."""
    sub = labs[labs["test_name"] == test].sort_values("result_date")
    return (sub.groupby("patient_id")
               .agg(last_value=("result_value", "last"),
                    last_date=("result_date", "last"))
               .reset_index())


def build_indicators(patients, conditions, encounters, labs, screenings) -> pd.DataFrame:
    df = patients.copy()

    # ---- chronic-condition flags (wide) ------------------------------------
    cond_wide = (conditions.assign(flag=1)
                 .pivot_table(index="patient_id", columns="condition",
                              values="flag", aggfunc="max", fill_value=0))
    cond_wide.columns = [f"has_{c.lower().replace(' ', '_')}" for c in cond_wide.columns]
    df = df.merge(cond_wide, on="patient_id", how="left")
    cond_cols = [c for c in df.columns if c.startswith("has_")]
    df[cond_cols] = df[cond_cols].fillna(0).astype(int)
    df["chronic_count"] = df[cond_cols].sum(axis=1)

    # ---- utilization -------------------------------------------------------
    enc_agg = (encounters.groupby("patient_id")
               .agg(encounter_count=("encounter_id", "count"),
                    last_encounter=("encounter_date", "max"))
               .reset_index())
    ed = (encounters[encounters["encounter_type"] == "Emergency"]
          .groupby("patient_id").size().rename("ed_visits").reset_index())
    df = df.merge(enc_agg, on="patient_id", how="left").merge(ed, on="patient_id", how="left")
    df["encounter_count"] = df["encounter_count"].fillna(0).astype(int)
    df["ed_visits"] = df["ed_visits"].fillna(0).astype(int)
    df["days_since_last_visit"] = (AS_OF - df["last_encounter"]).dt.days

    # ---- chronic monitoring & control (NumPy vectorized) -------------------
    a1c = latest_lab(labs, "HbA1c").rename(
        columns={"last_value": "last_a1c", "last_date": "last_a1c_date"})
    bp = latest_lab(labs, "Systolic BP").rename(
        columns={"last_value": "last_sbp", "last_date": "last_sbp_date"})
    ldl = latest_lab(labs, "LDL").rename(
        columns={"last_value": "last_ldl", "last_date": "last_ldl_date"})
    egfr = latest_lab(labs, "eGFR").rename(
        columns={"last_value": "last_egfr", "last_date": "last_egfr_date"})
    for lab_df in (a1c, bp, ldl, egfr):
        df = df.merge(lab_df, on="patient_id", how="left")

    one_year_ago = AS_OF - pd.Timedelta(days=365)

    df["a1c_tested_12m"] = ((df["has_diabetes"] == 1)
                            & (df["last_a1c_date"] >= one_year_ago)).astype(int)
    df["a1c_controlled"] = np.where(
        df["has_diabetes"] == 1,
        ((df["last_a1c"] < 8.0) & df["last_a1c"].notna()).astype(int), np.nan)

    df["bp_controlled"] = np.where(
        df["has_hypertension"] == 1,
        ((df["last_sbp"] < 140) & df["last_sbp"].notna()).astype(int), np.nan)

    df["ldl_tested_12m"] = ((df["has_hyperlipidemia"] == 1)
                            & (df["last_ldl_date"] >= one_year_ago)).astype(int)

    # CKD staging from latest eGFR (KDIGO-style bands)
    df["ckd_stage"] = np.select(
        [df["last_egfr"] >= 60, df["last_egfr"] >= 45,
         df["last_egfr"] >= 30, df["last_egfr"] >= 15, df["last_egfr"] < 15],
        ["Stage 1-2", "Stage 3a", "Stage 3b", "Stage 4", "Stage 5"],
        default=None)
    df.loc[df["has_ckd"] != 1, "ckd_stage"] = None

    # ---- screening compliance ---------------------------------------------
    s = screenings
    flu_2025 = s[(s["screening_type"] == "Flu Vaccine")
                 & (s["screening_date"] >= "2025-07-01")]["patient_id"].unique()
    df["flu_vaccine_current"] = df["patient_id"].isin(flu_2025).astype(int)

    mammo = s[s["screening_type"] == "Mammogram"]["patient_id"].unique()
    df["mammo_eligible"] = ((df["sex"] == "F") & df["age"].between(50, 74)).astype(int)
    df["mammo_done"] = np.where(df["mammo_eligible"] == 1,
                                df["patient_id"].isin(mammo).astype(int), np.nan)

    colo = s[s["screening_type"] == "Colonoscopy"]["patient_id"].unique()
    df["colo_eligible"] = df["age"].between(45, 75).astype(int)
    df["colo_done"] = np.where(df["colo_eligible"] == 1,
                               df["patient_id"].isin(colo).astype(int), np.nan)

    awv = s[s["screening_type"] == "Annual Wellness Visit"]["patient_id"].unique()
    df["wellness_visit_done"] = df["patient_id"].isin(awv).astype(int)

    # ---- care gaps ---------------------------------------------------------
    df["gap_a1c_overdue"] = ((df["has_diabetes"] == 1) & (df["a1c_tested_12m"] == 0)).astype(int)
    df["gap_a1c_uncontrolled"] = ((df["has_diabetes"] == 1) & (df["a1c_controlled"] == 0)).astype(int)
    df["gap_bp_uncontrolled"] = ((df["has_hypertension"] == 1) & (df["bp_controlled"] == 0)).astype(int)
    df["gap_mammo"] = ((df["mammo_eligible"] == 1) & (df["mammo_done"] == 0)).astype(int)
    df["gap_colo"] = ((df["colo_eligible"] == 1) & (df["colo_done"] == 0)).astype(int)
    df["gap_no_pcp"] = (df["pcp_assigned"] == 0).astype(int)
    df["gap_no_recent_visit"] = (df["days_since_last_visit"] > 365).fillna(True).astype(int)
    gap_cols = [c for c in df.columns if c.startswith("gap_")]
    df["open_care_gaps"] = df[gap_cols].sum(axis=1)

    # ---- risk score & tier -------------------------------------------------
    df["risk_score"] = (
        np.minimum(df["chronic_count"], 5) * 1.5
        + np.minimum(df["ed_visits"], 6) * 1.0
        + df["open_care_gaps"] * 1.0
        + np.where(df["age"] >= 65, 1.5, 0)
        + np.where(df["ckd_stage"].isin(["Stage 3b", "Stage 4", "Stage 5"]), 2.0, 0)
        + np.where(df["gap_a1c_uncontrolled"] == 1, 1.5, 0)
    ).round(2)

    df["risk_tier"] = pd.cut(
        df["risk_score"], bins=[-0.01, 3, 6, 10, np.inf],
        labels=["Low", "Moderate", "High", "Critical"])

    return df


def build_monthly_trends(encounters: pd.DataFrame, screenings: pd.DataFrame,
                         patients: pd.DataFrame) -> pd.DataFrame:
    """Program-level monthly KPI table for trend dashboards."""
    n_pat = len(patients)
    enc = encounters.copy()
    enc["month"] = enc["encounter_date"].dt.to_period("M").dt.to_timestamp()
    monthly = (enc.groupby("month")
               .agg(encounters=("encounter_id", "count"),
                    patients_seen=("patient_id", "nunique"))
               .reset_index())
    ed = (enc[enc["encounter_type"] == "Emergency"].groupby("month")
          .size().rename("ed_visits").reset_index())
    monthly = monthly.merge(ed, on="month", how="left")
    monthly["ed_visits"] = monthly["ed_visits"].fillna(0).astype(int)

    scr = screenings.copy()
    scr["month"] = scr["screening_date"].dt.to_period("M").dt.to_timestamp()
    scr_m = (scr.groupby("month").size().rename("screenings_completed").reset_index())
    monthly = monthly.merge(scr_m, on="month", how="left")
    monthly["screenings_completed"] = monthly["screenings_completed"].fillna(0).astype(int)

    monthly["encounters_per_1k"] = (1000 * monthly["encounters"] / n_pat).round(1)
    monthly["ed_per_1k"] = (1000 * monthly["ed_visits"] / n_pat).round(2)
    return monthly


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data")
    args = ap.parse_args()

    load = lambda n: pd.read_parquet(os.path.join(args.data, f"{n}.parquet"))
    patients, conditions = load("patients"), load("conditions")
    encounters, labs, screenings = load("encounters"), load("labs"), load("screenings")

    print("Building patient-level indicators ...")
    indicators = build_indicators(patients, conditions, encounters, labs, screenings)
    indicators.to_parquet(f"{args.data}/patient_indicators.parquet", index=False)

    print("Building monthly trend table ...")
    trends = build_monthly_trends(encounters, screenings, patients)
    trends.to_parquet(f"{args.data}/monthly_trends.parquet", index=False)

    print(f"\n  patient_indicators: {len(indicators):,} rows x {indicators.shape[1]} cols")
    print(f"  monthly_trends:     {len(trends):,} rows")
    print("\nRisk tier distribution:")
    print(indicators["risk_tier"].value_counts().sort_index().to_string())
    print(f"\nAvg open care gaps: {indicators['open_care_gaps'].mean():.2f}")


if __name__ == "__main__":
    main()
