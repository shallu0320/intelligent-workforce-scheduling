# src/data_pipeline.py
import pandas as pd
import sqlite3
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
DATA_DIR = BASE / "sample_data"
DB_PATH = BASE / "data.db"

def load_sample_requests():
    # Update filename if you saved full 30-day CSV under this name
    file1 = DATA_DIR / "sample_requests_30days.csv"
    # fallback to short file if missing
    if not file1.exists():
        file1 = DATA_DIR / "sample_requests.csv"
    df = pd.read_csv(file1, parse_dates=["datetime"])
    df = df.sort_values("datetime")
    return df

def load_employee_roster():
    emp = pd.read_csv(DATA_DIR / "sample_employees.csv")
    return emp

def save_to_sqlite():
    conn = sqlite3.connect(DB_PATH)
    load_sample_requests().to_sql("requests", conn, if_exists="replace", index=False)
    load_employee_roster().to_sql("employees", conn, if_exists="replace", index=False)
    # ensure optimized_schedule table exists
    conn.execute("""
    CREATE TABLE IF NOT EXISTS optimized_schedule (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        datetime TEXT,
        employees TEXT
    )
    """)
    conn.commit()
    conn.close()

if __name__ == "__main__":
    save_to_sqlite()
    print("Saved sample data to", DB_PATH)
