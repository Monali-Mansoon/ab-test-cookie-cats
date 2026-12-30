
import argparse
import os
import sys

import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL
from sqlalchemy.types import BigInteger, Boolean, Integer, Text

EXPECTED = ["userid", "version", "sum_gamerounds", "retention_1", "retention_7"]


def get_engine():
    password = os.environ.get("PG_PASSWORD")
    if not password:
        sys.exit("PG_PASSWORD is not set. Run: setx PG_PASSWORD \"yourpassword\" and open a new terminal.")
    url = URL.create("postgresql+psycopg2", username="postgres", password=password,
                     host="localhost", port=5432, database="abtest")
    return create_engine(url)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", default=os.path.join("data", "raw", "cookie_cats.csv"))
    args = parser.parse_args()

    df = pd.read_csv(args.csv)
    missing = set(EXPECTED) - set(df.columns)
    if missing:
        sys.exit(f"CSV is missing columns: {missing}")
    df = df[EXPECTED]
    for col in ["retention_1", "retention_7"]:
        df[col] = df[col].astype(str).str.lower().map({"true": True, "false": False, "1": True, "0": False})

    engine = get_engine()
    with engine.begin() as conn:
        conn.execute(text("drop table if exists public.cookie_cats cascade"))
    df.to_sql("cookie_cats", engine, schema="public", index=False, chunksize=10_000,
              dtype={"userid": BigInteger(), "version": Text(), "sum_gamerounds": Integer(),
                     "retention_1": Boolean(), "retention_7": Boolean()})
    with engine.begin() as conn:
        conn.execute(text("alter table public.cookie_cats add primary key (userid)"))
        n = conn.execute(text("select count(*) from public.cookie_cats")).scalar()
    print(f"public.cookie_cats: {n:,} rows loaded")


if __name__ == "__main__":
    main()
