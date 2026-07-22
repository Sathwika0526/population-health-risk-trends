"""
Synthetic EHR data generator
=============================

Generates a fully synthetic, de-identified EHR-style extract for a population
health program: patients, chronic-condition diagnoses, encounters, lab results,
and preventive screenings across a 3-year window (2023-2025).

No real patient data is used. Distributions are modeled to be directionally
realistic (age-linked chronic prevalence, imperfect screening compliance,
A1c/BP control gaps) so downstream indicators show meaningful variation.

Usage:
    python src/generate_ehr_data.py --patients 10000 --seed 42
"""

from __future__ import annotations

import argparse
import os
from datetime import date

import numpy as np
import pandas as pd

STUDY_START = np.datetime64("2023-01-01")
STUDY_END = np.datetime64("2025-12-31")
N_DAYS = int((STUDY_END - STUDY_START).astype(int)) + 1

CONDITIONS = {
    "Diabetes":      {"prevalence": 0.13, "icd10": "E11.9"},
    "Hypertension":  {"prevalence": 0.28, "icd10": "I10"},
    "Hyperlipidemia":{"prevalence": 0.22, "icd10": "E78.5"},
    "CKD":           {"prevalence": 0.05, "icd10": "N18.9"},
    "CHF":           {"prevalence": 0.03, "icd10": "I50.9"},
    "COPD":          {"prevalence": 0.06, "icd10": "J44.9"},
    "Depression":    {"prevalence": 0.10, "icd10": "F32.9"},
    "Obesity":       {"prevalence": 0.20, "icd10": "E66.9"},
}

ENCOUNTER_TYPES = ["Primary Care", "Specialist", "Emergency", "Telehealth", "Urgent Care"]
ENCOUNTER_P =     [0.42,           0.22,         0.08,        0.18,         0.10]


def random_dates(rng: np.random.Generator, n: int) -> np.ndarray:
    return STUDY_START + rng.integers(0, N_DAYS, n).astype("timedelta64[D]")


def generate_patients(n: int, rng: np.random.Generator) -> pd.DataFrame:
    ages = np.clip(rng.normal(52, 17, n).round().astype(int), 18, 95)
    df = pd.DataFrame({
        "patient_id": [f"P{100000 + i}" for i in range(n)],
        "age": ages,
        "sex": rng.choice(["F", "M"], n, p=[0.53, 0.47]),
        "primary_payer": rng.choice(
            ["Commercial", "Medicare", "Medicaid", "Self-Pay"], n,
            p=[0.48, 0.30, 0.17, 0.05]),
        "pcp_assigned": (rng.random(n) < 0.82).astype(int),
        "zip3": rng.choice(["631", "630", "633", "620", "622"], n,
                           p=[0.40, 0.25, 0.15, 0.12, 0.08]),
    })
    return df


