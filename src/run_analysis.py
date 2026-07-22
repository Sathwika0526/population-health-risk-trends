"""
Run all numbered SQL analyses against the warehouse; print results and write
one CSV per analysis plus outputs/summary.md.

Usage: python src/run_analysis.py --db pophealth.duckdb
"""
from __future__ import annotations
import argparse, glob, os
import duckdb, pandas as pd

pd.set_option("display.width", 160)
pd.set_option("display.max_columns", 30)

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default="pophealth.duckdb")
    ap.add_argument("--sql", default="sql")
    ap.add_argument("--out", default="outputs")
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    con = duckdb.connect(args.db, read_only=True)
    files = [f for f in sorted(glob.glob(f"{args.sql}/[0-9][0-9]_*.sql"))
             if not os.path.basename(f).startswith("00_")]

    summary = ["# Population Health Risk Trends -- Results Summary\n"]
    for path in files:
        name = os.path.splitext(os.path.basename(path))[0]
        query = open(path).read()
        df = con.execute(query).df()
        df.to_csv(f"{args.out}/{name}.csv", index=False)
        print("\n" + "=" * 78 + f"\n{name}\n" + "=" * 78)
        # keep console readable for the long worklist
        print(df.head(25).to_string(index=False))
        summary += [f"## {name}\n", df.head(12).to_markdown(index=False), ""]
    con.close()
    with open(f"{args.out}/summary.md", "w") as fh:
        fh.write("\n".join(summary))
    print(f"\nAll results written to {args.out}/")

if __name__ == "__main__":
    main()
