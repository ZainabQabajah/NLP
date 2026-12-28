# The record of the journey: one row for every surah a learner completes
import sqlite3
from contextlib import closing
from pathlib import Path

DB_PATH = Path(__file__).parent / "itqan.db"


def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with closing(connect()) as conn, conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS completions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                learner TEXT NOT NULL,
                surah TEXT NOT NULL,
                seconds INTEGER NOT NULL,
                mistakes INTEGER NOT NULL,
                completed_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
            )
        """)


def save_completion(learner, surah, seconds, mistakes):
    with closing(connect()) as conn, conn:
        conn.execute("INSERT INTO completions (learner, surah, seconds, mistakes) VALUES (?, ?, ?, ?)",
                     (learner, surah, seconds, mistakes))


def get_journey(learner):
    """Every surah this learner completed: how many times, the last time it took, and the best one."""
    with closing(connect()) as conn:
        rows = conn.execute("""
            SELECT surah, COUNT(*) AS times, MIN(seconds) AS best,
                   (SELECT seconds FROM completions AS c
                    WHERE c.learner = completions.learner AND c.surah = completions.surah
                    ORDER BY id DESC LIMIT 1) AS last,
                   MAX(completed_at) AS completed_at
            FROM completions WHERE learner = ? GROUP BY surah
        """, (learner,)).fetchall()
    return {row["surah"]: dict(row) for row in rows}
