"use client";
import {useState} from "react";
import Chart,{axis} from "./Chart";
import {DataChart} from "./DataCharts";
import {Panel,Pill,Empty,Facts,Metric} from "./Panels";
import {aggregate,compact,date,money,number} from "../lib/format";
import type {Analysis,Value} from "../lib/types";
export function Holdings({ data }: { data: Analysis }) {
  return (
    <>
      <Panel
        title="Current perpetual positions"
        meta="Live snapshot · not historical"
      >
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                {[
                  "Market / DEX",
                  "Size",
                  "Entry",
                  "Value",
                  "Unrealized PnL",
                  "Leverage now",
                  "Liquidation price",
                ].map((v) => (
                  <th key={v}>{v}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {data.positions.map((p, i) => (
                <tr key={i}>
                  <td>
                    {String(p.coin)}
                    <small>{String(p.dex)}</small>
                  </td>
                  <td>{number(p.szi as Value, 6)}</td>
                  <td>{money(p.entryPx as Value)}</td>
                  <td>{money(p.positionValue as Value)}</td>
                  <td>{money(p.unrealizedPnl as Value)}</td>
                  <td>
                    {String((p.leverage as { value: number })?.value ?? "N/A")}×
                  </td>
                  <td>{money(p.liquidationPx as Value)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {!data.positions.length && (
          <Empty text="No current positions returned for queried DEXs." />
        )}
      </Panel>
      <Panel
        title="Spot balances"
        meta="Excluded from perpetual trade analytics"
      >
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Asset</th>
                <th>Total units</th>
                <th>Held units</th>
              </tr>
            </thead>
            <tbody>
              {data.spot.balances?.map((p, i) => (
                <tr key={i}>
                  <td>{String(p.coin)}</td>
                  <td>{number(p.total as Value, 6)}</td>
                  <td>{number(p.hold as Value, 6)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Panel>
      <Panel
        title="Historical orders & capital movements"
        meta="Observed API records"
      >
        <details>
          <summary>Historical orders ({data.orders.length})</summary>
          <pre>{JSON.stringify(data.orders.slice(0, 100), null, 2)}</pre>
        </details>
        <details>
          <summary>Non-funding ledger ({data.ledger.length})</summary>
          <pre>{JSON.stringify(data.ledger.slice(0, 100), null, 2)}</pre>
        </details>
        <p className="muted">
          Preview limited to 100 records each. Full observed records are
          included in JSON export. Deposits and transfers are never counted as
          trading PnL.
        </p>
      </Panel>
    </>
  );
}
export function Performance({ data }: { data: Analysis }) {
  const [group, setGroup] = useState("Daily");
  const points = aggregate(data.daily, group);
  const m = data.metrics;
  return (
    <>
      <div className="metric-grid">
        <Metric
          label="Expected value / trade"
          value={money(m.expected_value)}
          note="Eligible complete lifecycles"
        />
        <Metric
          label="Payoff ratio"
          value={number(m.payoff_ratio)}
          note="Average win / absolute average loss"
        />
        <Metric
          label="Recovery factor"
          value={number(m.recovery_factor)}
          note="Observed net / realized-PnL drawdown"
        />
        <Metric
          label="PnL volatility"
          value={money(m.pnl_volatility)}
          note="Sample σ across active PnL days"
        />
      </div>
      <Panel
        title="Account equity"
        meta="USD · includes cash flows · portfolio sampling"
      >
        <DataChart
          labels={data.equity.map((e) => date(e.time))}
          values={data.equity.map((e) => e.value)}
          name="Account equity USD"
        />
      </Panel>
      <div className="two-col">
        <Panel title="Realized-PnL drawdown" meta="USD · not account drawdown">
          <DataChart
            labels={data.daily.map((d) => d.date)}
            values={data.daily.map((d) => d.drawdown)}
          />
        </Panel>
        <Panel title="Period PnL" meta="USD · selected observations">
          <div className="segmented">
            {["Daily", "Weekly", "Monthly"].map((s) => (
              <button
                key={s}
                className={group === s ? "active" : ""}
                onClick={() => setGroup(s)}
              >
                {s}
              </button>
            ))}
          </div>
          <DataChart
            labels={points.map((p) => p.date)}
            values={points.map((p) => p.net)}
            kind="bar"
          />
        </Panel>
      </div>
      <div className="two-col">
        <Panel
          title="Trade outcome distribution"
          meta="Net PnL · complete closed trades"
        >
          <DataChart
            labels={data.streaks.map((s) => s.id)}
            values={data.streaks.map((s) => s.net)}
            kind="bar"
          />
        </Panel>
        <Panel
          title="Holding time distribution"
          meta="Minutes · eligible lifecycles"
        >
          <DataChart
            labels={data.trades.filter((t) => t.eligible).map((t) => t.coin)}
            values={data.trades
              .filter((t) => t.eligible)
              .map((t) => Number(t.duration_ms) / 60000)}
            kind="bar"
            name="Minutes"
          />
        </Panel>
      </div>
      <Panel
        title="Monthly performance calendar"
        meta="Daily observed PnL · UTC"
      >
        <div className="calendar">
          {data.daily.slice(-93).map((d) => (
            <div
              key={d.date}
              title={`${d.date}: ${money(d.net)}`}
              className={
                d.net === null
                  ? "neutral"
                  : Number(d.net) >= 0
                    ? "gain"
                    : "loss"
              }
            >
              <small>{d.date.slice(5)}</small>
              <span>{d.net === null ? "N/A" : compact(d.net)}</span>
            </div>
          ))}
        </div>
        {!data.daily.length && <Empty />}
      </Panel>
      <Panel title="Return metrics" meta="Deliberately withheld">
        <p className="muted">
          Sharpe, Sortino, Calmar and percentage returns: <strong>N/A</strong>.
          A verified cash-flow-adjusted capital series is not available. Equity
          changes are not investment returns.
        </p>
      </Panel>
    </>
  );
}
export function Risk({ data }: { data: Analysis }) {
  return (
    <>
      <div className="metric-grid">
        <Metric
          label="Realized-PnL drawdown"
          value={money(data.metrics.max_drawdown)}
          note="Observed daily series · USD"
        />
        <Metric
          label="Largest eligible loss"
          value={money(data.metrics.worst_trade)}
          note="Complete closed lifecycle"
        />
        <Metric
          label="Longest loss streak"
          value={number(data.metrics.max_consecutive_losses, 0)}
          note="Eligible closed trades"
        />
        <Metric
          label="Volume concentration"
          value={number(data.metrics.asset_concentration, 3)}
          note="Herfindahl index · 0 to 1"
        />
      </div>
      <div className="two-col">
        <Panel title="Execution & funding" meta="USD · signed funding received">
          <DataChart
            labels={["Trading fees", "Funding received"]}
            values={[data.metrics.trading_fees, data.metrics.funding]}
            kind="bar"
          />
        </Panel>
        <Panel title="Win / loss sequence" meta="Eligible closed lifecycles">
          <div className="streaks">
            {data.streaks.map((s) => (
              <span
                key={s.id}
                title={`${s.outcome}: ${money(s.net)}`}
                className={
                  s.outcome === "Win"
                    ? "gain"
                    : s.outcome === "Loss"
                      ? "loss"
                      : "neutral"
                }
              >
                {s.outcome[0]}
              </span>
            ))}
          </div>
          {!data.streaks.length && <Empty />}
        </Panel>
      </div>
      <Facts
        facts={data.behaviors.filter((f) =>
          [
            "liquidations",
            "averaging",
            "post_loss",
            "costs",
            "orders",
          ].includes(f.id),
        )}
      />
    </>
  );
}
export function Behavior({ data }: { data: Analysis }) {
  return (
    <>
      <Panel
        title="An observed style, not a personality"
        meta="Transparent heuristic classification"
      >
        <div className="tags">
          {data.styles.length ? (
            data.styles.map((s) => <Pill key={s}>{s}</Pill>)
          ) : (
            <span className="muted">
              Insufficient complete trades for holding-style classification.
            </span>
          )}
        </div>
        <p className="muted">
          Holding style requires 5 complete trades; concentration requires 20
          perpetual fills. Trend following and mean reversion require
          market-context evidence not available here.
        </p>
      </Panel>
      <div className="two-col">
        <Panel title="Trading activity" meta="Fill count · UTC">
          <Chart
            label="Trading activity heatmap"
            option={{
              tooltip: { position: "top", renderMode: "richText" },
              grid: { left: 55, right: 25, top: 20, bottom: 55 },
              xAxis: axis(
                "category",
                Array.from({ length: 24 }, (_, i) => `${i}h`),
              ),
              yAxis: axis("category", [
                "Mon",
                "Tue",
                "Wed",
                "Thu",
                "Fri",
                "Sat",
                "Sun",
              ]),
              visualMap: {
                min: 0,
                max: Math.max(1, ...data.activity.flat()),
                show: false,
                inRange: { color: ["#14252c", "#266858", "#5ce0bc"] },
              },
              series: [
                {
                  type: "heatmap",
                  data: data.activity.flatMap((row, y) =>
                    row.map((v, x) => [x, y, v]),
                  ),
                },
              ],
            }}
          />
        </Panel>
        <Panel
          title="Position size distribution"
          meta="Peak units × average entry price · USD"
        >
          <DataChart
            labels={data.trades.filter((t) => t.eligible).map((t) => t.coin)}
            values={data.trades
              .filter((t) => t.eligible)
              .map((t) => Number(t.max_size) * Number(t.entry_price))}
            kind="bar"
          />
        </Panel>
      </div>
      <Facts facts={data.behaviors} />
      <Panel title="Behavior timeline" meta="Latest observed lifecycle events">
        <div className="timeline">
          {data.trades
            .slice(-12)
            .reverse()
            .map((t) => (
              <div key={t.id}>
                <time>{date(t.observed_start)}</time>
                <span>
                  {t.direction} · {t.coin}
                </span>
                <small>
                  {t.status} · {t.complete ? "Complete" : "Incomplete"} ·{" "}
                  {money(t.net_pnl)}
                </small>
              </div>
            ))}
        </div>
        {!data.trades.length && <Empty />}
      </Panel>
    </>
  );
}
export function Assets({ data }: { data: Analysis }) {
  return (
    <>
      <div className="two-col">
        <Panel
          title="Notional volume allocation"
          meta="Perpetual fills · not capital allocation"
        >
          {data.assets.length ? (
            <Chart
              label="Asset volume allocation"
              option={{
                tooltip: { trigger: "item", renderMode: "richText" },
                legend: { bottom: 0, textStyle: { color: "#b5c5c7" } },
                series: [
                  {
                    type: "pie",
                    radius: ["42%", "68%"],
                    center: ["50%", "44%"],
                    label: { show: false },
                    data: data.assets
                      .filter((a) => Number(a.volume) > 0)
                      .map((a) => ({ name: a.coin, value: Number(a.volume) })),
                  },
                ],
              }}
            />
          ) : (
            <Empty />
          )}
        </Panel>
        <Panel title="Asset performance ranking" meta="Observed net PnL · USD">
          <DataChart
            labels={data.assets.map((a) => a.coin)}
            values={data.assets.map((a) => a.net)}
            kind="bar"
          />
        </Panel>
      </div>
      <Panel title="Market breakdown" meta="DEX names remain distinct">
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                {[
                  "Market",
                  "Volume",
                  "Share",
                  "Fills",
                  "Fees",
                  "Funding",
                  "Net PnL",
                ].map((x) => (
                  <th key={x}>{x}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {data.assets.map((a) => (
                <tr key={a.coin}>
                  <td>{a.coin}</td>
                  <td>{money(a.volume)}</td>
                  <td>{number(a.share)}%</td>
                  <td>{a.fills}</td>
                  <td>{money(a.fees)}</td>
                  <td>{money(a.funding)}</td>
                  <td>{money(a.net)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Panel>
    </>
  );
}
export function Methodology({ data }: { data: Analysis }) {
  return (
    <>
      <Panel title="Every number has a denominator" meta="Methodology v1.0">
        <div className="prose">
          <h3>Two different populations</h3>
          <p>
            Wallet PnL sums selected perpetual fills: gross closedPnl −
            inclusive fee + signed funding received. Win rate and trade ratios
            use only complete closed position lifecycles whose entry and exit
            both fall within the selected range. They will not necessarily
            reconcile with selected-fill totals.
          </p>
          <h3>Reconstruction</h3>
          <p>
            Positions are partitioned by exact coin and DEX. Partial exits stay
            in the same lifecycle. A flip closes one lifecycle and opens
            another, allocating fees in proportion to quantity. Nonzero initial
            startPosition, discontinuities, ambiguous funding or failed
            cost-basis reconciliation make a lifecycle incomplete.
          </p>
          <h3>Uncertainty is part of the result</h3>
          <p>
            Official history is bounded to recent fills. Aggregated historical
            funding cannot always be assigned to positions. Unknown ratios are
            N/A, including zero-denominator profit factor. Current leverage is
            never projected backward. A losing exit is not evidence of a
            stop-loss order.
          </p>
          <h3>Risk and return</h3>
          <p>
            Drawdown is the maximum peak-to-trough fall in observed daily
            realized net PnL in USD, starting at zero. It is not account
            percentage drawdown. PnL volatility is the sample standard deviation
            of active-day observed PnL. No cash-flow-adjusted percentage returns
            are claimed.
          </p>
        </div>
      </Panel>
      <Panel
        title="Heuristic scoring model"
        meta="Not a prediction or objective skill rating"
      >
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Dimension</th>
                <th>Score</th>
                <th>Formula</th>
                <th>Minimum evidence</th>
                <th>Weight</th>
              </tr>
            </thead>
            <tbody>
              {data.scores.map((s) => (
                <tr key={s.name}>
                  <td>{s.name}</td>
                  <td>{number(s.value, 0)}</td>
                  <td className="wrap">{s.formula}</td>
                  <td className="wrap">{s.minimum_data}</td>
                  <td>{s.weight}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="muted">
          No composite score is produced when dimensions are unavailable. Higher
          diversification is not automatically better for every strategy.
        </p>
      </Panel>
      <Panel title="Coverage & collection health">
        <pre>{JSON.stringify(data.coverage, null, 2)}</pre>
      </Panel>
    </>
  );
}
