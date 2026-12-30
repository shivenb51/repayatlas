"""Rebuilds the database from scratch:  python -m seed.run

1. generate the synthetic dataset   2. save it as CSV files in /data
3. recreate the tables              4. copy the rows in
"""
import argparse
import io
from pathlib import Path

import psycopg

from app.auth import hash_password
from app.config import AS_OF, DATABASE_URL
from seed.generate import generate

ROOT = Path(__file__).resolve().parents[2]
LOAD_ORDER = ["agents", "borrowers", "loans", "installments", "cases", "payments",
              "follow_ups", "commitments", "case_events"]
DEMO_PASSWORD = "demo1234"


def seed_database(url: str, tables: dict) -> None:
    with psycopg.connect(url) as conn, conn.cursor() as cur:
        cur.execute((ROOT / "backend/sql/schema.sql").read_text(encoding="utf-8"))
        for name in LOAD_ORDER:
            frame = tables[name]
            buffer = io.StringIO()
            frame.to_csv(buffer, index=False)
            columns = ", ".join(frame.columns)
            options = "FORMAT csv, HEADER true"
            if name == "follow_ups":
                options += ", FORCE_NOT_NULL (notes)"            # keep empty notes as '' instead of NULL
            with cur.copy(f"COPY {name} ({columns}) FROM STDIN WITH ({options})") as copy:
                copy.write(buffer.getvalue())
            # ids came from the CSV, so move each sequence past them
            cur.execute(f"SELECT setval(pg_get_serial_sequence('{name}', 'id'), (SELECT MAX(id) FROM {name}))")
        users = [("manager@repayatlas.demo", "Anita Verghese", "manager", None)]
        for agent in tables["agents"].itertuples():
            users.append((f"{agent.name.split()[0].lower()}@repayatlas.demo", agent.name, "agent", int(agent.id)))
        for email, name, role, agent_id in users:
            cur.execute("INSERT INTO users (email, name, role, agent_id, password_hash) VALUES (%s,%s,%s,%s,%s)",
                        (email, name, role, agent_id, hash_password(DEMO_PASSWORD)))
    with psycopg.connect(url, autocommit=True) as conn:
        conn.execute("ANALYZE")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--borrowers", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    tables = generate(args.borrowers, args.seed, AS_OF)
    for name, frame in tables.items():
        frame["id"] = frame["id"].astype(int)
        for col in ("case_id", "agent_id"):           # nullable ids: write 7, not 7.0
            if col in frame:
                frame[col] = frame[col].astype("Int64")
        (ROOT / "data").mkdir(exist_ok=True)
        frame.to_csv(ROOT / "data" / f"{name}.csv", index=False)
        print(f"{name:13} {len(frame):>7,} rows")
    seed_database(DATABASE_URL, tables)
    print(f"\nDatabase ready. Business date: {AS_OF}. Log in as manager@repayatlas.demo / {DEMO_PASSWORD}")


if __name__ == "__main__":
    main()
