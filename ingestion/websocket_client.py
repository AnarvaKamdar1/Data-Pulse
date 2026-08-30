import json
import threading
import websocket
from websocket import WebSocketConnectionClosedException

from config import BINANCE_WS_URL


class BinanceWebSocketClient:
    def __init__(self, on_message, on_error=None, on_close=None):
        self.on_message = on_message
        self.on_error = on_error
        self.on_close = on_close
        self.ws = None

    def connect_and_run(self) -> None:
        self.ws = websocket.WebSocketApp(
            BINANCE_WS_URL,
            on_message=self._on_message,
            on_error=self._on_error,
            on_close=self._on_close,
        )
        self.ws.run_forever(ping_interval=20, ping_timeout=10)

    def _on_message(self, ws, message):
        try:
            payload = json.loads(message)
            self.on_message(payload)
        except Exception as exc:
            if self.on_error:
                self.on_error(exc)

    def _on_error(self, ws, error):
        if self.on_error:
            self.on_error(error)

    def _on_close(self, ws, close_status_code, close_msg):
        if self.on_close:
            self.on_close(close_status_code, close_msg)

    def close(self) -> None:
        if self.ws is None:
            return

        try:
            self.ws.close()
        except (AttributeError, WebSocketConnectionClosedException):
            # Socket was already closed/disconnected.
            pass
