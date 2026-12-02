import json
import httpx
import pytest
from fastapi.testclient import TestClient
from profiler.collector import Collector, UpstreamError
from profiler.storage import Store
from profiler.api import app
from profiler import api
from profiler.analytics import analyze
from profiler.intelligence import explain
from profiler.reports import csv_export, html_report, pdf_report


async def test_pagination_overlaps_and_deduplicates():
    requests = []
    pages = [
        [{"coin": "BTC", "tid": 1, "time": 1}, {"coin": "BTC", "tid": 2, "time": 2}],
        [{"coin": "BTC", "tid": 2, "time": 2}, {"coin": "BTC", "tid": 3, "time": 2}],
        [{"coin": "BTC", "tid": 2, "time": 2}, {"coin": "BTC", "tid": 3, "time": 2}],
    ]

    def handler(request):
        requests.append(json.loads(request.content))
        return httpx.Response(200, json=pages.pop(0))

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        rows, warnings = await Collector(client, 0).pages("userFillsByTime", "0x" + "1" * 40, 0, 10, 2)
    assert len(rows) == 3 and warnings and requests[1]["startTime"] == 2 and requests[2]["startTime"] == 2


async def test_retry_rate_limit(monkeypatch):
    calls = 0

    async def no_sleep(n):
        pass

    monkeypatch.setattr("profiler.collector.asyncio.sleep", no_sleep)

    def handler(request):
        nonlocal calls
        calls += 1
        return httpx.Response(429 if calls < 3 else 200, json=[])

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as c:
        assert await Collector(c, 0).post({"type": "userFills"}) == []
    assert calls == 3


async def test_timeout_bounded(monkeypatch):
    async def no_sleep(n):
        pass

    monkeypatch.setattr("profiler.collector.asyncio.sleep", no_sleep)

    def handler(request):
        raise httpx.ReadTimeout("timeout")

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as c:
        with pytest.raises(UpstreamError):
            await Collector(c, 0).post({"type": "userFills"})


async def test_invalid_schema():
    async with httpx.AsyncClient(transport=httpx.MockTransport(lambda r: httpx.Response(200, json={}))) as c:
        with pytest.raises(UpstreamError):
            await Collector(c, 0).pages("userFillsByTime", "0x" + "1" * 40, 0, 10, 2000)


def test_store_roundtrip_ttl_and_sql(tmp_path):
    s = Store(str(tmp_path / "test.sqlite"))
    s.put("'; DROP TABLE snapshots;--", {"x": 1})
    assert s.get("'; DROP TABLE snapshots;--") == {"x": 1}
    assert s.get("'; DROP TABLE snapshots;--", -1) is None
    s.put("wallet", {"x": 2})
    assert s.get("wallet") == {"x": 2}


async def test_ai_without_key(snapshot, monkeypatch):
    monkeypatch.delenv("AI_API_KEY", raising=False)
    result = await explain(analyze(snapshot()))
    assert result["mode"] == "Evidence-based analysis"


async def test_ai_unknown_evidence_falls_back(snapshot, monkeypatch):
    monkeypatch.setenv("AI_API_KEY", "test-only-not-real")

    class Client:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def post(self, *args, **kwargs):
            return httpx.Response(
                200,
                request=httpx.Request("POST", "https://example.com"),
                json={"choices": [{"message": {"content": '{"evidence_ids":["invented"],"assessment":"mixed"}'}}]},
            )

    monkeypatch.setattr("profiler.intelligence.httpx.AsyncClient", lambda **kw: Client())
    result = await explain(analyze(snapshot()))
    assert result["mode"] == "Evidence-based analysis" and "failed" in result["notice"]


def test_exports(snapshot, fill):
    a = analyze(snapshot([fill(1), fill(2, "A", price="110", start="1", pnl="10")]))
    a["behaviors"][0]["title"] = "<script>alert(1)</script>"
    html = html_report(a)
    assert "<script>" not in html and "&lt;script&gt;" in html
    assert pdf_report(a).startswith(b"%PDF")
    assert "net_pnl" in csv_export(a)
    assert "feeToken" in csv_export(a, True)


