"""Synthetic ONLY: deterministic browser fixture, never used by runtime."""

import json
import sys
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from fastapi.encoders import jsonable_encoder
from profiler.analytics import analyze

fills = []
base = 1780000000000
for i in range(40):
    coin = "BTC" if i % 3 else "ETH"
    price = 100 + i % 5 * 10
    win = i % 3 != 0
    exit_px = price + (20 if win else -10)
    for j, (side, px, start, pnl) in enumerate([("B", price, "0", "0"), ("A", exit_px, "1", str(exit_px - price))]):
        fills.append(
            {
                "coin": coin,
                "px": str(px),
                "sz": "1",
                "side": side,
                "time": base + i * 86400000 + j * 3600000,
                "startPosition": start,
                "closedPnl": pnl,
                "fee": "1",
                "feeToken": "USDC",
                "tid": i * 2 + j,
                "oid": i,
                "dir": "Open Long" if j == 0 else "Close Long",
            }
        )
s = {
    "wallet": "0x" + "1" * 40,
    "updated": base + 41 * 86400000,
    "fills": fills,
    "userFunding": [],
    "userNonFundingLedgerUpdates": [],
    "warnings": ["SYNTHETIC TEST FIXTURE — never used in production"],
    "endpoint_status": {"userFunding": "ok", "clearinghouseState": "ok"},
    "clearinghouseState": {"assetPositions": [], "marginSummary": {"accountValue": "1000"}},
    "historicalOrders": [],
    "portfolio": [["allTime", {"accountValueHistory": [[base + i * 86400000, str(1000 + i * 5)] for i in range(40)]}]],
}
out = Path("tests/e2e/fixtures")
out.mkdir(parents=True, exist_ok=True)
(out / "synthetic-analysis.json").write_text(
    json.dumps(jsonable_encoder(analyze(s), custom_encoder={Decimal: str}), indent=2) + "\n"
)
