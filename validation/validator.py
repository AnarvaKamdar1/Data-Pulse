from datetime import datetime, timezone
from pydantic import ValidationError

from models.events import TradeEvent


def parse_binance_agg_trade(payload: dict) -> TradeEvent:
    """
    Binance combined-stream aggTrade fields:
      s = symbol
      E = event time (milliseconds)
      p = price
      q = quantity
      a = aggregate trade id
      m = buyer is market maker

    For this project:
      m=True  -> SELL
      m=False -> BUY
    """
    data = payload.get("data", payload)

    if data.get("e") != "aggTrade":
        raise ValueError(f"Unexpected Binance event type: {data.get('e')}")

    entity = str(data["s"]).upper()
    event_time = datetime.fromtimestamp(int(data["E"]) / 1000, tz=timezone.utc)
    received_at = datetime.now(timezone.utc)

    side = "SELL" if bool(data["m"]) else "BUY"

    return TradeEvent(
        entity=entity,
        event_time=event_time,
        price=float(data["p"]),
        quantity=float(data["q"]),
        side=side,
        trade_id=int(data["a"]),
        received_at=received_at,
    )


def validate_trade(payload: dict) -> TradeEvent:
    return parse_binance_agg_trade(payload)
