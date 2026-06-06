from __future__ import annotations

from pydantic import Field, field_validator

from polymarket.models.base import BaseModel
from polymarket.models.clob._validators import (
    EpochMsTimestamp,
    _DecimalFromString,  # pyright: ignore[reportPrivateUsage]
)
from polymarket.models.types import TokenId


class OrderBookLevel(BaseModel):
    price: _DecimalFromString
    size: _DecimalFromString


class OrderBook(BaseModel):
    market: str
    token_id: TokenId = Field(validation_alias="asset_id")
    timestamp: EpochMsTimestamp = None
    bids: tuple[OrderBookLevel, ...]
    """Bid levels in ascending price order, lowest bid first."""
    asks: tuple[OrderBookLevel, ...]
    """Ask levels in descending price order, highest ask first."""
    min_order_size: _DecimalFromString
    tick_size: _DecimalFromString
    neg_risk: bool
    last_trade_price: _DecimalFromString | None = None
    hash: str

    @field_validator("last_trade_price", mode="before")
    @classmethod
    def _parse_last_trade_price(cls, value: object) -> object:
        return None if value in (None, "") else value


__all__ = ["OrderBook", "OrderBookLevel"]
