"""Decimal accounting; explicit populations and unavailable metrics.

See docs/methodology.md. Return ratios are intentionally withheld until
cash-flow timing, scope, and capital denominators can be reconciled.
"""

from collections import defaultdict
from datetime import UTC, datetime
from decimal import Decimal
from statistics import median
from typing import Any

from pydantic import ValidationError

from .models import ZERO, Fill
from .reconstruction import reconstruct


def ratio(a, b):
    return a / b if b else None


def maximum_drawdown(values: list[Decimal]) -> Decimal | None:
    if not values:
        return None
    peak = values[0]
    worst = ZERO
    for value in values:
        peak = max(peak, value)
        worst = max(worst, peak - value)
    return worst


def analyze(snapshot: dict, start: int = 0, end: int | None = None) -> dict[str, Any]:
    end = min(end if end is not None else snapshot["updated"], snapshot["updated"])
    warnings = list(snapshot["warnings"])
    parsed: list[Fill] = []
    invalid = 0
    for raw in snapshot["fills"]:
        try:
            parsed.append(Fill.model_validate(raw))
        except ValidationError:
            invalid += 1
    if invalid:
        warnings.append(f"{invalid} invalid fills excluded; financial totals are partial.")
    funding_ok = snapshot["endpoint_status"].get("userFunding") == "ok"
    funding_all = snapshot.get("userFunding", [])
    trades, notes = reconstruct(parsed, funding_all, funding_ok, snapshot.get("gaps", []))
    warnings.extend(notes)
    window_fills = [f for f in parsed if start <= f.time <= end]
    perps = [f for f in window_fills if f.perpetual]
    window_funding = [f for f in funding_all if start <= f["time"] <= end]
    # Full lifecycle must fit inside the selected period; no hidden pre-period costs.
    selected = [t for t in trades if t.observed_start <= end and (t.exit_time is None or t.exit_time >= start)]
    eligible = [
        t
        for t in selected
        if t.complete
        and t.status == "Closed"
        and t.entry_time is not None
        and t.entry_time >= start
        and t.exit_time is not None
        and t.exit_time <= end
    ]
    net = [t.net_pnl for t in eligible if t.net_pnl is not None]
    wins, losses = [v for v in net if v > 0], [v for v in net if v < 0]
    durations = [Decimal(t.duration_ms) for t in eligible if t.duration_ms is not None]
    gross = sum((f.closedPnl for f in perps), ZERO)
    fees = sum((f.fee for f in perps if f.feeToken == "USDC"), ZERO)
    funding = sum((Decimal(str(f["delta"]["usdc"])) for f in window_funding), ZERO)
    currencies_ok = all(f.feeToken == "USDC" or not f.fee for f in perps)
    observed_net = gross - fees + funding if funding_ok and currencies_ok and not invalid else None
    volume = sum((f.px * f.sz for f in perps), ZERO)
    daily: dict = defaultdict(lambda: {"gross": ZERO, "fees": ZERO, "funding": ZERO, "volume": ZERO, "fills": 0})
    assets: dict = defaultdict(lambda: {"volume": ZERO, "gross_pnl": ZERO, "fees": ZERO, "funding": ZERO, "fills": 0})
    hours = [[0 for _ in range(24)] for _ in range(7)]
    for f in perps:
        dt = datetime.fromtimestamp(f.time / 1000, UTC)
        day = daily[dt.strftime("%Y-%m-%d")]
        for row in [day, assets[f.coin]]:
            row["volume"] += f.px * f.sz
            row["fees"] += f.fee if f.feeToken == "USDC" else ZERO
            row["fills"] += 1
        day["gross"] += f.closedPnl
        assets[f.coin]["gross_pnl"] += f.closedPnl
        hours[dt.weekday()][dt.hour] += 1
    for f in window_funding:
        daily[datetime.fromtimestamp(f["time"] / 1000, UTC).strftime("%Y-%m-%d")]["funding"] += Decimal(
            f["delta"]["usdc"]
        )
        assets[f["delta"]["coin"]]["funding"] += Decimal(f["delta"]["usdc"])
    curve, cumulative, peak = [], ZERO, ZERO
    for day, values in sorted(daily.items()):
        daily_net = values["gross"] - values["fees"] + values["funding"]
        cumulative += daily_net
        peak = max(peak, cumulative)
        curve.append(
            {
                "date": day,
                **values,
                "net": daily_net if observed_net is not None else None,
                "cumulative": cumulative if observed_net is not None else None,
                "drawdown": cumulative - peak if observed_net is not None else None,
            }
        )
    # Intraday cumulative PnL: actual event accounting, bounded display samples.
    cash_events: dict[int, Decimal] = defaultdict(lambda: ZERO)
    for fill in perps:
        cash_events[fill.time] += fill.closedPnl - (fill.fee if fill.feeToken == "USDC" else ZERO)
    for event in window_funding:
        cash_events[event["time"]] += Decimal(event["delta"]["usdc"])
    pnl_series = []
    running = ZERO
    ordered = sorted(cash_events.items())
    stride = max(1, (len(ordered) + 599) // 600)
    for i, (timestamp, cash) in enumerate(ordered):
        running += cash
        if i % stride == 0 or i == len(ordered) - 1:
            pnl_series.append({"time": timestamp, "value": running if observed_net is not None else None})
    max_dd = maximum_drawdown([ZERO] + [p["cumulative"] for p in curve]) if curve and observed_net is not None else None
    asset_rows = [
        {
            "coin": coin,
            **row,
            "share": ratio(row["volume"] * 100, volume),
            "net": row["gross_pnl"] - row["fees"] + row["funding"] if observed_net is not None else None,
        }
        for coin, row in assets.items()
    ]
    asset_rows.sort(key=lambda row: row["volume"], reverse=True)
    concentration = sum(((row["volume"] / volume) ** 2 for row in asset_rows), ZERO) if volume else None
    avg_win, avg_loss = ratio(sum(wins, ZERO), len(wins)), ratio(sum(losses, ZERO), len(losses))
    streak_w = streak_l = max_w = max_l = 0
    streaks = []
    for t in sorted(eligible, key=lambda t: t.exit_time or 0):
        value = t.net_pnl or ZERO
        streak_w = streak_w + 1 if value > 0 else 0
        streak_l = streak_l + 1 if value < 0 else 0
        max_w, max_l = max(max_w, streak_w), max(max_l, streak_l)
        streaks.append(
            {
                "id": t.id,
                "time": t.exit_time,
                "net": value,
                "outcome": "Win" if value > 0 else "Loss" if value < 0 else "Flat",
            }
        )
    states = {"Hyperliquid": snapshot.get("clearinghouseState", {}), **snapshot.get("dexStates", {})}
    positions = [
        {"dex": dex, **item["position"]} for dex, state in states.items() for item in state.get("assetPositions", [])
    ]
    account_value = snapshot.get("clearinghouseState", {}).get("marginSummary", {}).get("accountValue")
    unrealized = (
        sum((Decimal(p["unrealizedPnl"]) for p in positions), ZERO)
        if snapshot["endpoint_status"].get("clearinghouseState") == "ok"
        else None
    )
    portfolio = dict(snapshot.get("portfolio", []))
    history = portfolio.get("allTime", {}).get("accountValueHistory", [])
    equity = [{"time": t, "value": value} for t, value in history if start <= t <= end]
    holding = median(durations) if durations else None
    styles = []
    if len(eligible) >= 5 and holding is not None:
        styles.append(
            "Scalper"
            if holding < 5 * 60000
            else "Day Trader"
            if holding < 86400000
            else "Swing Trader"
            if holding < 7 * 86400000
            else "Position Trader"
        )
    if len(perps) >= 20 and concentration is not None:
        styles.append("Concentrated Trader" if concentration > Decimal(".5") else "Multi-asset Trader")
    longs = sum(t.direction == "Long" for t in eligible)
    short = len(eligible) - longs
    if len(eligible) >= 10 and max(longs, short) / len(eligible) >= 0.8:
        styles.append("Directional Trader")
    avg_win_hold = ratio(
        sum((Decimal(t.duration_ms or 0) for t in eligible if (t.net_pnl or ZERO) > 0), ZERO), len(wins)
    )
    avg_loss_hold = ratio(
        sum((Decimal(t.duration_ms or 0) for t in eligible if (t.net_pnl or ZERO) < 0), ZERO), len(losses)
    )
    metrics = {
        "total_trades": len(eligible),
        "observed_lifecycles": len(selected),
        "total_fills": len(window_fills),
        "perp_fills": len(perps),
        "spot_fills": len(window_fills) - len(perps),
        "volume": volume,
        "realized_pnl": gross,
        "unrealized_pnl": unrealized,
        "net_pnl": observed_net,
        "trading_fees": fees if currencies_ok else None,
        "funding": funding if funding_ok else None,
        "win_rate": ratio(Decimal(len(wins)) * 100, len(net)),
        "winning_trades": len(wins),
        "losing_trades": len(losses),
        "break_even_trades": len(net) - len(wins) - len(losses),
        "average_win": avg_win,
        "average_loss": avg_loss,
        "best_trade": max(net) if net else None,
        "worst_trade": min(net) if net else None,
        "average_holding_ms": ratio(sum(durations, ZERO), len(durations)),
        "median_holding_ms": holding,
        "long_trades": longs,
        "short_trades": short,
        "long_short_ratio": ratio(Decimal(longs), short),
        "profit_factor": ratio(sum(wins, ZERO), abs(sum(losses, ZERO))),
        "payoff_ratio": ratio(avg_win, abs(avg_loss)) if avg_win is not None and avg_loss is not None else None,
        "expected_value": ratio(sum(net, ZERO), len(net)),
        "max_drawdown": max_dd,
        "max_consecutive_wins": max_w if net else None,
        "max_consecutive_losses": max_l if net else None,
        "recovery_factor": ratio(observed_net, max_dd) if observed_net is not None else None,
        "sharpe_ratio": None,
        "sortino_ratio": None,
        "calmar_ratio": None,
        "cashflow_adjusted_return": None,
        "consistency": ratio(Decimal(sum(p["net"] > 0 for p in curve)) * 100, len(curve))
        if observed_net is not None
        else None,
        "pnl_volatility": (
            sum(((p["net"] - observed_net / len(curve)) ** 2 for p in curve), ZERO) / (len(curve) - 1)
        ).sqrt()
        if observed_net is not None and len(curve) > 1
        else None,
        "asset_concentration": concentration,
        "account_value": account_value,
        "winning_holding_ms": avg_win_hold,
        "losing_holding_ms": avg_loss_hold,
    }
    behaviors = []

    def evidence(key, title, text, values, kind="Observed"):
        behaviors.append({"id": key, "title": title, "text": text, "evidence": values, "kind": kind})

    if asset_rows and volume:
        top = asset_rows[0]
        evidence(
            "concentration",
            "Where conviction concentrates",
            f"{top['coin']} accounts for {top['share']:.1f}% of observed perpetual notional volume.",
            {"asset": top["coin"], "share_pct": top["share"]},
        )
    if holding is not None:
        evidence(
            "holding",
            "Time in the market",
            f"Median complete-trade holding time is {holding / 60000:.1f} minutes.",
            {"median_ms": holding, "sample": len(eligible)},
        )
    if avg_win_hold is not None and avg_loss_hold is not None:
        evidence(
            "asymmetry",
            "Winning vs losing patience",
            "Compare holding duration before interpreting potential loss aversion; strategy and market conditions also matter.",
            {"win_ms": avg_win_hold, "loss_ms": avg_loss_hold},
            "Possible interpretation",
        )
    additions = sum(t.losing_additions for t in selected)
    evidence(
        "averaging",
        "Adding while underwater",
        f"{additions} observed additions occurred at a worse mark than reconstructed average cost.",
        {"events": additions, "trade_ids": [t.id for t in selected if t.losing_additions][:10]},
    )
    after_loss = []
    sequential = sorted(eligible, key=lambda t: t.entry_time or 0)
    for before, after in zip(sequential, sequential[1:]):
        if (
            before.exit_time is not None
            and after.entry_time is not None
            and (before.net_pnl or ZERO) < 0
            and before.exit_time <= after.entry_time
            and before.entry_price
            and after.entry_price
        ):
            a, b = before.max_size * before.entry_price, after.max_size * after.entry_price
            if a and b > a * Decimal("1.5"):
                after_loss.append({"before": before.id, "after": after.id, "multiple": b / a})
    evidence(
        "post_loss",
        "Position size after a loss",
        f"{len(after_loss)} subsequent complete trades exceeded 1.5× previous losing-trade peak entry notional. This does not establish revenge trading.",
        {"pairs": after_loss[:10], "sample": len(sequential)},
        "Possible interpretation",
    )
    liquidations = sum(bool(f.liquidation) for f in perps)
    evidence(
        "liquidations",
        "Liquidation evidence",
        f"{liquidations} fills contain explicit liquidation metadata. Absence is not proof of no liquidations outside coverage.",
        {"fills": liquidations},
    )
    orders = [o for o in snapshot.get("historicalOrders", []) if start <= o.get("order", {}).get("timestamp", 0) <= end]
    triggers = [o for o in orders if o.get("order", {}).get("isTrigger")]
    evidence(
        "orders",
        "Trigger order usage",
        f"{len(triggers)} observed trigger orders in {len(orders)} historical orders; losing exits are not assumed to be stop losses.",
        {"trigger_orders": len(triggers), "orders": len(orders)},
    )
    if gross > 0:
        evidence(
            "costs",
            "The cost of execution",
            f"USDC trading fees equal {fees / gross * 100:.1f}% of observed gross realized PnL.",
            {"fees": fees, "gross_pnl": gross, "ratio_pct": fees / gross * 100},
        )
    scores = []
    score_specs = [
        ("Profitability", "100 × wins / complete closed trades", metrics["win_rate"], len(net) >= 20, ["win_rate"]),
        (
            "Diversification",
            "100 × (1 − volume HHI)",
            (1 - concentration) * 100 if concentration is not None else None,
            len(perps) >= 100,
            ["asset_concentration"],
        ),
        (
            "Consistency",
            "100 × positive active PnL days / observed active days",
            metrics["consistency"],
            len(curve) >= 30,
            ["consistency"],
        ),
        ("Risk Management", "Withheld: verified historical capital and risk budgets required", None, False, []),
        ("Capital Efficiency", "Withheld: cash-flow-adjusted capital series required", None, False, []),
        ("Trading Discipline", "Withheld: trading rules and intent are unobservable", None, False, []),
        ("Risk-adjusted Performance", "Withheld: validated return series required", None, False, []),
    ]
    for name, formula, value, enough, inputs in score_specs:
        scores.append(
            {
                "name": name,
                "value": value if enough else None,
                "formula": formula,
                "weight": 1,
                "minimum_data": "20 complete closed trades"
                if name == "Profitability"
                else "100 perpetual fills"
                if name == "Diversification"
                else "30 active PnL days"
                if name == "Consistency"
                else "Unavailable required inputs",
                "metrics": inputs,
                "confidence": "Limited to observed sample" if enough else "Insufficient evidence",
            }
        )
    if not net:
        warnings.append("No eligible complete closed trades in selected period; trade-level ratios are N/A.")
    warnings.extend(
        [
            "Official history is bounded; All Available does not mean lifetime history.",
            "Spot fills and non-USDC fees are shown separately, excluded from perpetual PnL.",
            "Equity includes cash flows. Return ratios are withheld; drawdown is observed realized-PnL drawdown in USD, not account drawdown.",
            "Current balances, positions, and leverage are live snapshots and do not change with historical filters.",
            "Trend following, mean reversion, FOMO, and intent cannot be established from fills alone.",
        ]
    )
    return {
        "wallet": snapshot["wallet"],
        "updated": snapshot["updated"],
        "period": {"start": start, "end": end},
        "coverage": {
            "first_fill": min((f.time for f in window_fills), default=None),
            "last_fill": max((f.time for f in window_fills), default=None),
            "collected_fills": len(parsed),
            "selected_fills": len(window_fills),
            "eligible_trades": len(eligible),
            "incomplete_trades": sum(not t.complete for t in selected),
            "invalid_fills": invalid,
            "source": "Hyperliquid Mainnet /info",
            "confidence": "Bounded observational sample",
            "endpoint_status": snapshot["endpoint_status"],
        },
        "metrics": metrics,
        "styles": styles,
        "scores": scores,
        "behaviors": behaviors,
        "warnings": list(dict.fromkeys(warnings)),
        "trades": [t.model_dump(mode="json") | {"eligible": t in eligible} for t in selected],
        "fills": [f.model_dump(mode="json") for f in window_fills],
        "positions": positions,
        "equity": equity,
        "daily": curve,
        "pnl_series": pnl_series,
        "assets": asset_rows,
        "activity": hours,
        "streaks": streaks,
        "spot": snapshot.get("spotClearinghouseState", {}),
        "orders": orders,
        "ledger": [r for r in snapshot.get("userNonFundingLedgerUpdates", []) if start <= r["time"] <= end],
    }
