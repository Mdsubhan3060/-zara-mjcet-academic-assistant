import sqlite3
import hashlib
import os

CACHE_DB = "data/sql/cache.db"

def _get_conn():
    conn = sqlite3.connect(CACHE_DB)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS cache (
            question_hash TEXT PRIMARY KEY,
            question      TEXT,
            answer        TEXT,
            type          TEXT,
            embedding     TEXT,
            created_at    DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    # ✅ Migrate old DBs that are missing the embedding column
    existing_columns = [
        row[1] for row in conn.execute("PRAGMA table_info(cache)").fetchall()
    ]
    if "embedding" not in existing_columns:
        print("⚙️ Migrating cache DB: adding embedding column...")
        conn.execute("ALTER TABLE cache ADD COLUMN embedding TEXT")
    
    conn.commit()
    return conn

def _hash(question: str) -> str:
    return hashlib.md5(question.strip().lower().encode()).hexdigest()

def get_cache(question: str):
    """Fast cache lookup using exact normalized question hash only."""
    try:
        conn = _get_conn()

        # Exact match lookup only for low-latency response times.
        row = conn.execute(
            "SELECT answer, type FROM cache WHERE question_hash = ?",
            (_hash(question),)
        ).fetchone()
        conn.close()

        if row:
            print(f"⚡ Exact cache HIT: {question[:50]}")
            return {"answer": row[0], "type": row[1], "success": True, "cached": True}

        print(f"❌ Cache MISS: {question[:50]}")
        return None

    except Exception as e:
        print(f"Cache read error: {e}")
        return None

def set_cache(question: str, result: dict):
    """Save exact-match cache entry."""
    try:
        if result.get("type") == "news":
            return
        if not result.get("success", False):
            return
        answer = result.get("answer", "")
        if "i don't have that information" in answer.lower():
            return
        if "couldn't find" in answer.lower():
            return
        if "error" in answer.lower():
            return

        conn = _get_conn()
        conn.execute(
            "INSERT OR REPLACE INTO cache (question_hash, question, answer, type, embedding) VALUES (?,?,?,?,?)",
            (_hash(question), question, answer, result.get("type",""), None)
        )
        conn.commit()
        conn.close()
        print(f"💾 Cached: {question[:50]}")

    except Exception as e:
        print(f"Cache write error: {e}")

def clear_cache():
    conn = _get_conn()
    conn.execute("DELETE FROM cache")
    conn.commit()
    conn.close()
    print("🗑️ Cache cleared!")