"""Wire models. Decimal values serialize as strings, never binary floats."""

from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

ZERO = Decimal("0")


class Fill(BaseModel):
    model_config = ConfigDict(extra="allow")
    coin: str = Field(min_length=1, max_length=100)
    px: Decimal = Field(gt=0)
    sz: Decimal = Field(gt=0)
    side: Literal["B", "A"]
    time: int = Field(ge=0)
    startPosition: Decimal
    closedPnl: Decimal
    fee: Decimal
    feeToken: str = "USDC"
    tid: int
    oid: int
    dir: str = ""
    hash: str = ""
    liquidation: dict[str, Any] | None = None

    @field_validator("px", "sz", "startPosition", "closedPnl", "fee")
    @classmethod
    def finite(cls, value: Decimal) -> Decimal:
        if not value.is_finite():
            raise ValueError("Non-finite financial value")
        return value

    @property
    def perpetual(self) -> bool:
        return not self.coin.startswith("@") and "/" not in self.coin and self.dir not in ("Buy", "Sell")


class Trade(BaseModel):
    id: str
    coin: str
    dex: str
    direction: Literal["Long", "Short"]
    entry_time: int | None
    observed_start: int
    exit_time: int | None = None
    entry_price: Decimal | None = None
    exit_price: Decimal | None = None
    max_size: Decimal = ZERO
    remaining_size: Decimal = ZERO
    entry_size: Decimal = ZERO
    exit_size: Decimal = ZERO
    gross_pnl: Decimal = ZERO
    fees: Decimal = ZERO
    funding: Decimal = ZERO
    net_pnl: Decimal | None = None
    duration_ms: int | None = None
    status: Literal["Open", "Closed", "Discontinuous"] = "Open"
    complete: bool = True
    reasons: list[str] = Field(default_factory=list)
    fill_ids: list[int] = Field(default_factory=list)
    partial_exits: int = 0
    additions: int = 0
    losing_additions: int = 0
    liquidations: int = 0


class AnalysisRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    wallet: str
    start: int = Field(default=0, ge=0)
    end: int | None = Field(default=None, ge=0)
    refresh: bool = False

    @field_validator("wallet")
    @classmethod
    def address(cls, value: str) -> str:
        import re

        if not re.fullmatch(r"0x[0-9a-fA-F]{40}", value):
            raise ValueError("Enter a 0x-prefixed, 40-character hexadecimal wallet address.")
        return value.lower()
