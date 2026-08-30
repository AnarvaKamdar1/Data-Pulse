# Data Pulse

## Overview

**Data Pulse** is a lightweight real-time data ingestion and monitoring system built around live Binance trade streams.

The system continuously consumes `aggTrade` events for **BTCUSDT, ETHUSDT, and SOLUSDT**, validates and transforms incoming events, persists valid trades in SQLite, records rejected events separately, and computes rolling market metrics for a live Streamlit dashboard.

The system maintains a **3-minute rolling data store**, while the dashboard supports configurable analytical windows from **30 seconds to 3 minutes**. Each asset is visualized independently so that price movements can be interpreted on an appropriate scale.

The project is intentionally lightweight and modular, focusing on the core engineering problems involved in a small real-time data pipeline: ingestion, validation, persistence, rolling retention, analytics, visualization, and session lifecycle management.

---

## Key Features

| Feature                      | Description                                                                                                                            |
| ---------------------------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| **Real-time ingestion**      | Consumes live Binance `aggTrade` events for BTCUSDT, ETHUSDT, and SOLUSDT through a WebSocket connection.                              |
| **Schema & data validation** | Converts incoming Binance events into a validated internal `TradeEvent` representation using Pydantic.                                 |
| **Rejection handling**       | Invalid or unexpected events are captured in a dedicated `rejection_log` together with the rejection reason.                           |
| **Rolling SQLite storage**   | Valid trade data is retained for approximately the latest 3 minutes, with cleanup performed periodically.                              |
| **Rolling analytics**        | Computes metrics independently for each entity over configurable time windows.                                                         |
| **Market metrics**           | Provides current price, rolling average, rolling min/max, price volatility, trade count, buy/sell volume, and price change.            |
| **Live dashboard**           | Streamlit dashboard refreshes periodically and reads the current state from SQLite rather than directly from the WebSocket.            |
| **Independent price charts** | BTCUSDT, ETHUSDT, and SOLUSDT are displayed on separate charts with actual price, rolling minimum, and rolling maximum.                |
| **Session management**       | Each Start/Stop cycle is assigned a unique session ID and recorded in `activity_log`.                                                  |
| **Graceful shutdown**        | Stopping a session signals the worker, closes the WebSocket, terminates the ingestion loop, and finalizes the session activity record. |
| **Automatic reconnection**   | Unexpected WebSocket termination is followed by a reconnect attempt unless the user has explicitly stopped the session.                |
| **Modular architecture**     | Ingestion, validation, database access, analytics, and dashboard rendering are separated into reusable modules.                        |

---

## Architecture

```mermaid
flowchart TB

    USER["User"]

    subgraph UI["Presentation Layer"]
        APP["Streamlit App<br/>app.py"]
        CONTROLS["Start / Stop<br/>Window Selection"]
        DASH["Live Dashboard"]
        CHARTS["Price Charts"]
        CARDS["Metric Cards"]
    end

    subgraph INGESTION["Ingestion Layer"]
        WORKER["Ingestion Worker<br/>Background Thread"]
        WS["Binance WebSocket Client"]
        BINANCE["Binance<br/>aggTrade Streams"]
    end

    subgraph VALIDATION["Validation Layer"]
        PARSER["Binance Event Parser"]
        PYDANTIC["Pydantic TradeEvent"]
        REJECT["Rejected Event"]
    end

    subgraph STORAGE["Persistence Layer"]
        REPO["Repository"]
        DB["SQLite"]

        RAW["raw_data<br/>3-minute rolling store"]
        RLOG["rejection_log"]
        ALOG["activity_log"]
    end

    subgraph ANALYTICS["Analytics Layer"]
        METRICS["Rolling Metrics"]
        WINDOWS["30s / 60s / 90s / 120s<br/>150s / 180s"]
    end

    USER --> CONTROLS
    CONTROLS --> APP

    APP -->|"Start session"| WORKER
    APP -->|"Stop session"| WORKER

    WORKER --> WS
    WS --> BINANCE
    BINANCE --> WS

    WS -->|"Incoming event"| PARSER
    PARSER --> PYDANTIC

    PYDANTIC -->|"Valid TradeEvent"| REPO
    PYDANTIC -->|"Validation failure"| REJECT

    REJECT --> REPO
    REPO --> DB

    DB --> RAW
    DB --> RLOG
    DB --> ALOG

    WORKER -->|"Periodic cleanup"| REPO
    WORKER -->|"Start / finish activity"| REPO

    RAW --> METRICS
    WINDOWS --> METRICS
    METRICS --> CARDS
    METRICS --> CHARTS

    APP --> DASH
    CARDS --> DASH
    CHARTS --> DASH

    DASH -.->|"Periodic refresh<br/>reads SQLite state"| DB
```

### Data Flow

```text
Binance WebSocket
       │
       ▼
Incoming aggTrade event
       │
       ▼
Parse + validate
       │
   ┌───┴────┐
   │        │
Valid     Invalid
   │        │
   ▼        ▼
raw_data  rejection_log
   │
   ▼
Rolling 3-minute store
   │
   ▼
Pandas analytics
   │
   ▼
Streamlit dashboard
```

The worker owns the live ingestion process, while the dashboard remains a consumer of the persisted SQLite state. This keeps visualization logic decoupled from the WebSocket connection.

---

## Results

The initial version successfully demonstrates an end-to-end real-time pipeline using live Binance trade data.

The dashboard provides:

