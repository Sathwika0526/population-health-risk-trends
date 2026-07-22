"""
Build the analysis database: load Parquet extracts + prepared indicator tables
into DuckDB and apply sql/00_schema.sql. Idempotent.

Usage: python src/build_database.py --db pophealth.duckdb --data data
"""
from __future__ import annotations
import argparse, os, sys
import duckdb

TABLES = ["patients", "conditions", "encounters", "labs", "screenings",
          "patient_indicators", "monthly_trends"]

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default="pophealth.duckdb")
    ap.add_argument("--data", default="data")
    ap.add_argument("--schema", default="sql/00_schema.sql")
    args = ap.parse_args()

    missing = [t for t in TABLES
               if not os.path.exists(f"{args.data}/{t}.parquet")]
    if missing:
        sys.exit(f"Missing {missing}. Run generate_ehr_data.py then "
                 f"prepare_indicators.py first.")

    con = duckdb.connect(args.db)
    print(f"Loading extracts from {args.data}/ ...")
    for t in TABLES:
        con.execute(f"CREATE OR REPLACE TABLE {t} AS "
                    f"SELECT * FROM read_parquet('{args.data}/{t}.parquet')")
        n = con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
        print(f"  {t:<20} {n:>9,} rows")
    with open(args.schema) as fh:
        con.execute(fh.read())
    con.close()
    print(f"Database ready: {args.db}")

if __name__ == "__main__":
    main()
