"""
Load cleaned CSVs into MySQL (cfr_analytics schema).

Usage:
    mysql -u root -p < sql/01_schema.sql
    python sql/load_mysql.py --user root --password ****** [--host localhost --port 3306]
Requires: pip install pymysql pandas
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import pymysql

ROOT = Path(__file__).resolve().parents[1]
C, REF, DQ = ROOT / "data/cleaned", ROOT / "data/reference", ROOT / "reports/data_quality"

ORDER = [  # parent tables first (foreign keys)
    ("cfr_reference_parameters", REF / "cfr_reference_parameters.csv", {}),
    ("provincial_electricity_ci", REF / "provincial_electricity_ci.csv", {}),
    ("credit_price_scenarios", REF / "credit_price_scenarios.csv", {}),
    ("clients", C / "clients.csv", {}),
    ("projects", C / "projects.csv", {}),
    ("ev_stations", C / "ev_stations.csv", {}),
    ("biogas_production", C / "biogas_production.csv", {}),
    ("rng_production", C / "rng_production.csv", {}),
    ("ev_charging_sessions", C / "ev_charging_sessions.csv", {}),
    ("regulatory_reports", C / "regulatory_reports.csv", {}),
    ("credit_calculations", C / "credit_calculations.csv", {}),
    ("dq_issues", DQ / "data_quality_issue_log.csv", {"table": "source_table", "column": "column_name"}),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="localhost"); ap.add_argument("--port", type=int, default=3306)
    ap.add_argument("--user", default="root"); ap.add_argument("--password", default="")
    ap.add_argument("--socket", default=None)
    a = ap.parse_args()
    kw = dict(user=a.user, password=a.password, database="cfr_analytics", autocommit=False)
    kw.update(unix_socket=a.socket) if a.socket else kw.update(host=a.host, port=a.port)
    con = pymysql.connect(**kw)
    cur = con.cursor()
    for table, path, rename in ORDER:
        df = pd.read_csv(path).rename(columns=rename)
        for c in df.columns:
            if df[c].dtype == bool:
                df[c] = df[c].astype(int)
        df = df.astype(object).where(pd.notna(df), None)
        df = df.replace({np.nan: None, "": None})
        cols = ", ".join(f"`{c}`" for c in df.columns)
        ph = ", ".join(["%s"] * len(df.columns))
        rows = [tuple(None if (isinstance(v, float) and np.isnan(v)) else v for v in r) for r in df.itertuples(index=False)]
        cur.executemany(f"INSERT INTO {table} ({cols}) VALUES ({ph})", rows)
        print(f"{table:<28} {len(rows):>7,} rows")
    con.commit()
    con.close()


if __name__ == "__main__":
    main()
