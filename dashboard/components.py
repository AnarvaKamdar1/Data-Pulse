import streamlit as st

from config import ENTITIES, WINDOW_OPTIONS


def render_controls():
    left, right = st.columns(2)

    with left:
        window_label = st.selectbox(
            "Window size",
            list(WINDOW_OPTIONS.keys()),
            index=1,
        )

    with right:
        selected = st.multiselect(
            "Entities",
            ENTITIES,
            default=ENTITIES,
        )

    return WINDOW_OPTIONS[window_label], selected


def render_metric_cards(metrics):
    if not metrics:
        return

    st.subheader("Live metrics")

    for entity, values in metrics.items():
        st.markdown(f"### {entity}")

        cols = st.columns(4)
        cols[0].metric("Current price", f"{values['current_price']:.4f}")
        cols[1].metric(
            "Avg price",
            f"{values['rolling_average_price']:.4f}",
        )
        cols[2].metric(
            "Price change",
            f"{values['price_change']:+.4f}",
        )
        cols[3].metric(
            "Trade count",
            f"{values['trade_count']}",
        )

        cols = st.columns(4)
        cols[0].metric("Min", f"{values['rolling_min']:.4f}")
        cols[1].metric("Max", f"{values['rolling_max']:.4f}")
        cols[2].metric("Volatility", f"{values['price_volatility']:.6f}")
        cols[3].metric(
            "Buy / Sell volume",
            f"{values['buy_volume']:.4f} / {values['sell_volume']:.4f}",
        )
