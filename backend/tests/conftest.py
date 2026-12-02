from decimal import Decimal
import pytest
from profiler.models import Fill


@pytest.fixture
def fill():
    def make(tid, side="B", size="1", price="100", start="0", pnl="0", fee="1", time=None, coin="BTC", **extra):
        return Fill(
            coin=coin,
            px=Decimal(price),
            sz=Decimal(size),
            side=side,
            time=tid * 1000 if time is None else time,
            startPosition=Decimal(start),
            closedPnl=Decimal(pnl),
            fee=Decimal(fee),
            tid=tid,
            oid=tid,
            dir="Open Long",
            **extra,
        )

    return make


@pytest.fixture
def snapshot():
    def make(fills=None, funding=None, **extra):
        return {
            "wallet": "0x" + "1" * 40,
            "updated": 10000000,
            "fills": [f.model_dump(mode="json") for f in (fills or [])],
            "userFunding": funding or [],
            "userNonFundingLedgerUpdates": [],
            "warnings": [],
            "endpoint_status": {"userFunding": "ok", "clearinghouseState": "ok"},
            "clearinghouseState": {"assetPositions": [], "marginSummary": {"accountValue": "1000"}},
            "historicalOrders": [],
            "portfolio": [],
            **extra,
        }

    return make
