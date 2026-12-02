from decimal import Decimal as D
import pytest
from pydantic import ValidationError
from profiler.analytics import analyze, maximum_drawdown
from profiler.models import AnalysisRequest, Fill


@pytest.mark.parametrize("wallet", ["0x" + "a" * 40, "0x" + "A" * 40, "0x" + "0" * 40])
def test_wallet_valid(wallet):
    assert AnalysisRequest(wallet=wallet).wallet == wallet.lower()


@pytest.mark.parametrize(
    "wallet", ["0x123", "https://example.com", "0x" + "g" * 40, "1" * 40, " 0x" + "1" * 40, "<script>"]
)
def test_wallet_invalid(wallet):
    with pytest.raises(ValidationError):
        AnalysisRequest(wallet=wallet)


@pytest.mark.parametrize("field,value", [("px", "NaN"), ("fee", "Infinity"), ("sz", "-1"), ("px", "0"), ("side", "Z")])
def test_invalid_fill(fill, field, value):
    raw = fill(1).model_dump()
    raw[field] = value
    with pytest.raises(ValidationError):
        Fill.model_validate(raw)


def test_hand_calculated_metrics(fill, snapshot):
    fs = [
        fill(1, fee="0"),
        fill(2, "A", price="120", start="1", pnl="20", fee="0"),
        fill(3, fee="0"),
        fill(4, "A", price="90", start="1", pnl="-10", fee="0"),
        fill(5, fee="0"),
        fill(6, "A", start="1", fee="0"),
    ]
    m = analyze(snapshot(fs))["metrics"]
    assert m["net_pnl"] == 10 and m["win_rate"] == D(100) / 3
    assert m["profit_factor"] == 2 and m["payoff_ratio"] == 2
    assert m["expected_value"] == D(10) / 3
    assert m["winning_trades"] == m["losing_trades"] == m["break_even_trades"] == 1
    assert m["average_holding_ms"] == 1000 and m["median_holding_ms"] == 1000
    assert m["max_consecutive_wins"] == m["max_consecutive_losses"] == 1


def test_zero_denominators_are_na(snapshot):
    m = analyze(snapshot())["metrics"]
    for k in [
        "win_rate",
        "profit_factor",
        "payoff_ratio",
        "expected_value",
        "average_holding_ms",
        "cashflow_adjusted_return",
        "sharpe_ratio",
    ]:
        assert m[k] is None


def test_no_losses_pf_not_infinity(fill, snapshot):
    m = analyze(snapshot([fill(1), fill(2, "A", start="1", price="110", pnl="10")]))["metrics"]
    assert m["profit_factor"] is None and m["win_rate"] == 100


def test_incomplete_not_counted_as_trade(fill, snapshot):
    m = analyze(snapshot([fill(1, "A", start="1", price="110", pnl="10")]))["metrics"]
    assert m["total_trades"] == 0 and m["realized_pnl"] == 10 and m["net_pnl"] == 9


def test_range_changes_fills_and_cohort(fill, snapshot):
    s = snapshot([fill(1), fill(2, "A", start="1", price="110", pnl="10")])
    a = analyze(s, start=1500, end=2500)
    assert a["metrics"]["total_fills"] == 1 and a["metrics"]["total_trades"] == 0
    assert a["metrics"]["net_pnl"] == 9


def test_deposit_not_profit(snapshot):
    a = analyze(
        snapshot(
            userNonFundingLedgerUpdates=[{"time": 100, "delta": {"type": "deposit", "usdc": "100000"}}],
            portfolio=[["allTime", {"accountValueHistory": [[100, "100000"]]}]],
        )
    )
    assert a["metrics"]["net_pnl"] == 0 and a["metrics"]["cashflow_adjusted_return"] is None


def test_missing_funding_withholds_net(fill, snapshot):
    a = analyze(snapshot([fill(1)], endpoint_status={"userFunding": "unavailable"}))
    assert a["metrics"]["net_pnl"] is None and a["metrics"]["unrealized_pnl"] is None


def test_drawdown_manual():
    assert maximum_drawdown([D(0), D(100), D(80), D(120), D(60), D(90)]) == 60
    assert maximum_drawdown([]) is None
    assert maximum_drawdown([D(0), D(-20), D(-30)]) == 30


def test_scores_insufficient(snapshot):
    assert all(s["value"] is None for s in analyze(snapshot())["scores"])


def test_style_and_scores_require_samples(fill, snapshot):
    fs = []
    for i in range(20):
        fs.extend([fill(2 * i + 1, fee="0"), fill(2 * i + 2, "A", start="1", price="110", pnl="10", fee="0")])
    a = analyze(snapshot(fs))
    assert "Scalper" in a["styles"] and "Concentrated Trader" in a["styles"]
    assert a["scores"][0]["value"] == 100


def test_invalid_row_partial_totals(fill, snapshot):
    s = snapshot([fill(1)])
    s["fills"].append({"coin": "BTC"})
    a = analyze(s)
    assert a["coverage"]["invalid_fills"] == 1 and a["metrics"]["net_pnl"] is None


def test_intraday_curve_reconciles_with_observed_net(fill, snapshot):
    a = analyze(snapshot([fill(1), fill(2, "A", start="1", price="110", pnl="10")]))
    assert len(a["daily"]) == 1 and len(a["pnl_series"]) == 2
    assert a["pnl_series"][-1]["value"] == a["metrics"]["net_pnl"] == 8
