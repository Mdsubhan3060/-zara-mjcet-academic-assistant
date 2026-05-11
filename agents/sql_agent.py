import sqlite3
import os
from openai import AzureOpenAI

DB_PATH = "data/sql/mjcet.db"

client = AzureOpenAI(
    api_key=os.getenv("AZURE_OPENAI_API_KEY"),
    azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
    api_version=os.getenv("AZURE_OPENAI_API_VERSION"),
)
DEPLOYMENT = os.getenv("AZURE_OPENAI_DEPLOYMENT_NAME")

DB_SCHEMA = """
Table: students
Columns:
  - StudentID       (text)   e.g. CS1018
  - Name            (text)   student full name
  - Course          (text)   e.g. B.Tech CSE, B.Tech ECE, MCA, BCA
  - Semester        (int)    1 to 8
  - Marks__100      (real)   marks out of 100
  - Attendance_pct  (real)   attendance percentage
  - CGPA            (real)   0.0 to 10.0
  - Department      (text)   Computer Science, Electronics, Mechanical, Civil, Information Technology
"""

def generate_sql(user_question: str) -> str:
    prompt = f"""You are an expert SQL generator for a university student database.

{DB_SCHEMA}

Rules:
- Output ONLY the raw SQL query, nothing else
- No markdown, no backticks, no explanation
- Use correct column names exactly as shown above
- For "topper" questions use MAX(CGPA)
- For "low attendance" use Attendance_pct < 75
- For "failed" use Marks__100 < 40

Question: {user_question}
SQL:"""

    response = client.chat.completions.create(
        model=DEPLOYMENT,
        messages=[{"role": "user", "content": prompt}],
        temperature=0,
    )
    return response.choices[0].message.content.strip()


def run_sql(query: str) -> list[dict]:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute(query)
    rows = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return rows


def format_answer(user_question: str, sql: str, rows: list[dict]) -> str:
    if not rows:
        return "No matching records found in the database."

    prompt = f"""You are a helpful university academic advisor at MJCET.

The user asked: {user_question}
SQL used: {sql}
Raw results: {rows}

Write a clean, friendly, human-readable answer.
Be concise. If it's a list, format it neatly. Do not mention SQL."""

    response = client.chat.completions.create(
        model=DEPLOYMENT,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
    )
    return response.choices[0].message.content.strip()


def sql_agent(user_question: str) -> dict:
    try:
        sql = generate_sql(user_question)
        rows = run_sql(sql)
        answer = format_answer(user_question, sql, rows)
        return {"answer": answer, "sql": sql, "rows": rows, "success": True}
    except Exception as e:
        return {"answer": f"SQL agent error: {str(e)}", "sql": "", "rows": [], "success": False}