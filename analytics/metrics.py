import pandas as pd


def calculate_metrics(df: pd.DataFrame, window_seconds: int) -> dict:
    if df.empty:
        return {}

    work = df.copy()
    work["event_time"] = pd.to_datetime(work["event_time"], format="mixed", utc=True)
    work = work.sort_values("event_time")

    latest_time = work["event_time"].max()
    cutoff = latest_time - pd.Timedelta(seconds=window_seconds)
    work = work[work["event_time"] >= cutoff]

    results = {}

    for entity, group in work.groupby("entity"):
        group = group.sort_values("event_time")

        prices = group["price"]
        buy_volume = group.loc[group["side"] == "BUY", "quantity"].sum()
        sell_volume = group.loc[group["side"] == "SELL", "quantity"].sum()

        first_price = prices.iloc[0]
        current_price = prices.iloc[-1]

        results[entity] = {
            "current_price": current_price,
            "rolling_average_price": prices.mean(),
            "rolling_min": prices.min(),
            "rolling_max": prices.max(),
            "price_volatility": prices.std(ddof=0) if len(prices) > 1 else 0.0,
            "trade_count": int(len(group)),
            "buy_volume": buy_volume,
            "sell_volume": sell_volume,
            "price_change": current_price - first_price,
        }

    return results
