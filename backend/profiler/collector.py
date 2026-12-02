"""Read-only Mainnet collector. Never accepts an upstream URL from a request."""

import asyncio
import json
import random
import time
from typing import Any
from decimal import Decimal, InvalidOperation

import httpx

INFO = "https://api.hyperliquid.xyz/info"


class UpstreamError(Exception):
    pass


def validate_payload(kind: str, payload: Any) -> None:
    """Validate required upstream contracts before interpreting absent values as zero."""

    def numeric(value):
        return Decimal(str(value)).is_finite()

    try:
        if kind == "clearinghouseState":
            valid = (
                isinstance(payload, dict)
                and isinstance(payload["assetPositions"], list)
                and numeric(payload["marginSummary"]["accountValue"])
            )
            valid = valid and all(
                isinstance(row["position"]["coin"], str)
                and numeric(row["position"]["szi"])
                and numeric(row["position"]["unrealizedPnl"])
                for row in payload["assetPositions"]
            )
        elif kind == "spotClearinghouseState":
            valid = (
                isinstance(payload, dict)
                and isinstance(payload["balances"], list)
                and all(numeric(row["total"]) and numeric(row["hold"]) for row in payload["balances"])
            )
        elif kind == "portfolio":
            valid = isinstance(payload, list) and all(
                isinstance(row, list)
                and len(row) == 2
                and isinstance(row[0], str)
                and isinstance(row[1]["accountValueHistory"], list)
                and all(isinstance(p[0], int) and numeric(p[1]) for p in row[1]["accountValueHistory"])
                for row in payload
            )
        elif kind == "historicalOrders":
            valid = isinstance(payload, list) and all(
                isinstance(row["order"], dict) and isinstance(row["order"]["timestamp"], int) for row in payload
            )
        elif kind == "spotMeta":
            valid = (
                isinstance(payload, dict)
                and isinstance(payload["tokens"], list)
                and isinstance(payload["universe"], list)
            )
        elif kind == "metaAndAssetCtxs":
            valid = (
                isinstance(payload, list)
                and len(payload) == 2
                and isinstance(payload[0]["universe"], list)
                and isinstance(payload[1], list)
            )
        elif kind == "userFunding":
            valid = isinstance(payload, list) and all(
                isinstance(row["time"], int)
                and isinstance(row["delta"]["coin"], str)
                and numeric(row["delta"]["usdc"])
                and (row["delta"].get("nSamples") is None or isinstance(row["delta"]["nSamples"], int))
                for row in payload
            )
        elif kind == "userNonFundingLedgerUpdates":
            valid = isinstance(payload, list) and all(
                isinstance(row["time"], int) and isinstance(row["delta"], dict) for row in payload
            )
        else:
            return
        if not valid:
            raise ValueError("schema")
    except (KeyError, TypeError, ValueError, InvalidOperation, IndexError) as exc:
        raise UpstreamError(f"Unexpected {kind} response schema") from exc


