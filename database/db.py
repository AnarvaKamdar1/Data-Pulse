import sqlite3
from config import DB_PATH


SCHEMA = """
CREATE TABLE IF NOT EXISTS raw_data (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    entity TEXT NOT NULL,
    event_time TEXT NOT NULL,
    price REAL NOT NULL,
    quantity REAL NOT NULL,
    side TEXT NOT NULL CHECK(side IN ('BUY', 'SELL')),
    trade_id INTEGER NOT NULL,
    received_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_raw_entity_event
ON raw_data(entity, event_time);

CREATE TABLE IF NOT EXISTS rejection_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    entity TEXT,
    event_time TEXT,
    price REAL,
    quantity REAL,
    side TEXT,
    trade_id INTEGER,
    received_at TEXT NOT NULL,
    rejection_reason TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS activity_log (
    session_id TEXT PRIMARY KEY,
    in_time TEXT NOT NULL,
    out_time TEXT,
    duration REAL,
    processed_events INTEGER NOT NULL DEFAULT 0
);
"""


def get_connection() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(
        DB_PATH,
        timeout=10,
        check_same_thread=False,
    )
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_connection() as conn:
        conn.executescript(SCHEMA)
        conn.commit()
