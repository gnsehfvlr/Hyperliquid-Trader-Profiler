"use client";
import {Activity,Layers} from "lucide-react";
import type {Fact} from "../lib/types";
export function Pill({ children }: { children: React.ReactNode }) {
  return <span className="pill">{children}</span>;
}
export function Empty({
  text = "Not enough observed data for this visualization.",
}: {
  text?: string;
}) {
  return (
    <div className="empty">
      <Layers size={26} />
      <p>{text}</p>
      <small>No values have been estimated or substituted.</small>
    </div>
  );
}
export function Panel({
  title,
  meta,
  children,
  className = "",
}: {
  title: string;
  meta?: string;
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <section className={`panel ${className}`}>
      <div className="panel-head">
        <h2>{title}</h2>
        {meta && <span>{meta}</span>}
      </div>
      {children}
    </section>
  );
}
export function Metric({
  label,
  value,
  note,
  positive,
}: {
  label: string;
  value: string;
  note: string;
  positive?: boolean;
}) {
  return (
    <div className="metric">
      <span>{label}</span>
      <strong
        className={
          positive === undefined ? "" : positive ? "positive" : "negative"
        }
      >
        {value}
      </strong>
      <small>{note}</small>
    </div>
  );
}
export function Facts({ facts }: { facts: Fact[] }) {
  return (
    <div className="facts">
      {facts.map((f) => (
        <article className="fact" key={f.id}>
          <div>
            <span className="fact-icon">
              <Activity size={18} />
            </span>
            <Pill>{f.kind}</Pill>
          </div>
          <h3>{f.title}</h3>
          <p>{f.text}</p>
          <details>
            <summary>View supporting evidence</summary>
            <pre>{JSON.stringify(f.evidence, null, 2)}</pre>
          </details>
        </article>
      ))}
    </div>
  );
}