def generate_conditions(patients: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    n = len(patients)
    age_factor = np.clip((patients["age"].to_numpy() - 25) / 50, 0.1, 1.6)
    rows = []
    for cond, cfg in CONDITIONS.items():
        p = np.clip(cfg["prevalence"] * age_factor, 0, 0.9)
        has = rng.random(n) < p
        for pid in patients.loc[has, "patient_id"]:
            rows.append((pid, cond, cfg["icd10"]))
    df = pd.DataFrame(rows, columns=["patient_id", "condition", "icd10_code"])
    dx_dates = random_dates(rng, len(df))
    # Diagnosis dates skew early in the window so monitoring windows make sense.
    df["diagnosis_date"] = pd.to_datetime(
        STUDY_START + (rng.random(len(df)) ** 2 * 500).astype("timedelta64[D]"))
    return df


def generate_encounters(patients: pd.DataFrame, conditions: pd.DataFrame,
                        rng: np.random.Generator) -> pd.DataFrame:
    n = len(patients)
    cond_count = conditions.groupby("patient_id").size()
    burden = patients["patient_id"].map(cond_count).fillna(0).to_numpy()
    # 1-3 visits/yr baseline, more with chronic burden; 3-year window.
    lam = (1.6 + burden * 1.1) * 3
    n_enc = rng.poisson(lam)
    total = int(n_enc.sum())

    pids = np.repeat(patients["patient_id"].to_numpy(), n_enc)
    df = pd.DataFrame({
        "encounter_id": [f"E{3000000 + i}" for i in range(total)],
        "patient_id": pids,
        "encounter_date": pd.to_datetime(random_dates(rng, total)),
        "encounter_type": rng.choice(ENCOUNTER_TYPES, total, p=ENCOUNTER_P),
    })
    return df.sort_values(["patient_id", "encounter_date"]).reset_index(drop=True)


def generate_labs(patients: pd.DataFrame, conditions: pd.DataFrame,
                  rng: np.random.Generator) -> pd.DataFrame:
    """A1c for diabetics, BP for hypertensives, LDL for hyperlipidemia, eGFR for CKD."""
    cond_set = conditions.groupby("patient_id")["condition"].apply(set).to_dict()
    rows = []

    def add_series(pid, test, n_tests, mean, sd, lo, hi, decimals=1):
        dates = np.sort(random_dates(rng, n_tests))
        vals = np.clip(rng.normal(mean, sd, n_tests), lo, hi).round(decimals)
        for d, v in zip(dates, vals):
            rows.append((pid, test, pd.Timestamp(d), float(v)))

    for pid, conds in cond_set.items():
        if "Diabetes" in conds:
            # 0-6 A1c tests over 3 yrs; per-patient control level varies.
            k = rng.integers(0, 7)
            if k:
                base = rng.normal(7.6, 1.2)
                add_series(pid, "HbA1c", k, base, 0.5, 5.0, 14.0)
        if "Hypertension" in conds:
            k = rng.integers(1, 9)
            base = rng.normal(138, 14)
            add_series(pid, "Systolic BP", k, base, 8, 95, 210, 0)
        if "Hyperlipidemia" in conds:
            k = rng.integers(0, 5)
            if k:
                base = rng.normal(128, 30)
                add_series(pid, "LDL", k, base, 12, 40, 250, 0)
        if "CKD" in conds:
            k = rng.integers(1, 7)
            base = rng.normal(48, 15)
            add_series(pid, "eGFR", k, base, 5, 8, 90, 0)

    return pd.DataFrame(rows, columns=["patient_id", "test_name", "result_date", "result_value"])


def generate_screenings(patients: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    """Preventive screenings with realistic (imperfect) uptake."""
    rows = []
    for _, p in patients.iterrows():
        pid, age, sex = p["patient_id"], p["age"], p["sex"]
        # Annual flu vaccine: ~55% per year
        for yr in (2023, 2024, 2025):
            if rng.random() < 0.55:
                d = np.datetime64(f"{yr}-09-01") + rng.integers(0, 120).astype("timedelta64[D]")
                rows.append((pid, "Flu Vaccine", pd.Timestamp(d)))
        # Mammogram: women 50-74, ~62% within window
        if sex == "F" and 50 <= age <= 74 and rng.random() < 0.62:
            rows.append((pid, "Mammogram", pd.Timestamp(random_dates(rng, 1)[0])))
        # Colonoscopy: 45-75, ~58% up to date
        if 45 <= age <= 75 and rng.random() < 0.58:
            rows.append((pid, "Colonoscopy", pd.Timestamp(random_dates(rng, 1)[0])))
        # Wellness visit: ~65% have at least one
        if rng.random() < 0.65:
            rows.append((pid, "Annual Wellness Visit", pd.Timestamp(random_dates(rng, 1)[0])))
    return pd.DataFrame(rows, columns=["patient_id", "screening_type", "screening_date"])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--patients", type=int, default=10000)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", default="data")
    args = ap.parse_args()

    rng = np.random.default_rng(args.seed)
    os.makedirs(args.out, exist_ok=True)

    print(f"[1/5] patients ({args.patients:,}) ...")
    patients = generate_patients(args.patients, rng)
    print("[2/5] chronic conditions ...")
    conditions = generate_conditions(patients, rng)
    print("[3/5] encounters ...")
    encounters = generate_encounters(patients, conditions, rng)
    print("[4/5] lab results ...")
    labs = generate_labs(patients, conditions, rng)
    print("[5/5] screenings ...")
    screenings = generate_screenings(patients, rng)

    for name, df in [("patients", patients), ("conditions", conditions),
                     ("encounters", encounters), ("labs", labs),
                     ("screenings", screenings)]:
        df.to_parquet(f"{args.out}/{name}.parquet", index=False)
        print(f"  {name:<12} {len(df):>9,} rows")

    print("\nDone.")


if __name__ == "__main__":
    main()