def test_csv_formula_neutralization():
    from profiler.reports import safe_cell

    assert safe_cell("=1+1") == "'=1+1"
    assert safe_cell("@SUM(A1)") == "'@SUM(A1)"
    assert safe_cell("BTC") == "BTC"


def test_http_analysis_and_exports(snapshot, tmp_path, monkeypatch):
    store = Store(str(tmp_path / "api.sqlite"))
    store.put("0x" + "1" * 40, snapshot())
    monkeypatch.setattr(api, "store", store)
    api.rate.clear()
    with TestClient(app) as c:
        assert c.get("/health").status_code == 200
        r = c.post("/api/analyze", json={"wallet": "0x" + "1" * 40})
        assert r.status_code == 200 and r.json()["metrics"]["net_pnl"] == "0"
        for f in ["html", "pdf", "json", "csv", "fills"]:
            r = c.get("/api/report/" + "0x" + "1" * 40, params={"format": f})
            assert r.status_code == 200 and "attachment" in r.headers["content-disposition"]
        assert c.post("/api/analyze", json={"wallet": "bad"}).status_code == 422
        assert c.post("/api/analyze", json={"wallet": "0x" + "1" * 40, "start": 20, "end": 10}).status_code == 422
        assert c.post("/api/analyze", content="x" * 9000).status_code == 413


def test_http_upstream_error(monkeypatch):
    async def fail(query):
        raise api.HTTPException(503, "Temporarily unavailable")

    monkeypatch.setattr(api, "get_analysis", fail)
    api.rate.clear()
    with TestClient(app) as c:
        assert c.post("/api/analyze", json={"wallet": "0x" + "1" * 40}).status_code == 503


def test_http_rate_limit():
    api.rate.clear()
    with TestClient(app) as c:
        for _ in range(30):
            c.get("/openapi.json")
        assert c.get("/openapi.json").status_code == 429
    api.rate.clear()


async def test_collector_latest_tail_and_optional_failure(monkeypatch):
    c = Collector(pace=0)

    async def pages(kind, wallet, start, end, cap, max_pages=40):
        if kind == "userFillsByTime":
            return (
                [{"coin": "BTC", "tid": 1, "time": 100}],
                ["userFillsByTime: bounded pagination exhausted; history incomplete."],
            )
        return ([], [])

    async def post(body):
        if body["type"] == "userFills":
            return [{"coin": "BTC", "tid": 2, "time": 500}]
        if body["type"] == "portfolio":
            raise UpstreamError("unavailable")
        return [] if body["type"] in ["historicalOrders", "metaAndAssetCtxs"] else {}

    monkeypatch.setattr(c, "pages", pages)
    monkeypatch.setattr(c, "post", post)
    s = await c.collect("0x" + "1" * 40)
    assert [f["tid"] for f in s["fills"]] == [1, 2]
    assert s["gaps"] == [[100, 500]] and s["endpoint_status"]["portfolio"] == "unavailable"


def test_retained_analysis_reproducible(tmp_path, snapshot):
    from fastapi.encoders import jsonable_encoder
    from decimal import Decimal

    store = Store(str(tmp_path / "test.sqlite"))
    data = jsonable_encoder(analyze(snapshot()), custom_encoder={Decimal: str})
    store.save_analysis(data)
    assert store.get_analysis(data["wallet"], 0, data["period"]["end"]) == data
    assert store.get_analysis(data["wallet"], 1, data["period"]["end"]) is None


@pytest.mark.parametrize(
    "kind,payload",
    [
        ("clearinghouseState", {}),
        ("spotClearinghouseState", {}),
        ("portfolio", [["allTime", {}]]),
        ("historicalOrders", [{}]),
        ("spotMeta", {}),
        ("metaAndAssetCtxs", []),
        ("userFunding", [{"time": 1, "delta": {"coin": "BTC", "usdc": "NaN"}}]),
        ("userNonFundingLedgerUpdates", [{"time": "bad"}]),
    ],
)
def test_malformed_optional_endpoint_not_interpreted_as_zero(kind, payload):
    from profiler.collector import validate_payload

    with pytest.raises(UpstreamError):
        validate_payload(kind, payload)
