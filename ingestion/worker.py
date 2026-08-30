import threading
import time

from config import (
    ENTITIES,
    RAW_CLEANUP_INTERVAL_SECONDS,
    REJECTION_CLEANUP_INTERVAL_SECONDS,
    WEBSOCKET_RECONNECT_SECONDS,
)
from ingestion.websocket_client import BinanceWebSocketClient
from validation.validator import validate_trade


class IngestionWorker:
    """
    Background worker:
      websocket -> validation -> SQLite

    Streamlit only starts/stops this worker and reads SQLite.
    """

    def __init__(self, session_id, repository, entities=None):
        self.session_id = session_id
        self.repository = repository
        self.entities = entities or ENTITIES

        self.stop_event = threading.Event()
        self.thread = None
        self.ws_client = None
        self.is_running = False

        self.processed_events = 0
        self.rejected_events = 0
        self.in_time = None
        self.last_raw_cleanup = 0.0
        self.last_rejection_cleanup = 0.0

    def start(self) -> None:
        if self.is_running:
            return

        self.is_running = True
        self.in_time = self.repository.start_activity(self.session_id)

        self.thread = threading.Thread(
            target=self._run,
            name=f"data-pulse-{self.session_id}",
            daemon=True,
        )
        self.thread.start()

    def stop(self) -> None:
        self.stop_event.set()
        if self.ws_client:
            self.ws_client.close()

    def join(self, timeout=None) -> None:
        if self.thread:
            self.thread.join(timeout=timeout)

    def _run(self):
        try:
            while not self.stop_event.is_set():
                try:
                    self.ws_client = BinanceWebSocketClient(
                        on_message=self._handle_message,
                        on_error=self._handle_ws_error,
                    )
                    self.ws_client.connect_and_run()
                except Exception as exc:
                    print(f"[websocket] {exc}")

                if not self.stop_event.is_set():
                    time.sleep(WEBSOCKET_RECONNECT_SECONDS)
        finally:
            self.is_running = False
            self.repository.finish_activity(
                self.session_id,
                self.in_time,
                self.processed_events,
            )

    def _handle_message(self, payload):
        if self.stop_event.is_set():
            return

        try:
            trade = validate_trade(payload)

            if trade.entity not in self.entities:
                raise ValueError(f"Entity {trade.entity} is not configured.")

            self.repository.insert_trade(trade)
            self.processed_events += 1

        except Exception as exc:
            self.rejected_events += 1
            self._log_rejection(payload, str(exc))

        self._periodic_cleanup()

    def _log_rejection(self, payload, reason):
        data = payload.get("data", payload) if isinstance(payload, dict) else {}

        from datetime import datetime, timezone

        received_at = datetime.now(timezone.utc)

        def safe_int(value):
            try:
                return int(value)
            except (TypeError, ValueError):
                return None

        def safe_float(value):
            try:
                return float(value)
            except (TypeError, ValueError):
                return None

        event_time = None
        if data.get("E") is not None:
            try:
                event_time = datetime.fromtimestamp(
                    int(data["E"]) / 1000,
                    tz=timezone.utc,
                )
            except (TypeError, ValueError, OSError):
                pass

        self.repository.insert_rejection(
            entity=str(data.get("s")).upper() if data.get("s") else None,
            event_time=event_time,
            price=safe_float(data.get("p")),
            quantity=safe_float(data.get("q")),
            side=data.get("m"),
            trade_id=safe_int(data.get("a")),
            received_at=received_at,
            rejection_reason=reason,
        )

    def _handle_ws_error(self, error):
        print(f"[websocket error] {error}")

    def _periodic_cleanup(self):
        now = time.monotonic()

        if now - self.last_raw_cleanup >= RAW_CLEANUP_INTERVAL_SECONDS:
            self.repository.cleanup_raw_data()
            self.last_raw_cleanup = now

        if (
            now - self.last_rejection_cleanup
            >= REJECTION_CLEANUP_INTERVAL_SECONDS
        ):
            self.repository.cleanup_rejections()
            self.last_rejection_cleanup = now
