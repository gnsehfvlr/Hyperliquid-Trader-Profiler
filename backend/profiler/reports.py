"""Bounded exports with escaped HTML and spreadsheet formula neutralization."""

import csv
import html
import io
from datetime import UTC, datetime

from reportlab.graphics.shapes import Drawing, PolyLine, String
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def safe_cell(value):
    text = "" if value is None else str(value)
    return "'" + text if text.lstrip().startswith(("=", "+", "-", "@", "\t", "\r")) else text


def csv_export(data: dict, fills: bool = False) -> str:
    rows = data["fills"] if fills else data["trades"]
    columns = (
        ["coin", "side", "px", "sz", "time", "closedPnl", "fee", "feeToken", "tid"]
        if fills
        else [
            "id",
            "dex",
            "coin",
            "direction",
            "entry_time",
            "exit_time",
            "entry_price",
            "exit_price",
            "max_size",
            "duration_ms",
            "gross_pnl",
            "fees",
            "funding",
            "net_pnl",
            "status",
            "complete",
            "eligible",
        ]
    )
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(columns)
    writer.writerows([safe_cell(row.get(c)) for c in columns] for row in rows)
    return out.getvalue()


def html_report(data: dict) -> str:
    def esc(value):
        return html.escape(str(value if value is not None else "N/A"))

    metrics = "".join(
        f"<tr><td>{esc(k.replace('_', ' ').title())}</td><td>{esc(v)}</td></tr>" for k, v in data["metrics"].items()
    )
    findings = "".join(
        f"<article><small>{esc(f['kind'])}</small><h3>{esc(f['title'])}</h3><p>{esc(f['text'])}</p><pre>{esc(f['evidence'])}</pre></article>"
        for f in data["behaviors"]
    )
    warnings = "".join(f"<li>{esc(w)}</li>" for w in data["warnings"])
    values = [float(d["value"]) for d in data.get("pnl_series", []) if d["value"] is not None]
    points = ""
    if len(values) > 1:
        low, high = min(values), max(values)
        points = " ".join(
            f"{i / (len(values) - 1) * 900:.1f},{170 - (v - low) / (high - low or 1) * 150:.1f}"
            for i, v in enumerate(values)
        )
    chart = (
        f'<svg viewBox="0 0 900 200" role="img" aria-label="Observed cumulative net PnL in USD"><polyline points="{points}" fill="none" stroke="#007f70" stroke-width="3"/></svg>'
        if points
        else "<p>No chart data available.</p>"
    )
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Trader Intelligence Report</title>
<style>body{{font:16px system-ui;color:#142b35;background:#eef3f3;margin:0}}main{{max-width:1000px;margin:auto;padding:48px}}header{{border-top:6px solid #008b78;padding:24px 0}}h1{{font-size:42px;letter-spacing:-2px}}small{{color:#007d6b}}section,article{{background:white;padding:24px;margin:18px 0;border:1px solid #d4e2df}}table{{border-collapse:collapse;width:100%}}td{{padding:10px;border-bottom:1px solid #ddd}}td:last-child{{text-align:right;font-variant-numeric:tabular-nums}}pre{{white-space:pre-wrap;overflow-wrap:anywhere;font-size:13px}}.wallet{{overflow-wrap:anywhere}}svg{{width:100%}}@media print{{body{{background:white}}main{{padding:0}}article{{break-inside:avoid}}}}</style>
<main><header><small>HYPERLIQUID TRADER PROFILER / RESEARCH REPORT</small><h1>Understand the trader.</h1><p class="wallet">{esc(data["wallet"])}</p><p>Generated {datetime.now(UTC).isoformat()} · USD / UTC</p></header>
<section><h2>Executive summary</h2><p>{esc(", ".join(data["styles"]) or "Insufficient evidence for style classification")}. {data["metrics"]["total_trades"]} eligible complete trades from {data["metrics"]["total_fills"]} selected fills.</p><p>Heuristic, observational analysis. No forecast of future performance.</p></section>
<section><h2>Observed cumulative PnL · USD</h2>{chart}<p>Selected-fill realized PnL less fees plus funding. Not account equity or investment return.</p></section>
<section><h2>Trading performance & risk</h2><table>{metrics}</table></section><h2>Behavioral evidence & key findings</h2>{findings}
<section><h2>Asset analysis</h2><pre>{esc(data["assets"])}</pre></section>
<section><h2>Trader profile</h2><pre>{esc(data["scores"])}</pre></section>
<section><h2>Data coverage</h2><pre>{esc(data["coverage"])}</pre><h3>Period</h3><pre>{esc(data["period"])}</pre></section>
<section><h2>Methodology & limitations</h2><p>Accounting uses decimal arithmetic. Win rate uses complete closed lifecycles wholly inside the period. Net PnL = exchange gross closedPnl − inclusive trading fee + signed funding cash received. Current snapshots are not historical. Scores are service heuristics with disclosed inputs.</p><ul>{warnings}</ul><p>Source: Hyperliquid Mainnet public info API. Read-only; no signatures, keys, or trading.</p></section></main></html>"""


def pdf_report(data: dict) -> bytes:
    out = io.BytesIO()
    doc = SimpleDocTemplate(
        out, pagesize=(8.27 * inch, 11.69 * inch), rightMargin=40, leftMargin=40, topMargin=36, bottomMargin=36
    )
    styles = getSampleStyleSheet()
    styles["Title"].textColor = colors.HexColor("#007f70")
    story = [
        Paragraph("HYPERLIQUID<br/>Trader Intelligence Report", styles["Title"]),
        Spacer(1, 16),
        Paragraph(html.escape(data["wallet"]), styles["Normal"]),
        Paragraph(datetime.now(UTC).isoformat(), styles["Normal"]),
        Spacer(1, 20),
    ]
    story += [
        Paragraph("Executive summary", styles["Heading1"]),
        Paragraph(
            f"{data['metrics']['total_trades']} eligible complete trades. Style: {html.escape(', '.join(data['styles']) or 'Insufficient evidence')}. All conclusions are limited to observed data.",
            styles["Normal"],
        ),
    ]
    values = [float(row["value"]) for row in data.get("pnl_series", []) if row["value"] is not None]
    if len(values) > 1:
        low, high = min(values), max(values)
        chart = Drawing(500, 180)
        chart.add(
            String(0, 165, "Observed cumulative net PnL (USD)", fontSize=10, fillColor=colors.HexColor("#007f70"))
        )
        chart.add(
            PolyLine(
                [
                    coordinate
                    for i, value in enumerate(values)
                    for coordinate in (i / (len(values) - 1) * 480, 15 + (value - low) / (high - low or 1) * 130)
                ],
                strokeColor=colors.HexColor("#007f70"),
                strokeWidth=1.5,
            )
        )
        story += [Spacer(1, 16), chart]
    rows = [["Performance metric", "Value (USD where monetary)"]] + [
        [k.replace("_", " ").title(), str(v)[:40] if v is not None else "N/A"] for k, v in data["metrics"].items()
    ]
    table = Table(rows, colWidths=[260, 240], repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#007f70")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#eef5f3")]),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    story += [Spacer(1, 14), table]
    for fact in data["behaviors"]:
        story += [
            Paragraph(html.escape(fact["title"]), styles["Heading2"]),
            Paragraph(html.escape(fact["text"]), styles["Normal"]),
            Paragraph(html.escape(str(fact["evidence"])[:1800]), styles["Code"]),
        ]
    for title, values in [
        ("Trader profile", data["scores"]),
        ("Asset analysis", data["assets"]),
        ("Coverage", data["coverage"]),
        ("Selected period", data["period"]),
    ]:
        story += [Paragraph(title, styles["Heading1"]), Paragraph(html.escape(str(values)[:6000]), styles["Code"])]
    story += [
        Paragraph("Methodology and limitations", styles["Heading1"]),
        Paragraph(
            "Net PnL = gross closedPnl - fees + signed funding. Win rate uses complete closed lifecycles wholly within the period. USD realized-PnL drawdown is not account drawdown. Scores are heuristics, not investment advice.",
            styles["Normal"],
        ),
    ]
    for warning in data["warnings"]:
        story.append(Paragraph(html.escape(warning), styles["Normal"]))
    doc.build(story)
    return out.getvalue()
