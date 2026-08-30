import sqlite3
import uuid
from datetime import datetime, timezone, timedelta

import pandas as pd

from config import (
    RAW_RETENTION_SECONDS,
    REJECTION_CLEANUP_INTERVAL_SECONDS,
)
from database.db import get_connection
from models.events import TradeEvent


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Repository:
    def clear_session_data(self) -> None:
        """Called before every new session."""
        with get_connection() as conn:
            conn.execute("DELETE FROM raw_data")
            conn.execute("DELETE FROM rejection_log")
            conn.commit()

    def create_session_id(self) -> str:
        """
        Generate a UUID and verify it is not already present.
        UUID collisions are extraordinarily unlikely, but the explicit
        database check satisfies the session uniqueness requirement.
        """
        with get_connection() as conn:
            while True:
                session_id = uuid.uuid4().hex
                row = conn.execute(
                    "SELECT 1 FROM activity_log WHERE session_id = ?",
                    (session_id,),
                ).fetchone()
                if row is None:
                    return session_id

    def start_activity(self, session_id: str) -> datetime:
        in_time = utc_now()
        with get_connection() as conn:
            conn.execute(
                """
                INSERT INTO activity_log
                    (session_id, in_time, out_time, duration, processed_events)
                VALUES (?, ?, NULL, NULL, 0)
                """,
                (session_id, in_time.isoformat()),
            )
            conn.commit()
        return in_time

    def finish_activity(
        self,
        session_id: str,
        in_time: datetime,
        processed_events: int,
    ) -> None:
        out_time = utc_now()
        duration = (out_time - in_time).total_seconds()

        with get_connection() as conn:
            conn.execute(
                """
                UPDATE activity_log
                SET out_time = ?, duration = ?, processed_events = ?
                WHERE session_id = ?
                """,
                (
                    out_time.isoformat(),
                    duration,
                    processed_events,
                    session_id,
                ),
            )
            conn.commit()

    def insert_trade(self, trade: TradeEvent) -> None:
        with get_connection() as conn:
            conn.execute(
                """
                INSERT INTO raw_data
                    (entity, event_time, price, quantity, side, trade_id, received_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    trade.entity,
                    trade.event_time.isoformat(),
                    trade.price,
                    trade.quantity,
                    trade.side,
                    trade.trade_id,
                    trade.received_at.isoformat(),
                ),
            )
            conn.commit()

    def insert_rejection(
        self,
        *,
        entity,
        event_time,
        price,
        quantity,
        side,
        trade_id,
        received_at,
        rejection_reason,
    ) -> None:
        def iso(value):
            return value.isoformat() if value is not None else None

        with get_connection() as conn:
            conn.execute(
                """
                INSERT INTO rejection_log
                    (entity, event_time, price, quantity, side,
                     trade_id, received_at, rejection_reason)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    entity,
                    iso(event_time),
                    price,
                    quantity,
                    side,
                    trade_id,
                    iso(received_at),
                    rejection_reason,
                ),
            )
            conn.commit()

    def cleanup_raw_data(self) -> None:
        cutoff = (utc_now() - timedelta(seconds=RAW_RETENTION_SECONDS)).isoformat()
        with get_connection() as conn:
            conn.execute("DELETE FROM raw_data WHERE event_time < ?", (cutoff,))
            conn.commit()

    def cleanup_rejections(self) -> None:
        cutoff = (
            utc_now() -
            timedelta(seconds=REJECTION_CLEANUP_INTERVAL_SECONDS)
        ).isoformat()
        with get_connection() as conn:
            conn.execute(
                "DELETE FROM rejection_log WHERE received_at < ?",
                (cutoff,),
            )
            conn.commit()

    def get_recent_raw_data(self) -> pd.DataFrame:
        with get_connection() as conn:
            return pd.read_sql_query(
                """
                SELECT id, entity, event_time, price, quantity,
                       side, trade_id, received_at
                FROM raw_data
                ORDER BY event_time ASC
                """,
                conn,
            )

    def get_activity_log(self) -> pd.DataFrame:
        with get_connection() as conn:
            return pd.read_sql_query(
                """
                SELECT *
                FROM activity_log
                ORDER BY in_time DESC
                """,
                conn,
            )
