"""Small SQLite measurement store. Each operation owns its connection."""

import sqlite3
from contextlib import closing


class History:
    def __init__(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        with closing(self.connect()) as db, db:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("""
                CREATE TABLE IF NOT EXISTS measurement (
                    id INTEGER PRIMARY KEY,
                    received_at TEXT NOT NULL,
                    temperature REAL NOT NULL,
                    humidity REAL NOT NULL
                )
            """)

    def connect(self):
        db = sqlite3.connect(self.path, timeout=3)
        db.row_factory = sqlite3.Row
        return db

    def add(self, received_at, temperature, humidity):
        with closing(self.connect()) as db, db:
            db.execute(
                "INSERT INTO measurement (received_at, temperature, humidity) VALUES (?, ?, ?)",
                (received_at, temperature, humidity),
            )

    def recent(self, count=120):
        with closing(self.connect()) as db:
            rows = list(db.execute(
                "SELECT received_at, temperature, humidity FROM measurement ORDER BY id DESC LIMIT ?",
                (count,),
            ))
        return [dict(row) for row in reversed(rows)]
