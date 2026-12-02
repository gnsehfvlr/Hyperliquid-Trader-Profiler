"""Bounded SQLite snapshot cache; parameterized queries, explicit TTL."""

from contextlib import contextmanager
import json
import sqlite3
import time
from pathlib import Path


class Store:
    def __init__(self, path: str = ".cache/profiler.sqlite"):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        with self.connect() as db:
            db.execute("CREATE TABLE IF NOT EXISTS snapshots (wallet TEXT PRIMARY KEY, updated REAL, payload TEXT)")

    @contextmanager
    def connect(self):
        connection = sqlite3.connect(self.path, timeout=10)
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def get(self, wallet: str, ttl: int = 300) -> dict | None:
        with self.connect() as db:
            row = db.execute("SELECT updated, payload FROM snapshots WHERE wallet = ?", (wallet,)).fetchone()
        return json.loads(row[1]) if row and time.time() - row[0] < ttl else None

    def put(self, wallet: str, data: dict):
        with self.connect() as db:
            db.execute("INSERT OR REPLACE INTO snapshots VALUES (?, ?, ?)", (wallet, time.time(), json.dumps(data)))
            db.execute(
                "DELETE FROM snapshots WHERE wallet NOT IN (SELECT wallet FROM snapshots ORDER BY updated DESC LIMIT 100)"
            )

    def save_analysis(self, data: dict):
        """Persist reconstructed records separately from the upstream snapshot."""
        with self.connect() as db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS analyses (wallet TEXT, start INTEGER, end INTEGER, updated INTEGER, payload TEXT, PRIMARY KEY(wallet,start,end))"
            )
            db.execute(
                "INSERT OR REPLACE INTO analyses VALUES (?,?,?,?,?)",
                (data["wallet"], data["period"]["start"], data["period"]["end"], data["updated"], json.dumps(data)),
            )
            db.execute(
                "DELETE FROM analyses WHERE rowid NOT IN (SELECT rowid FROM analyses ORDER BY rowid DESC LIMIT 100)"
            )

    def get_analysis(self, wallet: str, start: int, end: int | None) -> dict | None:
        with self.connect() as db:
            exists = db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='analyses'").fetchone()
            if not exists:
                return None
            row = db.execute(
                "SELECT payload FROM analyses WHERE wallet=? AND start=? AND end=?", (wallet, start, end)
            ).fetchone()
            return json.loads(row[0]) if row else None
