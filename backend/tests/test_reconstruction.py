from decimal import Decimal as D
import pytest
from profiler.reconstruction import reconstruct


def test_long_roundtrip(fill):
    trades, _ = reconstruct([fill(1), fill(2, "A", price="120", start="1", pnl="20")], [])
    t = trades[0]
    assert (t.gross_pnl, t.fees, t.net_pnl, t.duration_ms) == (D(20), D(2), D(18), 1000)
    assert t.complete and t.status == "Closed"


def test_short_roundtrip(fill):
    t = reconstruct([fill(1, "A"), fill(2, "B", price="90", start="-1", pnl="10")], [])[0][0]
    assert t.direction == "Short" and t.net_pnl == D(8)


def test_scale_in_partial_exit_weighted_basis(fill):
    fs = [
        fill(1, size="2"),
        fill(2, size="2", price="120", start="2"),
        fill(3, "A", size="1", price="130", start="4", pnl="20"),
        fill(4, "A", size="3", price="100", start="3", pnl="-30"),
    ]
    t = reconstruct(fs, [])[0][0]
    assert t.entry_price == D(110) and t.exit_price == D("107.5")
    assert t.max_size == 4 and t.net_pnl == -14 and t.partial_exits == 1 and t.additions == 1


@pytest.mark.parametrize(
    "side,start,exit_side,px,pnl,direction",
    [("B", "1", "A", "110", "10", "Short"), ("A", "-1", "B", "90", "10", "Long")],
)
def test_flip_splits_fee(fill, side, start, exit_side, px, pnl, direction):
    trades, _ = reconstruct([fill(1, side), fill(2, exit_side, size="3", price=px, start=start, pnl=pnl, fee="3")], [])
    assert len(trades) == 2
    assert trades[0].fees == 2 and trades[0].net_pnl == 8
    assert trades[1].fees == 2 and trades[1].remaining_size == 2 and trades[1].direction == direction
    assert sum(t.fees for t in trades) == 4


def test_preexisting_position_is_incomplete(fill):
    t = reconstruct([fill(1, "A", price="120", start="1", pnl="20")], [])[0][0]
    assert not t.complete and t.entry_time is None and t.net_pnl is None


def test_discontinuity(fill):
    trades, _ = reconstruct([fill(1), fill(2, "A", size="2", start="2")], [])
    assert len(trades) == 2 and all(not t.complete for t in trades)
    assert trades[0].status == "Discontinuous"


def test_same_timestamp_preserves_api_order_not_tid(fill):
    fs = [
        fill(90, time=1000),
        fill(2, size="1", start="1", time=1000),
        fill(1, "A", size="2", price="110", start="2", pnl="20", time=1000),
    ]
    trades, _ = reconstruct(fs, [])
    assert len(trades) == 1 and trades[0].complete and trades[0].net_pnl == 17


def test_dex_identity(fill):
    fs = [fill(1, coin="BTC"), fill(2, coin="xyz:BTC"), fill(3, "A", price="110", start="1", pnl="10", coin="BTC")]
    trades, _ = reconstruct(fs, [])
    assert len(trades) == 2 and trades[1].dex == "xyz" and trades[1].status == "Open"


def test_funding_received_and_paid_once(fill):
    funding = [
        {"time": 1500, "delta": {"coin": "BTC", "usdc": "-2"}},
        {"time": 1700, "delta": {"coin": "BTC", "usdc": "1"}},
    ]
    t = reconstruct([fill(1), fill(2, "A", price="110", start="1", pnl="10")], funding)[0][0]
    assert t.funding == -1 and t.net_pnl == 7


def test_funding_flip_boundary_is_ambiguous(fill):
    trades, notes = reconstruct(
        [fill(1), fill(2, "A", size="2", price="110", start="1", pnl="10")],
        [{"time": 2000, "delta": {"coin": "BTC", "usdc": "-2"}}],
    )
    assert notes and all(t.net_pnl is None for t in trades)
    assert sum(t.funding for t in trades) == 0


def test_aggregated_funding_not_falsely_allocated(fill):
    t, notes = reconstruct([fill(1)], [{"time": 2000, "delta": {"coin": "BTC", "usdc": "-2", "nSamples": 24}}])
    assert notes and not t[0].complete


def test_missing_funding_withholds_trade_net(fill):
    t = reconstruct([fill(1)], [], False)[0][0]
    assert t.net_pnl is None and not t.complete


def test_non_usdc_fee_not_dollars(fill):
    t = reconstruct([fill(1, feeToken="HYPE")], [])[0][0]
    assert not t.complete and t.net_pnl is None


def test_liquidation_metadata(fill):
    t = reconstruct(
        [fill(1), fill(2, "A", start="1", price="90", pnl="-10", liquidation={"liquidatedUser": "0x123"})], []
    )[0][0]
    assert t.liquidations == 1 and t.net_pnl == -12


def test_pnl_reconciliation_failure(fill):
    t = reconstruct([fill(1), fill(2, "A", start="1", price="110", pnl="50")], [])[0][0]
    assert not t.complete and t.gross_pnl == 50 and t.net_pnl is None


def test_rebate_is_negative_fee(fill):
    t = reconstruct([fill(1, fee="-1"), fill(2, "A", start="1", price="110", pnl="10", fee="-1")], [])[0][0]
    assert t.net_pnl == 12


def test_builder_fee_already_inclusive(fill):
    t = reconstruct([fill(1, builderFee="0.25")], [])[0][0]
    assert t.fees == 1


def test_spot_excluded(fill):
    assert reconstruct([fill(1, coin="@107")], [])[0] == []


def test_partial_then_add_uses_remaining_basis(fill):
    fs = [
        fill(1, size="2"),
        fill(2, "A", start="2", price="110", pnl="10"),
        fill(3, start="1", price="120"),
        fill(4, "A", size="2", start="2", price="130", pnl="40"),
    ]
    t = reconstruct(fs, [])[0][0]
    assert t.complete and t.gross_pnl == 50


def test_null_funding_sample_count_is_single_sample(fill):
    t = reconstruct(
        [fill(1), fill(2, "A", start="1", price="110", pnl="10")],
        [{"time": 1500, "delta": {"coin": "BTC", "usdc": "-2", "nSamples": None}}],
    )[0][0]
    assert t.complete and t.net_pnl == 6


def test_zero_fee_unknown_currency_does_not_invalidate(fill):
    t = reconstruct([fill(1, fee="0", feeToken="")], [])[0][0]
    assert t.complete and t.fees == 0


def test_known_collection_gap_invalidates_crossing_trade(fill):
    t = reconstruct([fill(1), fill(5, "A", start="1", price="110", pnl="10")], [], gaps=[[1500, 4500]])[0][0]
    assert not t.complete and t.net_pnl is None
