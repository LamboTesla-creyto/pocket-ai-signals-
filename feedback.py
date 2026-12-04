import os
import sqlite3
import time

DB_PATH = os.getenv("SIGNAL_DB_PATH", "signals.db")


def _connect():
    connection = sqlite3.connect(DB_PATH, timeout=10)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS signal_feedback (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            chat_id INTEGER NOT NULL,
            asset TEXT NOT NULL,
            timeframe TEXT NOT NULL,
            signal TEXT NOT NULL,
            confidence INTEGER NOT NULL,
            created_at INTEGER NOT NULL,
            outcome TEXT
        )
    """)
    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_feedback_pair
        ON signal_feedback(asset, timeframe, outcome)
    """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS chat_subscriptions (
            chat_id INTEGER PRIMARY KEY,
            created_at INTEGER NOT NULL
        )
    """)
    return connection


def record_signals(chat_id, results):
    if not chat_id or not results:
        return 0
    rows = [
        (int(chat_id), item["asset"], item["timeframe"], item["signal"],
         int(item["confidence"]), int(time.time()))
        for item in results[:1] if item.get("signal") in ("CALL", "PUT")
    ]
    if not rows:
        return 0
    with _connect() as connection:
        connection.executemany("""
            INSERT INTO signal_feedback
            (chat_id, asset, timeframe, signal, confidence, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, rows)
    return len(rows)


def record_result(chat_id, outcome):
    outcome = str(outcome).upper()
    if outcome not in ("WIN", "LOSS"):
        raise ValueError("Outcome must be WIN or LOSS")
    with _connect() as connection:
        row = connection.execute("""
            SELECT id FROM signal_feedback
            WHERE chat_id = ? AND outcome IS NULL
            ORDER BY created_at DESC, id DESC LIMIT 1
        """, (int(chat_id),)).fetchone()
        if not row:
            return False
        connection.execute(
            "UPDATE signal_feedback SET outcome = ? WHERE id = ?",
            (outcome, row[0]),
        )
    return True


def get_stats(chat_id):
    with _connect() as connection:
        row = connection.execute("""
            SELECT
                SUM(CASE WHEN outcome = 'WIN' THEN 1 ELSE 0 END),
                SUM(CASE WHEN outcome = 'LOSS' THEN 1 ELSE 0 END),
                SUM(CASE WHEN outcome IS NULL THEN 1 ELSE 0 END)
            FROM signal_feedback WHERE chat_id = ?
        """, (int(chat_id),)).fetchone()
    wins, losses, pending = (int(value or 0) for value in row)
    total = wins + losses
    rate = round(wins / total * 100, 1) if total else 0.0
    return {"wins": wins, "losses": losses, "pending": pending,
            "total": total, "win_rate": rate}


def pair_performance(asset, timeframe):
    with _connect() as connection:
        row = connection.execute("""
            SELECT COUNT(*),
                   SUM(CASE WHEN outcome = 'WIN' THEN 1 ELSE 0 END)
            FROM signal_feedback
            WHERE asset = ? AND timeframe = ? AND outcome IN ('WIN', 'LOSS')
        """, (asset, timeframe)).fetchone()
    total = int(row[0] or 0)
    wins = int(row[1] or 0)
    return {"total": total, "win_rate": wins / total if total else 0.0}


def performance_filter_allows(asset, timeframe):
    stats = pair_performance(asset, timeframe)
    # Do not adapt from a tiny sample. Require 20 rated outcomes.
    return stats["total"] < 20 or stats["win_rate"] >= 0.50


def subscribe_chat(chat_id):
    with _connect() as connection:
        connection.execute(
            "INSERT OR IGNORE INTO chat_subscriptions(chat_id, created_at) VALUES (?, ?)",
            (int(chat_id), int(time.time())),
        )


def list_chat_ids():
    with _connect() as connection:
        rows = connection.execute(
            "SELECT chat_id FROM chat_subscriptions ORDER BY created_at"
        ).fetchall()
    return {int(row[0]) for row in rows}
