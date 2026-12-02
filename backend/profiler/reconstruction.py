"""Position lifecycle reconstruction, partitioned by exact market (including DEX).

Exchange closedPnl is authoritative gross realized PnL, not net of fees.
A flip is split into closing/opening legs; its fee is allocated by leg size.
Funding is signed cash received and allocated once only when unambiguous.
"""

from decimal import Decimal

from .models import ZERO, Fill, Trade


def reconstruct(
    fills: list[Fill], funding: list[dict], funding_complete: bool = True, gaps: list[list[int]] | None = None
) -> tuple[list[Trade], list[str]]:
    active: dict[str, Trade] = {}
    basis: dict[str, Decimal] = {}
    trades: list[Trade] = []
    notes: list[str] = []
    for fill in sorted((f for f in fills if f.perpetual), key=lambda f: f.time):
        coin, start = fill.coin, fill.startPosition
        current = active.get(coin)
        expected = (current.remaining_size * (1 if current.direction == "Long" else -1)) if current else ZERO
        if current and expected != start:
            current.complete = False
            current.reasons.append("Position discontinuity: missing fills or position transfer")
            current.status = "Discontinuous"
            active.pop(coin)
            current = None
        if current is None and start:
            current = Trade(
                id=f"{coin}:{fill.tid}:boundary",
                coin=coin,
                dex=coin.split(":")[0] if ":" in coin else "Hyperliquid",
                direction="Long" if start > 0 else "Short",
                entry_time=None,
                observed_start=fill.time,
                max_size=abs(start),
                remaining_size=abs(start),
                complete=False,
                reasons=["Position already open at first observed fill"],
            )
            trades.append(current)
            active[coin] = current
            basis[coin] = ZERO
        delta = fill.sz * (1 if fill.side == "B" else -1)
        closing = min(abs(start), abs(delta)) if start * delta < 0 else ZERO
        opening = fill.sz - closing
        if closing and current:
            previous_exit = current.exit_size
            current.exit_size += closing
            current.exit_price = ((current.exit_price or ZERO) * previous_exit + fill.px * closing) / current.exit_size
            current.gross_pnl += fill.closedPnl
            current.fees += fill.fee * closing / fill.sz
            current.remaining_size -= closing
            current.fill_ids.append(fill.tid)
            current.liquidations += int(bool(fill.liquidation))
            if fill.feeToken != "USDC" and fill.fee:
                current.complete = False
                current.reasons.append("Fee currency is not USDC; net PnL unavailable")
            if current.complete:
                calculated = (fill.px - basis[coin]) * closing * (1 if current.direction == "Long" else -1)
                if abs(calculated - fill.closedPnl) > max(Decimal("0.02"), abs(fill.closedPnl) * Decimal("0.0001")):
                    current.complete = False
                    current.reasons.append("Independent cost-basis PnL reconciliation failed")
            if current.remaining_size == 0:
                current.status = "Closed"
                current.exit_time = fill.time
                active.pop(coin)
                current = None
            else:
                current.partial_exits += 1
        if opening:
            if current is None:
                current = Trade(
                    id=f"{coin}:{fill.tid}:open",
                    coin=coin,
                    dex=coin.split(":")[0] if ":" in coin else "Hyperliquid",
                    direction="Long" if delta > 0 else "Short",
                    entry_time=fill.time,
                    observed_start=fill.time,
                )
                trades.append(current)
                active[coin] = current
                basis[coin] = ZERO
            else:
                current.additions += 1
                if (
                    current.complete
                    and basis[coin]
                    and (fill.px - basis[coin]) * (1 if current.direction == "Long" else -1) < 0
                ):
                    current.losing_additions += 1
            basis[coin] = (basis[coin] * current.remaining_size + fill.px * opening) / (
                current.remaining_size + opening
            )
            current.entry_price = ((current.entry_price or ZERO) * current.entry_size + fill.px * opening) / (
                current.entry_size + opening
            )
            current.entry_size += opening
            current.remaining_size += opening
            current.max_size = max(current.max_size, current.remaining_size)
            current.fees += fill.fee * opening / fill.sz
            current.fill_ids.append(fill.tid)
            if fill.feeToken != "USDC" and fill.fee:
                current.complete = False
                current.reasons.append("Fee currency is not USDC; net PnL unavailable")
        if not closing and fill.closedPnl:
            if current:
                current.complete = False
                current.gross_pnl += fill.closedPnl
                current.reasons.append("Unexpected closedPnl on opening fill")
    for item in funding:
        delta = item.get("delta", {})
        coin, timestamp = delta.get("coin"), item.get("time", 0)
        if (delta.get("nSamples") or 1) > 1:
            for trade in trades:
                if trade.coin == coin:
                    trade.complete = False
                    trade.reasons.append("Aggregated funding cannot be allocated to individual lifecycles")
            notes.append("Aggregated funding retained in wallet totals only; lifecycle funding is uncertain.")
            continue
        candidates = [
            t
            for t in trades
            if t.coin == coin and t.observed_start <= timestamp <= (t.exit_time if t.exit_time is not None else 2**63)
        ]
        if len(candidates) == 1:
            candidates[0].funding += Decimal(str(delta.get("usdc", "0")))
        elif candidates:
            for trade in candidates:
                trade.complete = False
                trade.reasons.append("Funding at a lifecycle boundary cannot be uniquely attributed")
            notes.append("Ambiguous funding was excluded from lifecycle attribution, retained in wallet totals.")
    for trade in trades:
        if any(
            trade.observed_start <= left and (trade.exit_time is None or trade.exit_time >= right)
            for left, right in (gaps or [])
        ):
            trade.complete = False
            trade.reasons.append("Lifecycle crosses a known collection gap")
        if not funding_complete:
            trade.complete = False
            trade.reasons.append("Funding history incomplete")
        if trade.entry_time is not None and trade.exit_time is not None:
            trade.duration_ms = trade.exit_time - trade.entry_time
        if trade.entry_time is None:
            trade.entry_price = None
        trade.reasons = list(dict.fromkeys(trade.reasons))
        trade.net_pnl = trade.gross_pnl - trade.fees + trade.funding if trade.complete else None
    return trades, list(dict.fromkeys(notes))
