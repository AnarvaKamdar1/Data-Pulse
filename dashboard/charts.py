import plotly.graph_objects as go
import streamlit as st
import pandas as pd


def render_price_chart(df: pd.DataFrame, window_seconds: int):
    if df.empty:
        return

    work = df.copy()

    # Handle both timestamp formats:
    # 2026-08-30T10:39:55+00:00
    # 2026-08-30T10:39:55.123456+00:00
    work["event_time"] = pd.to_datetime(
        work["event_time"],
        format="mixed",
        utc=True,
    )

    latest = work["event_time"].max()
    cutoff = latest - pd.Timedelta(seconds=window_seconds)
    work = work[work["event_time"] >= cutoff]

    # Create one independent chart for each entity
    for entity in ["BTCUSDT", "ETHUSDT", "SOLUSDT"]:

        entity_df = work[work["entity"] == entity].copy()

        if entity_df.empty:
            st.info(f"No recent data available for {entity}.")
            continue

        entity_df = entity_df.sort_values("event_time")
        entity_df = entity_df.set_index("event_time")

        # Rolling min/max over the selected window
        rolling = (
            entity_df["price"]
            .rolling(f"{window_seconds}s")
            .agg(["min", "max"])
        )

        fig = go.Figure()

        # Price line
        fig.add_trace(
            go.Scatter(
                x=entity_df.index,
                y=entity_df["price"],
                mode="lines",
                name="Price",
            )
        )

        # Rolling maximum
        fig.add_trace(
            go.Scatter(
                x=rolling.index,
                y=rolling["max"],
                mode="lines",
                line={"dash": "dot", "width": 1.5},
                name="Rolling max",
                showlegend=True,
            )
        )

        # Rolling minimum + bounded region
        fig.add_trace(
            go.Scatter(
                x=rolling.index,
                y=rolling["min"],
                mode="lines",
                line={"dash":"dot", "width": 1.5},
                name="Rolling min",
                showlegend=True,
            )
        )

        fig.update_layout(
            title=f"{entity} — Price",
            height=400,
            xaxis_title="Time",
            yaxis_title="Price (USDT)",
            hovermode="x unified",
            margin=dict(
                l=20,
                r=20,
                t=50,
                b=20,
            ),
        )

        st.plotly_chart(
            fig,
            use_container_width=True,
        )
