from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "data" / "data_pulse.db"

BINANCE_WS_URL = (
    "wss://stream.binance.com:9443/stream?"
    "streams=btcusdt@aggTrade/ethusdt@aggTrade/solusdt@aggTrade"
)

ENTITIES = ["BTCUSDT", "ETHUSDT", "SOLUSDT"]

WINDOW_OPTIONS = {
    "0.5 minute": 30,
    "1 minute": 60,
    "1.5 minutes": 90,
    "2 minutes": 120,
    "2.5 minutes": 150,
    "3 minutes": 180,
}

RAW_RETENTION_SECONDS = 180
RAW_CLEANUP_INTERVAL_SECONDS = 60
REJECTION_CLEANUP_INTERVAL_SECONDS = 600

DASHBOARD_REFRESH_SECONDS = 1
WEBSOCKET_RECONNECT_SECONDS = 3
DB_BATCH_SIZE = 25
