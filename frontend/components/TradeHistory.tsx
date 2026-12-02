"use client";
import {useState} from "react";
import {Search,Download,X} from "lucide-react";
import {Panel,Pill,Empty} from "./Panels";
import {date,duration,money,number} from "../lib/format";
import type {Analysis,Trade,Value} from "../lib/types";
export function TradeHistory({
  data,
  exportUrl,
}: {
  data: Analysis;
  exportUrl: (f: string) => string;
}) {
  const [search, setSearch] = useState("");
  const [direction, setDirection] = useState("All");
  const [sort, setSort] = useState("Recent");
  const [page, setPage] = useState(0);
  const [selected, setSelected] = useState<Trade | null>(null);
  const [raw, setRaw] = useState(false);
  const rows = data.trades
    .filter(
      (t) =>
        t.coin.toLowerCase().includes(search.toLowerCase()) &&
        (direction === "All" || t.direction === direction),
    )
    .sort((a, b) =>
      sort === "PnL"
        ? Number(b.net_pnl ?? -Infinity) - Number(a.net_pnl ?? -Infinity)
        : b.observed_start - a.observed_start,
    );
  return (
    <>
      <Panel
        title="Position lifecycles"
        meta={`${rows.length} lifecycles · ${data.metrics.total_trades} eligible`}
      >
        <div className="toolbar">
          <label className="search-small">
            <Search size={16} />
            <input
              aria-label="Search trades"
              placeholder="Search asset…"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(0);
              }}
            />
          </label>
          <select
            aria-label="Direction filter"
            value={direction}
            onChange={(e) => {
              setDirection(e.target.value);
              setPage(0);
            }}
          >
            {["All", "Long", "Short"].map((x) => (
              <option key={x}>{x}</option>
            ))}
          </select>
          <select
            aria-label="Trade sort"
            value={sort}
            onChange={(e) => setSort(e.target.value)}
          >
            <option>Recent</option>
            <option>PnL</option>
          </select>
          <button onClick={() => setRaw(!raw)}>
            {raw ? "Position lifecycles" : "Raw fills"}
          </button>
          <a className="button" href={exportUrl(raw ? "fills" : "csv")}>
            <Download size={15} /> CSV
          </a>
        </div>
        {raw ? (
          <>
            <p className="muted">
              Raw fills are execution events, not independent trades. Showing up
              to 200; CSV contains the selected range.
            </p>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    {[
                      "Asset",
                      "Side",
                      "Price",
                      "Size",
                      "Gross closed PnL",
                      "Fee",
                      "Time",
                    ].map((s) => (
                      <th key={s}>{s}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {data.fills
                    .filter((f) =>
                      String(f.coin)
                        .toLowerCase()
                        .includes(search.toLowerCase()),
                    )
                    .slice(0, 200)
                    .map((f, i) => (
                      <tr key={i}>
                        <td>{String(f.coin)}</td>
                        <td>{String(f.side)}</td>
                        <td>{money(f.px as Value)}</td>
                        <td>{number(f.sz as Value, 6)}</td>
                        <td>{money(f.closedPnl as Value)}</td>
                        <td>
                          {number(f.fee as Value, 6)} {String(f.feeToken)}
                        </td>
                        <td>{date(Number(f.time))}</td>
                      </tr>
                    ))}
                </tbody>
              </table>
            </div>
          </>
        ) : (
          <>
            <div className="table-wrap">
              <table>
                <thead>
                  <tr>
                    {[
                      "Asset / DEX",
                      "Direction",
                      "Entry / exit",
                      "Peak size",
                      "Duration",
                      "Gross PnL",
                      "Fees",
                      "Funding",
                      "Net PnL",
                      "Evidence",
                    ].map((s) => (
                      <th key={s}>{s}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {rows.slice(page * 25, (page + 1) * 25).map((t) => (
                    <tr key={t.id}>
                      <td>
                        <button
                          className="text-button"
                          onClick={() => setSelected(t)}
                        >
                          {t.coin}
                        </button>
                        <small>{t.dex}</small>
                      </td>
                      <td>
                        <span
                          className={
                            t.direction === "Long" ? "positive" : "negative"
                          }
                        >
                          {t.direction}
                        </span>
                        <small>{t.status}</small>
                      </td>
                      <td>
                        {money(t.entry_price)}
                        <small>{money(t.exit_price)}</small>
                      </td>
                      <td>{number(t.max_size, 5)}</td>
                      <td>{duration(t.duration_ms)}</td>
                      <td>{money(t.gross_pnl)}</td>
                      <td>{money(t.fees)}</td>
                      <td>{t.complete ? money(t.funding) : "N/A"}</td>
                      <td
                        className={
                          Number(t.net_pnl) >= 0 ? "positive" : "negative"
                        }
                      >
                        {money(t.net_pnl)}
                      </td>
                      <td>
                        <Pill>
                          {t.eligible
                            ? "Eligible"
                            : t.complete
                              ? "Outside cohort"
                              : "Incomplete"}
                        </Pill>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {!rows.length && (
              <Empty text="No position lifecycles match these filters." />
            )}
            <div className="pagination">
              <button disabled={page === 0} onClick={() => setPage(page - 1)}>
                Previous
              </button>
              <span>
                Page {page + 1} of {Math.max(1, Math.ceil(rows.length / 25))}
              </span>
              <button
                disabled={(page + 1) * 25 >= rows.length}
                onClick={() => setPage(page + 1)}
              >
                Next
              </button>
            </div>
          </>
        )}
      </Panel>
      {selected && (
        <div className="modal-backdrop" onClick={() => setSelected(null)}>
          <section
            onKeyDown={(event)=>{if(event.key==="Escape"){setSelected(null);}if(event.key==="Tab"){event.preventDefault();event.currentTarget.querySelector<HTMLButtonElement>("button")?.focus();}}}
            role="dialog"
            aria-modal="true"
            aria-label="Trade details"
            className="modal"
            onClick={(e) => e.stopPropagation()}
          >
            <button
              className="modal-close"
              autoFocus
              onClick={() => setSelected(null)}
              aria-label="Close trade details"
            >
              <X />
            </button>
            <h2>
              {selected.coin} · {selected.direction}
            </h2>
            <p>
              {date(selected.entry_time)} to {date(selected.exit_time)}
            </p>
            <p>
              {selected.reasons.join(" · ") || "Complete observed lifecycle."}
            </p>
            <pre>{JSON.stringify(selected, null, 2)}</pre>
          </section>
        </div>
      )}
    </>
  );
}