* Live connection status and session information
* Rolling metrics for BTCUSDT, ETHUSDT, and SOLUSDT
* Configurable analytical windows from 30 seconds to 3 minutes
* Independent evolving price charts
* Rolling minimum and maximum price lines
* Buy/sell volume
* Trade counts
* Price volatility
* Price change
* Latest raw events

The repository includes a recorded demonstration in the **v1 / Demo-Run release**.

### Demo

<!-- Replace VIDEO_ASSET_FILENAME.mp4 with the exact .mp4 filename uploaded to the v1 release. -->

<video controls width="900">
  <source src="https://github.com/AnarvaKamdar1/Data-Pulse/releases/download/v1/VIDEO_ASSET_FILENAME.mp4" type="video/mp4">
  Your browser does not support the video tag.
</video>

[View the Demo-Run release](https://github.com/AnarvaKamdar1/Data-Pulse/releases/tag/v1)

---

## Design Decisions

### 1. WebSocket instead of periodic REST polling

Binance provides a continuous trade stream, making WebSockets a natural choice for this workload.

A polling-based design would repeatedly request the latest data and introduce unnecessary request overhead and polling latency. A persistent WebSocket allows the system to react to events as they arrive.

The WebSocket client is isolated from the rest of the application so that the ingestion mechanism can be replaced without changing the analytics or dashboard layers.

### 2. Background worker instead of running ingestion inside Streamlit

Streamlit is primarily responsible for the user interface and periodically reruns application code.

Running a blocking WebSocket consumer directly inside the Streamlit execution path would interfere with dashboard updates.

Therefore, ingestion is handled by a dedicated background worker thread:

```text
Streamlit
    │
    ├── Dashboard
    │
    └── IngestionWorker
            │
            └── WebSocket
```

The dashboard can consequently continue reading the latest persisted state while ingestion continues independently.

### 3. SQLite for persistence

SQLite was selected because the project is intentionally lightweight and educational.

The workload is:

* single local application
* relatively small retention period
* short-lived rolling data
* simple relational access patterns
* no requirement for distributed writes

A heavier database would introduce additional infrastructure without providing a meaningful benefit for the current scope.

SQLite also gives the project a clear persistence boundary between the ingestion process and dashboard.

### 4. Three-minute rolling retention

The dashboard only needs recent market activity.

Keeping an unlimited history would increase local storage requirements while providing little benefit to the intended real-time monitoring use case.

The system therefore retains approximately the latest **180 seconds** of raw trade data and performs cleanup periodically.

This also makes the relationship between storage and analytical windows explicit: the maximum supported analytical window is the same as the raw-data retention period.

### 5. Separate rejection log

Rejected events are not silently discarded.

Instead, they are stored separately with their original fields where available and a `rejection_reason`.

This creates a distinction between:

```text
raw_data
    = accepted events

rejection_log
    = events that entered the pipeline but failed validation
```

That makes the ingestion process auditable and provides a foundation for future data-quality monitoring.

### 6. Pydantic at the ingestion boundary

The incoming Binance event structure is external to the application.

Pydantic provides a clear boundary between untrusted external event data and the application's internal `TradeEvent` representation.

Once an event passes validation, downstream modules can operate on a consistent schema rather than repeatedly interpreting raw Binance fields.

### 7. Time-based rather than record-count-based rolling windows

The analytical windows are defined in seconds rather than by number of trades.

For example:

```text
30 seconds
60 seconds
90 seconds
120 seconds
150 seconds
180 seconds
```

This is appropriate for streaming market data because trade frequency is not constant. A fixed number of trades would represent different amounts of elapsed time depending on market activity.

The analytics therefore operate on actual event timestamps.

### 8. Separate charts for each asset

BTC, ETH, and SOL trade at very different absolute price scales.

Putting all three on a single y-axis would make movements in lower-priced assets visually insignificant.

Separate charts preserve the actual market price while giving each entity an appropriate scale. The charts still use the same selected analytical window, allowing their behavior to be inspected independently.

### 9. Session-level activity logging

Each Start/Stop cycle is treated as a distinct ingestion session.

Before a new session begins, rolling raw and rejection data is cleared. A new session ID is generated and checked against `activity_log`, and the session is finalized with its end time, duration, and processed-event count.

This keeps operational history separate from the intentionally short-lived market-data store.

---

## Limitations

* **Single-process architecture:** The current system is designed for a lightweight local deployment and is not intended for horizontally scaled ingestion.
* **SQLite scalability:** SQLite is appropriate for this workload but would not be the preferred storage layer for high-throughput, multi-writer production workloads.
* **Short retention:** Only approximately three minutes of raw trade data is retained, so the system is not designed for historical market-data analysis.
* **In-memory worker lifecycle:** The ingestion worker exists within the running application process. A process failure terminates the active ingestion session.
* **No external observability stack:** Metrics are displayed through the application itself; the project does not currently integrate Prometheus, Grafana, OpenTelemetry, or centralized logging.
* **No alerting:** The dashboard reports current state but does not currently generate notifications for abnormal volatility, ingestion failures, or data-quality degradation.
* **Binance dependency:** The application depends on the availability and schema of Binance's public WebSocket service.
* **Lightweight analytics:** Metrics are recalculated from the recent SQLite state using Pandas rather than using a specialized streaming analytics engine.
* **Not a trading system:** Data Pulse is a monitoring and data-engineering project. It does not execute trades, provide trading recommendations, or attempt to predict market prices.