class Collector:
    def __init__(self, client: httpx.AsyncClient | None = None, pace: float = 0.35):
        self.client = client
        self.pace = pace
        self.lock = asyncio.Lock()
        self.next_request = 0.0

    async def post(self, body: dict) -> Any:
        async with self.lock:
            for attempt in range(4):
                await asyncio.sleep(max(self.pace, self.next_request - time.monotonic()))
                try:
                    if self.client:
                        response = await self.client.post(INFO, json=body)
                    else:
                        async with httpx.AsyncClient(timeout=25, follow_redirects=False) as client:
                            response = await client.post(INFO, json=body)
                    if response.status_code == 429 or response.status_code >= 500:
                        if attempt == 3:
                            raise UpstreamError(
                                "Hyperliquid is rate limiting or temporarily unavailable. Retry shortly."
                            )
                        await asyncio.sleep(
                            min(float(response.headers.get("retry-after", 0)), 10) or 2**attempt + random.random()
                        )
                        continue
                    response.raise_for_status()
                    payload = response.json()
                    weight = 2 if body.get("type") in ("clearinghouseState", "spotClearinghouseState") else 20
                    if isinstance(payload, list) and body.get("type") in (
                        "userFillsByTime",
                        "userFills",
                        "userFunding",
                        "historicalOrders",
                        "userNonFundingLedgerUpdates",
                    ):
                        weight += len(payload) // 20
                    self.next_request = time.monotonic() + (weight / 15 if self.pace else 0)
                    return payload
                except (httpx.HTTPError, ValueError) as exc:
                    if attempt == 3:
                        raise UpstreamError("Hyperliquid response unavailable or invalid.") from exc
                    await asyncio.sleep(2**attempt)
        raise UpstreamError("Upstream request exhausted retries")

    async def pages(
        self, kind: str, wallet: str, start: int, end: int, cap: int, max_pages: int = 40
    ) -> tuple[list[dict], list[str]]:
        result: list[dict] = []
        seen: set[str] = set()
        cursor = start
        notes: list[str] = []
        for _ in range(max_pages):
            body: dict = {"type": kind, "user": wallet, "startTime": cursor, "endTime": end}
            if kind == "userFillsByTime":
                body["aggregateByTime"] = False
            page = await self.post(body)
            if not isinstance(page, list):
                raise UpstreamError(f"Unexpected {kind} response schema")
            validate_payload(kind, page)
            fresh = 0
            for row in page:
                key = f"{row['coin']}:{row['tid']}" if kind == "userFillsByTime" else json.dumps(row, sort_keys=True)
                if key not in seen:
                    seen.add(key)
                    result.append(row)
                    fresh += 1
            if len(page) < cap:
                break
            boundary = max(int(row["time"]) for row in page)
            if boundary == cursor and fresh == 0:
                notes.append(
                    f"{kind}: timestamp boundary saturated; missing records possible. Pagination stopped without skipping timestamps."
                )
                break
            cursor = boundary  # inclusive overlap; never +1, which loses same-timestamp records
        else:
            notes.append(f"{kind}: bounded pagination exhausted; history incomplete.")
        if kind == "userFillsByTime" and len(result) >= 10000:
            notes.append(
                "Documented recent-10,000-fill threshold reached or exceeded; returned records retained, lifetime completeness is not established."
            )
        return sorted(result, key=lambda row: row["time"]), notes

    async def collect(self, wallet: str) -> dict:
        now = int(time.time() * 1000)
        fills, notes = await self.pages("userFillsByTime", wallet, 0, now, 2000, 12)
        # Preserve the latest tail even when a bounded history walk stops early.
        latest = await self.post({"type": "userFills", "user": wallet, "aggregateByTime": False})
        if not isinstance(latest, list):
            raise UpstreamError("Unexpected userFills schema")
        walk_end = max((f["time"] for f in fills), default=now)
        tail_start = min((f["time"] for f in latest), default=now)
        gaps = [[walk_end, tail_start]] if latest and tail_start > walk_end and notes else []
        seen = {(f["coin"], f["tid"]) for f in fills}
        fills.extend(f for f in latest if (f["coin"], f["tid"]) not in seen and f["time"] <= now)
        fills.sort(key=lambda f: f["time"])
        if any("bounded pagination" in note or "saturated" in note for note in notes):
            notes.append(
                "Latest userFills tail included; a gap may remain between the bounded history walk and the latest tail."
            )
        first = min((f["time"] for f in fills), default=now)
        snapshot: dict[str, Any] = {
            "wallet": wallet,
            "gaps": gaps,
            "updated": now,
            "fills": fills,
            "warnings": notes,
            "endpoint_status": {},
        }
        for kind, cap in [("userFunding", 500), ("userNonFundingLedgerUpdates", 500)]:
            try:
                values, issues = await self.pages(kind, wallet, first, now, cap)
                snapshot[kind] = values
                snapshot["warnings"].extend(issues)
                snapshot["endpoint_status"][kind] = "partial" if issues else "ok"
            except UpstreamError:
                snapshot[kind] = []
                snapshot["warnings"].append(f"{kind} unavailable; related metrics withheld.")
                snapshot["endpoint_status"][kind] = "unavailable"
        for kind in [
            "clearinghouseState",
            "portfolio",
            "historicalOrders",
            "spotClearinghouseState",
            "spotMeta",
            "metaAndAssetCtxs",
        ]:
            try:
                snapshot[kind] = await self.post(
                    {"type": kind, **({"user": wallet} if kind not in ["spotMeta", "metaAndAssetCtxs"] else {})}
                )
                validate_payload(kind, snapshot[kind])
                snapshot["endpoint_status"][kind] = "ok"
            except UpstreamError:
                snapshot[kind] = [] if kind in ["portfolio", "historicalOrders", "metaAndAssetCtxs"] else {}
                snapshot["warnings"].append(f"{kind} unavailable; related views may be incomplete.")
                snapshot["endpoint_status"][kind] = "unavailable"
        # Query each observed HIP-3 DEX independently; never merge identically named markets.
        snapshot["dexStates"] = {}
        for dex in sorted({f["coin"].split(":")[0] for f in fills if ":" in f["coin"]})[:20]:
            try:
                state = await self.post({"type": "clearinghouseState", "user": wallet, "dex": dex})
                validate_payload("clearinghouseState", state)
                snapshot["dexStates"][dex] = state
            except UpstreamError:
                snapshot["warnings"].append(f"Current state for DEX {dex} unavailable.")
        return snapshot
