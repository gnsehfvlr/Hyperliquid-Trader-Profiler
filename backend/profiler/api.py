import asyncio
import logging
import os
import time
from collections import OrderedDict, deque
from decimal import Decimal
from typing import Any, Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.encoders import jsonable_encoder
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, ValidationError

from .analytics import analyze
from .collector import Collector, UpstreamError
from .intelligence import explain
from .models import AnalysisRequest
from .reports import csv_export, html_report, pdf_report
from .storage import Store

logger = logging.getLogger("profiler")
app = FastAPI(
    title="Hyperliquid Trader Profiler",
    version="1.0.0",
    description="Read-only Mainnet analytics. Decimal financial values are serialized as strings.",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:3000").split(","),
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)
collector = Collector()
store = Store(os.getenv("DATABASE_PATH", ".cache/profiler.sqlite"))
slots = asyncio.Semaphore(2)
rate: OrderedDict[str, deque] = OrderedDict()


class AnalysisResponse(BaseModel):
    wallet: str
    updated: int
    period: dict[str, Any]
    coverage: dict[str, Any]
    metrics: dict[str, Any]
    styles: list[str]
    scores: list[dict[str, Any]]
    behaviors: list[dict[str, Any]]
    warnings: list[str]
    trades: list[dict[str, Any]]
    fills: list[dict[str, Any]]
    positions: list[dict[str, Any]]
    equity: list[dict[str, Any]]
    pnl_series: list[dict[str, Any]]
    daily: list[dict[str, Any]]
    assets: list[dict[str, Any]]
    activity: list[list[int]]
    streaks: list[dict[str, Any]]
    spot: dict[str, Any]
    orders: list[dict[str, Any]]
    ledger: list[dict[str, Any]]


@app.middleware("http")
async def limits(request: Request, call_next):
    if request.url.path != "/health":
        ip = request.client.host if request.client else "unknown"
        now = time.monotonic()
        queue = rate.setdefault(ip, deque())
        rate.move_to_end(ip)
        while len(rate) > 10000:
            rate.popitem(last=False)
        while queue and queue[0] < now - 60:
            queue.popleft()
        if len(queue) >= 30:
            return JSONResponse(
                {"detail": "Request limit reached. Retry in one minute."},
                status_code=429,
                headers={"Retry-After": "60"},
            )
        queue.append(now)
        if request.method == "POST":
            body = bytearray()
            async for chunk in request.stream():
                body.extend(chunk)
                if len(body) > 8192:
                    return JSONResponse({"detail": "Request body too large."}, status_code=413)
            request._body = bytes(body)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/health")
async def health():
    return {"status": "ok", "network": "mainnet", "read_only": True}


async def get_analysis(query: AnalysisRequest):
    now = int(time.time() * 1000)
    if query.start > (query.end if query.end is not None else now) or (
        query.end is not None and query.end > now + 60000
    ):
        raise HTTPException(422, "Invalid time range: start must not exceed end; end cannot be in the future.")
    try:
        async with asyncio.timeout(180):
            async with slots:
                snapshot = (
                    None if query.refresh else store.get(query.wallet, int(os.getenv("CACHE_TTL_SECONDS", "300")))
                )
                if snapshot is None:
                    snapshot = await collector.collect(query.wallet)
                    store.put(query.wallet, snapshot)
                data = await asyncio.to_thread(analyze, snapshot, query.start, query.end)
                encoded = jsonable_encoder(data, custom_encoder={Decimal: str})
                store.save_analysis(encoded)
                return encoded
    except (UpstreamError, TimeoutError) as exc:
        raise HTTPException(
            503, "Mainnet data is temporarily unavailable or collection timed out. Please retry."
        ) from exc
    except (ValidationError, KeyError, TypeError, ArithmeticError) as exc:
        logger.error("analysis_failed kind=%s", type(exc).__name__)
        raise HTTPException(
            502, "Upstream data could not be safely analyzed. No estimated values were substituted."
        ) from exc


@app.post("/api/analyze", response_model=AnalysisResponse)
async def analysis(query: AnalysisRequest):
    return await get_analysis(query)


@app.post("/api/insights")
async def insights(query: AnalysisRequest):
    data = store.get_analysis(query.wallet, query.start, query.end) or await get_analysis(query)
    return await explain(data)


@app.get("/api/report/{wallet}")
async def report(
    wallet: str, format: Literal["html", "pdf", "json", "csv", "fills"] = "html", start: int = 0, end: int | None = None
):
    try:
        query = AnalysisRequest(wallet=wallet, start=start, end=end)
    except ValidationError as exc:
        raise HTTPException(422, "Invalid wallet or range") from exc
    data = store.get_analysis(query.wallet, query.start, query.end) or await get_analysis(query)
    extension = "csv" if format == "fills" else format
    headers = {"Content-Disposition": f'attachment; filename="trader-{wallet[:10]}.{extension}"'}
    if format == "json":
        return JSONResponse(data, headers=headers)
    if format in ("csv", "fills"):
        return Response(csv_export(data, format == "fills"), media_type="text/csv", headers=headers)
    if format == "pdf":
        return Response(await asyncio.to_thread(pdf_report, data), media_type="application/pdf", headers=headers)
    headers["Content-Security-Policy"] = (
        "default-src 'none'; style-src 'unsafe-inline'; img-src data:; frame-ancestors 'none'"
    )
    return Response(html_report(data), media_type="text/html", headers=headers)
