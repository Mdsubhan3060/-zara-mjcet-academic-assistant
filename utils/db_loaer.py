import pandas as pd
import sqlite3
import os

EXCEL_PATH = "data/sql/uab_records.xlsx"
DB_PATH = "data/sql/mjcet.db"

def load_excel_to_sqlite():
    os.makedirs("data/sql", exist_ok=True)

    df = pd.read_excel(EXCEL_PATH, sheet_name="Student Records")

    df.columns = [
        col.strip()
           .replace(" ", "_")
           .replace("/", "_")
           .replace("(", "")
           .replace(")", "")
           .replace("%", "pct")
        for col in df.columns
    ]

    conn = sqlite3.connect(DB_PATH)
    df.to_sql("students", conn, if_exists="replace", index=False)
    conn.close()

    print(f"✅ Loaded {len(df)} students into {DB_PATH}")
    print(f"📋 Columns: {list(df.columns)}")

if __name__ == "__main__":
    load_excel_to_sqlite()