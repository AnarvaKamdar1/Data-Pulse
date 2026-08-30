from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class TradeEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    entity: str
    event_time: datetime
    price: float = Field(gt=0)
    quantity: float = Field(gt=0)
    side: str
    trade_id: int
    received_at: datetime


class RejectedTrade(BaseModel):
    entity: str | None = None
    event_time: datetime | None = None
    price: float | None = None
    quantity: float | None = None
    side: str | None = None
    trade_id: int | None = None
    received_at: datetime
    rejection_reason: str
