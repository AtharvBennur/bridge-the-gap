import sqlite3
from pathlib import Path

from firebase_db import get_firestore_client


TABLES = ("users", "documents", "sessions")


def migrate():
    db_path = Path("bridgethegap.db")
    if not db_path.exists():
        raise FileNotFoundError(
            "bridgethegap.db was not found. Run 'python init_db.py' first."
        )

    sqlite_db = sqlite3.connect(db_path)
    sqlite_db.row_factory = sqlite3.Row
    firestore_db = get_firestore_client()

    for table in TABLES:
        try:
            rows = sqlite_db.execute(f"SELECT * FROM {table}").fetchall()
        except sqlite3.OperationalError:
            continue

        for row in rows:
            data = dict(row)
            numeric_id = data.get("id")
            firestore_db.collection(table).document(str(numeric_id)).set(data)
        print(f"Migrated {len(rows)} {table} documents")

    sqlite_db.close()


if __name__ == "__main__":
    migrate()
