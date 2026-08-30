import streamlit as st
from datetime import datetime, timezone
import pandas as pd

from config import WINDOW_OPTIONS, DASHBOARD_REFRESH_SECONDS
from database.db import init_db
from database.repository import Repository
from ingestion.worker import IngestionWorker
from analytics.metrics import calculate_metrics
from dashboard.components import render_controls, render_metric_cards
from dashboard.charts import render_price_chart

st.set_page_config(page_title="Data Pulse", page_icon="📈", layout="wide")
init_db()
repo = Repository()

if "worker" not in st.session_state:
    st.session_state.worker = None
if "session_id" not in st.session_state:
    st.session_state.session_id = None

st.title("📈 Data Pulse")
st.caption("Real-time Binance trade ingestion, validation, rolling storage and monitoring")

# ---- Controls ----
window_seconds, selected_entities = render_controls()

col1, col2 = st.columns([1, 1])
with col1:
    if st.button("▶ Start", type="primary", use_container_width=True):
        if st.session_state.worker and st.session_state.worker.is_running:
            st.warning("A session is already running.")
        else:
            # Every new session starts with fresh rolling/rejection data.
            repo.clear_session_data()
            session_id = repo.create_session_id()
            worker = IngestionWorker(
                session_id=session_id,
                repository=repo,
                entities=["BTCUSDT", "ETHUSDT", "SOLUSDT"],
            )
            worker.start()
            st.session_state.worker = worker
            st.session_state.session_id = session_id
            st.rerun()

with col2:
    if st.button("■ Stop", use_container_width=True):
        worker = st.session_state.worker
        if worker and worker.is_running:
            worker.stop()
            worker.join(timeout=10)
            st.success(f"Session {worker.session_id} stopped.")
            st.session_state.worker = None
            st.rerun()
        else:
            st.info("No active session.")

worker = st.session_state.worker
running = bool(worker and worker.is_running)

status_col, session_col = st.columns(2)
status_col.metric("Status", "RUNNING" if running else "STOPPED")
session_col.metric("Session ID", st.session_state.session_id or "—")

st.divider()

@st.fragment(run_every=DASHBOARD_REFRESH_SECONDS)
def dashboard():
    current_worker = st.session_state.get("worker")
    is_running = bool(current_worker and current_worker.is_running)

    # Read only from SQLite. The dashboard does not touch the websocket.
    df = repo.get_recent_raw_data()

    if df.empty:
        st.info("No valid trade data yet. Click Start to begin ingestion.")
        if not is_running:
            st.caption("The dashboard will populate automatically when a session starts.")
        return

    metrics = calculate_metrics(df, window_seconds=window_seconds)
    render_metric_cards(metrics)

    st.subheader(f"Price — rolling {window_seconds / 60:g} minute window")
    render_price_chart(df, window_seconds)

    st.subheader("Latest calculated metrics")
    metric_df = pd.DataFrame(metrics).T.reset_index().rename(columns={"index": "entity"})
    st.dataframe(metric_df, use_container_width=True, hide_index=True)

    with st.expander("Latest raw events"):
        st.dataframe(
            df.sort_values("event_time", ascending=False).head(50),
            use_container_width=True,
            hide_index=True,
        )

dashboard()
