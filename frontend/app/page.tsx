"use client";
import { useState } from "react";
import {
  Activity,
  ArrowUpRight,
  BarChart3,
  Check,
  ChevronRight,
  Copy,
  Download,
  FileText,
  GitBranch,
  Layers,
  Menu,
  RefreshCw,
  Search,
  ShieldCheck,
  Sparkles,
  Wallet,
  X,
} from "lucide-react";
import {Pill,Empty,Panel,Metric,Facts} from "../components/Panels";
import {DataChart,Radar} from "../components/DataCharts";
import {TradeHistory} from "../components/TradeHistory";
import {Holdings,Performance,Risk,Behavior,Assets,Methodology} from "../components/ResearchViews";
import Chart from "../components/Chart";
import {
  compact,
  date,
  duration,
  money,
  number,
  validWallet,
} from "../lib/format";
import type { Analysis, Insights } from "../lib/types";
const repo = "https://github.com/gnsehfvlr/Hyperliquid-Trader-Profiler";
const example = "0xf5d81a135f756ca16544e53c20fc20643ec3ad53";
const tabs = [
  "Overview",
  "Performance",
  "Trade History",
  "Positions",
  "Risk Analysis",
  "Behavior Analysis",
  "Asset Analysis",
  "AI Insights",
  "Reports",
  "Methodology",
  "Compare",
];
function Logo() {
  return (
    <span className="brand">
      <svg viewBox="0 0 40 40" width="34" height="34" aria-hidden="true">
        <path
          d="M4 29V11h7v18m5 0V5h7v30m5-6V11h7v18"
          fill="none"
          stroke="currentColor"
          strokeWidth="4"
        />
      </svg>
      <span>
        HYPERLIQUID<span className="brand-sub">TRADER PROFILER</span>
      </span>
    </span>
  );
}
export default function Home() {
  const [wallet, setWallet] = useState("");
  const [data, setData] = useState<Analysis | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [tab, setTab] = useState("Overview");
  const [range, setRange] = useState("All Available");
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const [copied, setCopied] = useState(false);
  const [menu, setMenu] = useState(false);
  const [insights, setInsights] = useState<Insights | null>(null);
  const [insightLoading, setInsightLoading] = useState(false);
  const [compareWallet, setCompareWallet] = useState("");
  const [comparison, setComparison] = useState<Analysis | null>(null);
  const [comparing, setComparing] = useState(false);
  function bounds(r = range) {
    const end = Date.now();
    const days: Record<string, number> = {
      "24H": 1,
      "7D": 7,
      "30D": 30,
      "90D": 90,
    };
    if (r === "Custom")
      return {
        start: from ? new Date(from + "T00:00:00Z").getTime() : 0,
        end: to
          ? Math.min(new Date(to + "T23:59:59.999Z").getTime(), end)
          : end,
      };
    return { start: days[r] ? end - days[r] * 86400000 : 0, end };
  }
  async function load(address = wallet, r = range, refresh = false) {
    if (!validWallet(address)) {
      setError(
        "Enter a valid wallet: 0x followed by 40 hexadecimal characters.",
      );
      return;
    }
    setLoading(true);
    setError("");
    setInsights(null);
    setComparison(null);
    try {
      const response = await fetch("/api/analyze", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ wallet: address, ...bounds(r), refresh }),
      });
      const payload = await response.json();
      if (!response.ok)
        throw new Error(
          typeof payload.detail === "string"
            ? payload.detail
            : "The request could not be analyzed. Check the address and date range.",
        );
      setData(payload);
      setWallet(address);
      setRange(r);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Network error. Please retry.");
    } finally {
      setLoading(false);
    }
  }
  function exportUrl(format: string) {
    return `/api/report/${data?.wallet}?format=${format}&start=${data?.period.start ?? 0}&end=${data?.period.end ?? Date.now()}`;
  }
  async function ai() {
    if (!data) return;
    setInsightLoading(true);
    setError("");
    try {
      const r = await fetch("/api/insights", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ wallet: data.wallet, ...data.period }),
      });
      if (!r.ok) throw new Error("Insights are unavailable. Please retry.");
      setInsights(await r.json());
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setInsightLoading(false);
    }
  }
  async function compare() {
    if (!data || !validWallet(compareWallet)) {
      setError("Enter a valid comparison wallet.");
      return;
    }
    setComparing(true);
    setError("");
    try {
      const r = await fetch("/api/analyze", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ wallet: compareWallet, ...data.period }),
      });
      if (!r.ok) throw new Error("Comparison collection failed. Please retry.");
      setComparison(await r.json());
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setComparing(false);
    }
  }
  const m = data?.metrics;
  return (
    <>
      <a className="skip-link" href="#content">
        Skip to content
      </a>
      <header className="topbar">
        <button
          className="logo-button"
          onClick={() => {
            setData(null);
            setError("");
          }}
          aria-label="Home"
        >
          <Logo />
        </button>
        <div className="top-links">
          <span className="network">
            <span /> MAINNET DATA
          </span>
          <a href={repo} target="_blank" rel="noreferrer">
            <GitBranch size={18} />
            <span>Open source</span>
          </a>
          {data && (
            <button
              className="mobile-menu"
              aria-label="Toggle navigation"
              onClick={() => setMenu(!menu)}
            >
              <Menu />
            </button>
          )}
        </div>
      </header>
      {!data && !loading ? (
        <main id="content" className="landing">
          <div className="hero">
            <div className="hero-copy">
              <div className="eyebrow">
                <span /> THE EDGE IS IN THE BEHAVIOR
              </div>
              <h1>
                Understand the trader.
                <br />
                <em>Beyond the trades.</em>
              </h1>
              <p className="hero-description">
                Performance tells you what happened.
                <br />
                Behavior helps you understand why.
              </p>
              <p className="hero-secondary">
                Explore the performance, risk, and trading habits behind any
                Hyperliquid wallet. Real execution data. Transparent
                methodology.
              </p>
              <form
                className="wallet-form"
                onSubmit={(e) => {
                  e.preventDefault();
                  void load();
                }}
              >
                <label htmlFor="wallet">START WITH A WALLET</label>
                <div className="wallet-input">
                  <Wallet size={20} />
                  <input
                    id="wallet"
                    value={wallet}
                    onChange={(e) => setWallet(e.target.value.trim())}
                    placeholder="0x… wallet address"
                    spellCheck={false}
                    autoComplete="off"
                    required
                  />
                  <button type="submit">
                    Analyze wallet <Search size={17} />
                  </button>
                </div>
              </form>
              <button className="example" onClick={() => void load(example)}>
                Explore a public leaderboard wallet <ChevronRight size={15} />
              </button>
              <div className="hero-trust">
                <span>
                  <ShieldCheck size={16} /> Read-only analytics
                </span>
                <span>No wallet connection</span>
                <span>No API key needed</span>
              </div>
            </div>
            <div
              className="hero-art"
              aria-label="Analytics pipeline illustration, not sample trading data"
            >
              <div className="orbital">
                <div className="orbit o1" />
                <div className="orbit o2" />
                <div className="orbit o3" />
                <div className="orbit-core">
                  <Logo />
                  <span>INTELLIGENCE ENGINE</span>
                </div>
                <div className="orbit-label l1">
                  <Activity size={17} /> EXECUTION
                </div>
                <div className="orbit-label l2">
                  <ShieldCheck size={17} /> RISK
                </div>
                <div className="orbit-label l3">
                  <Layers size={17} /> BEHAVIOR
                </div>
              </div>
              <div className="art-footer">
                <span>PUBLIC DATA</span>
                <span>VERIFIABLE EVIDENCE</span>
              </div>
            </div>
          </div>
          <section className="landing-features">
            <article>
              <BarChart3 />
              <span>01 / PERFORMANCE</span>
              <h2>Every fill. In context.</h2>
              <p>
                Reconstruct position lifecycles, distinguish cash flows, and see
                what the available history actually supports.
              </p>
            </article>
            <article>
              <Activity />
              <span>02 / BEHAVIOR</span>
              <h2>Patterns, with proof.</h2>
              <p>
                Discover concentration, holding asymmetry, and sizing after
                losses. Inspect the evidence behind every observation.
              </p>
            </article>
            <article>
              <FileText />
              <span>03 / RESEARCH</span>
              <h2>Built to be questioned.</h2>
              <p>
                Explore formulas, inspect raw fills, compare wallets, and export
                a report you can independently verify.
              </p>
            </article>
          </section>
          <div className="landing-bottom">
            <p>
              Paste an address. Inspect the evidence. Take your research
              further.
            </p>
            <small>
              Source: Hyperliquid Mainnet. Recent-fill limits apply. This is
              research tooling, not investment advice.
            </small>
          </div>
        </main>
      ) : (
        <div className="workspace">
          {data && (
            <aside className={menu ? "sidebar open" : "sidebar"}>
              <div className="sidebar-title">WORKSPACE</div>
              <nav aria-label="Dashboard">
                {tabs.map((t, i) => (
                  <button
                    key={t}
                    className={tab === t ? "selected" : ""}
                    onClick={() => {
                      setTab(t);
                      setMenu(false);
                    }}
                  >
                    {i === 0 ? (
                      <Layers size={17} />
                    ) : i === 7 ? (
                      <Sparkles size={17} />
                    ) : i === 8 ? (
                      <FileText size={17} />
                    ) : i === 4 ? (
                      <ShieldCheck size={17} />
                    ) : (
                      <BarChart3 size={17} />
                    )}
                    <span>{t}</span>
                    {tab === t && <span className="nav-mark" />}
                  </button>
                ))}
              </nav>
              <div className="sidebar-footer">
                <ShieldCheck size={21} />
                <strong>Evidence first.</strong>
                <p>
                  Public data. Explicit limits.
                  <br />
                  No trading permissions.
                </p>
                <a href={`${repo}/blob/main/docs/methodology.md`}>
                  Read the methodology <ArrowUpRight size={14} />
                </a>
              </div>
            </aside>
          )}
          <main id="content" className="dashboard">
            {loading ? (
              <div className="loading" role="status">
                <div className="loader" />
                <h1>Reading the trader’s footprint</h1>
                <p>
                  Collecting Mainnet history, checking position lifecycles, and
                  calculating evidence-based metrics.
                </p>
                <div className="loading-steps">
                  <span>01 · Mainnet data</span>
                  <span>02 · Reconstruction</span>
                  <span>03 · Intelligence</span>
                </div>
                <small>
                  Large histories can take up to 3 minutes. No simulated results
                  are shown.
                </small>
                <div className="skeleton-grid">
                  {[1, 2, 3, 4].map((i) => (
                    <div key={i} />
                  ))}
                </div>
              </div>
            ) : (
              data && (
                <>
                  <div className="breadcrumbs">
                    Intelligence <ChevronRight size={13} /> Wallet research{" "}
                    <ChevronRight size={13} />
                    <span>{tab}</span>
                  </div>
                  <div className="dashboard-heading">
                    <div>
                      <div className="eyebrow">TRADER INTELLIGENCE</div>
                      <h1>
                        {tab === "Overview"
                          ? "The wallet. The whole picture."
                          : tab}
                      </h1>
                      <div className="wallet-id">
                        <code>{data.wallet}</code>
                        <button
                          aria-label="Copy wallet address"
                          onClick={async () => {
                            try {
                              await navigator.clipboard.writeText(data.wallet);
                              setCopied(true);
                              setTimeout(() => setCopied(false), 2000);
                            } catch {
                              setError(
                                "Clipboard unavailable. Select and copy the displayed address.",
                              );
                            }
                          }}
                        >
                          {copied ? <Check size={15} /> : <Copy size={15} />}
                        </button>
                        {data.styles.slice(0, 2).map((s) => (
                          <Pill key={s}>{s}</Pill>
                        ))}
                      </div>
                    </div>
                    <button
                      disabled={loading}
                      onClick={() => void load(data.wallet, range, true)}
                    >
                      <RefreshCw size={15} /> Refresh data
                    </button>
                  </div>
                  <div className="period-bar">
                    <div className="segmented" aria-label="Analysis period">
                      {[
                        "24H",
                        "7D",
                        "30D",
                        "90D",
                        "All Available",
                        "Custom",
                      ].map((r) => (
                        <button
                          key={r}
                          className={range === r ? "active" : ""}
                          onClick={() => {
                            if (r === "Custom") setRange(r);
                            else void load(data.wallet, r);
                          }}
                        >
                          {r}
                        </button>
                      ))}
                    </div>
                    <span className="updated">
                      Updated {date(data.updated)}
                    </span>
                  </div>
                  {range === "Custom" && (
                    <form
                      className="custom-range"
                      onSubmit={(e) => {
                        e.preventDefault();
                        void load(data.wallet, "Custom");
                      }}
                    >
                      <label>
                        From (UTC)
                        <input
                          type="date"
                          required
                          value={from}
                          onChange={(e) => setFrom(e.target.value)}
                        />
                      </label>
                      <label>
                        To (UTC)
                        <input
                          type="date"
                          required
                          value={to}
                          onChange={(e) => setTo(e.target.value)}
                        />
                      </label>
                      <button type="submit">Apply range</button>
                    </form>
                  )}
                  <div className="coverage-strip">
                    <ShieldCheck size={16} />
                    <span>
                      <strong>
                        {number(data.coverage.selected_fills, 0)} fills
                      </strong>{" "}
                      · {date(data.coverage.first_fill)} –{" "}
                      {date(data.coverage.last_fill)}
                    </span>
                    <Pill>
                      {data.coverage.incomplete_trades} incomplete lifecycles
                    </Pill>
                    <details>
                      <summary>Data limits</summary>
                      <ul>
                        {data.warnings.map((w) => (
                          <li key={w}>{w}</li>
                        ))}
                      </ul>
                    </details>
                  </div>
                  {data.metrics.total_fills === 0 && (
                    <div className="notice">
                      No trading history was returned for this range. This may
                      be an inactive, agent, or unfunded address. Account
                      snapshots can still be available.
                    </div>
                  )}
                  {tab === "Overview" && m && (
                    <>
                      <div className="metric-grid">
                        <Metric
                          label="Observed net PnL"
                          value={money(m.net_pnl)}
                          note="Selected perpetual fills + funding"
                          positive={
                            m.net_pnl === null
                              ? undefined
                              : Number(m.net_pnl) >= 0
                          }
                        />
                        <Metric
                          label="Win rate"
                          value={
                            m.win_rate === null
                              ? "N/A"
                              : number(m.win_rate, 1) + "%"
                          }
                          note={`${m.total_trades} complete closed lifecycles`}
                        />
                        <Metric
                          label="Profit factor"
                          value={number(m.profit_factor)}
                          note="Gross winning net / absolute losing net"
                        />
                        <Metric
                          label="Trading volume"
                          value={"$" + compact(m.volume)}
                          note={`${number(m.perp_fills, 0)} perpetual fills · USD notional`}
                        />
                      </div>
                      <div className="overview-grid">
                        <Panel
                          title="The performance footprint"
                          meta="Observed cumulative net PnL · USD"
                        >
                          <div className="chart-summary">
                            <strong className={Number(m.net_pnl)<0?"negative":"positive"}>{money(m.net_pnl)}</strong>
                            <span>Realized PnL − fees + signed funding</span>
                          </div>
                          <DataChart
                            labels={data.pnl_series.map((p) => date(p.time))}
                            values={data.pnl_series.map((p) => p.value)}
                          />
                        </Panel>
                        <Panel
                          title="Trader profile"
                          meta="Heuristic · evidence gated"
                        >
                          <Radar data={data} />
                          <div className="score-caption">
                            {data.scores
                              .filter((s) => s.value !== null)
                              .map((s) => (
                                <div key={s.name}>
                                  <span>{s.name}</span>
                                  <strong>
                                    {number(s.value, 0)}
                                    <small> / 100</small>
                                  </strong>
                                </div>
                              ))}
                          </div>
                        </Panel>
                      </div>
                      <div className="secondary-metrics">
                        <Metric
                          label="Base-DEX account value"
                          value={money(m.account_value)}
                          note="Current margin account snapshot"
                        />
                        <Metric
                          label="Unrealized PnL"
                          value={money(m.unrealized_pnl)}
                          note="Current queried DEX positions"
                        />
                        <Metric
                          label="Realized-PnL drawdown"
                          value={money(m.max_drawdown)}
                          note="Observed daily PnL · USD"
                        />
                        <Metric
                          label="Median holding time"
                          value={duration(m.median_holding_ms)}
                          note="Eligible closed lifecycles"
                        />
                      </div>
                      <div className="section-title">
                        <h2>What the behavior reveals</h2>
                        <button
                          className="text-button"
                          onClick={() => setTab("Behavior Analysis")}
                        >
                          Explore the evidence <ChevronRight size={15} />
                        </button>
                      </div>
                      <Facts facts={data.behaviors.slice(0, 3)} />
                      <div className="two-col">
                        <Panel
                          title="Long vs short"
                          meta="Eligible complete trades"
                        >
                          {Number(m.total_trades) ? (
                            <Chart
                              label="Long short distribution"
                              option={{
                                tooltip: {
                                  trigger: "item",
                                  renderMode: "richText",
                                },
                                legend: {
                                  bottom: 10,
                                  textStyle: { color: "#9aadb1" },
                                },
                                series: [
                                  {
                                    type: "pie",
                                    radius: ["45%", "70%"],
                                    label: { show: false },
                                    data: [
                                      {
                                        name: "Long",
                                        value: Number(m.long_trades),
                                      },
                                      {
                                        name: "Short",
                                        value: Number(m.short_trades),
                                      },
                                    ],
                                  },
                                ],
                              }}
                            />
                          ) : (
                            <Empty />
                          )}
                        </Panel>
                        <Panel
                          title="Top markets"
                          meta="Share of observed notional volume"
                        >
                          <div className="asset-bars">
                            {data.assets.slice(0, 6).map((a) => (
                              <div key={a.coin}>
                                <div>
                                  <strong>{a.coin}</strong>
                                  <span>{number(a.share, 1)}%</span>
                                </div>
                                <div className="bar-track">
                                  <span
                                    style={{
                                      width: `${Number(a.share) || 0}%`,
                                    }}
                                  />
                                </div>
                                <small>{money(a.volume)} volume</small>
                              </div>
                            ))}
                          </div>
                        </Panel>
                      </div>
                    </>
                  )}
                  {tab === "Performance" && <Performance data={data} />}
                  {tab === "Trade History" && (
                    <TradeHistory
                      key={`${data.period.start}:${data.period.end}`}
                      data={data}
                      exportUrl={exportUrl}
                    />
                  )}
                  {tab === "Positions" && <Holdings data={data} />}
                  {tab === "Risk Analysis" && <Risk data={data} />}
                  {tab === "Behavior Analysis" && <Behavior data={data} />}
                  {tab === "Asset Analysis" && <Assets data={data} />}
                  {tab === "Methodology" && <Methodology data={data} />}
                  {tab === "AI Insights" && (
                    <>
                      <Panel
                        title="Intelligence grounded in evidence"
                        meta={
                          insights?.mode || "Statistical fallback available"
                        }
                      >
                        <p className="muted">
                          Every finding references computed metrics or observed
                          trades. Optional AI prioritizes verified evidence; it
                          does not calculate PnL or invent trading intent.
                        </p>
                        <button
                          onClick={() => void ai()}
                          disabled={insightLoading}
                        >
                          <Sparkles size={17} />
                          {insightLoading
                            ? "Reviewing evidence…"
                            : "Generate intelligence brief"}
                        </button>
                        <p className="muted">
                          {insights?.notice ||
                            "Works without an API key. Configure a server-side OpenAI-compatible provider to enable AI prioritization."}
                        </p>
                      </Panel>
                      <Facts facts={insights?.findings || data.behaviors} />
                    </>
                  )}
                  {tab === "Reports" && (
                    <>
                      <Panel
                        title="Take the research with you"
                        meta="Generated from this wallet and selected period"
                      >
                        <p className="muted">
                          Coverage, metrics, behavioral evidence, scoring rules,
                          and limitations travel with every report.
                        </p>
                        <div className="export-grid">
                          {[
                            ["html", "HTML research report"],
                            ["pdf", "PDF research report"],
                            ["json", "Full analysis JSON"],
                            ["csv", "Position lifecycle CSV"],
                            ["fills", "Raw execution CSV"],
                          ].map(([format, label]) => (
                            <a
                              key={format}
                              className="export-card"
                              href={exportUrl(format)}
                            >
                              <FileText />
                              <h3>{label}</h3>
                              <span>
                                Download <Download size={16} />
                              </span>
                            </a>
                          ))}
                        </div>
                      </Panel>
                      <Panel title="Report preview" meta="Executive summary">
                        <div className="report-preview">
                          <div className="eyebrow">
                            HYPERLIQUID / TRADER RESEARCH
                          </div>
                          <h2>Understand the trader.</h2>
                          <p className="mono">{data.wallet}</p>
                          <div className="metric-grid">
                            <Metric
                              label="Observed net PnL"
                              value={money(data.metrics.net_pnl)}
                              note="Selected period"
                            />
                            <Metric
                              label="Complete trades"
                              value={number(data.metrics.total_trades, 0)}
                              note="Eligible statistical cohort"
                            />
                          </div>
                          <h3>Key findings</h3>
                          {data.behaviors.slice(0, 3).map((f) => (
                            <p key={f.id}>
                              <strong>{f.title}.</strong> {f.text}
                            </p>
                          ))}
                          <h3>Coverage & limitations</h3>
                          <p>
                            {data.coverage.source} ·{" "}
                            {data.coverage.selected_fills} fills. Bounded
                            history; no lifetime claim.
                          </p>
                        </div>
                      </Panel>
                    </>
                  )}
                  {tab === "Compare" && (
                    <>
                      <Panel
                        title="Compare on equal terms"
                        meta="Same requested timestamps · same methodology"
                      >
                        <form
                          className="compare-form"
                          onSubmit={(e) => {
                            e.preventDefault();
                            void compare();
                          }}
                        >
                          <input
                            aria-label="Comparison wallet"
                            placeholder="0x… comparison wallet"
                            value={compareWallet}
                            onChange={(e) =>
                              setCompareWallet(e.target.value.trim())
                            }
                          />
                          <button disabled={comparing}>
                            {comparing ? "Collecting…" : "Compare wallets"}
                          </button>
                        </form>
                        <p className="muted">
                          Each wallet may have different available history.
                          Equal requested dates do not guarantee equal coverage.
                          Incomplete samples are not ranked.
                        </p>
                      </Panel>
                      {comparison && (
                        <Panel title="Side-by-side evidence">
                          <div className="table-wrap">
                            <table>
                              <thead>
                                <tr>
                                  <th>Metric</th>
                                  <th>{data.wallet.slice(0, 10)}…</th>
                                  <th>{comparison.wallet.slice(0, 10)}…</th>
                                </tr>
                              </thead>
                              <tbody>
                                {[
                                  "net_pnl",
                                  "win_rate",
                                  "profit_factor",
                                  "total_trades",
                                  "volume",
                                  "max_drawdown",
                                  "median_holding_ms",
                                ].map((k) => (
                                  <tr key={k}>
                                    <td>{k.replaceAll("_", " ")}</td>
                                    <td>{number(data.metrics[k])}</td>
                                    <td>{number(comparison.metrics[k])}</td>
                                  </tr>
                                ))}
                                <tr>
                                  <td>First observed fill</td>
                                  <td>{date(data.coverage.first_fill)}</td>
                                  <td>
                                    {date(comparison.coverage.first_fill)}
                                  </td>
                                </tr>
                                <tr>
                                  <td>Last observed fill</td>
                                  <td>{date(data.coverage.last_fill)}</td>
                                  <td>{date(comparison.coverage.last_fill)}</td>
                                </tr>
                                <tr>
                                  <td>Incomplete lifecycles</td>
                                  <td>{data.coverage.incomplete_trades}</td>
                                  <td>
                                    {comparison.coverage.incomplete_trades}
                                  </td>
                                </tr>
                              </tbody>
                            </table>
                          </div>
                        </Panel>
                      )}
                    </>
                  )}
                  <footer className="dashboard-footer">
                    <span>HYPERLIQUID TRADER PROFILER</span>
                    <span>
                      USD · UTC · Observational research, not investment advice
                    </span>
                    <a href={repo}>Source & methodology</a>
                  </footer>
                </>
              )
            )}
          </main>
        </div>
      )}
      {error && (
        <div className="error-toast" role="alert">
          <div>
            <strong>Analysis needs attention</strong>
            <p>{error}</p>
          </div>
          <button onClick={() => void load()}>Retry</button>
          <button aria-label="Dismiss error" onClick={() => setError("")}>
            <X size={16} />
          </button>
        </div>
      )}
    </>
  );
}
