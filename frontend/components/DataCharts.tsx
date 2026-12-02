"use client";
import type {EChartsOption} from "echarts";
import Chart,{axis} from "./Chart";
import {Empty} from "./Panels";
import type {Analysis,Value} from "../lib/types";
export function seriesChart(
  labels: string[],
  values: (Value | undefined)[],
  kind: "line" | "bar" = "line",
  name = "USD",
): EChartsOption {
  return {
    xAxis: axis("category", labels),
    yAxis: axis(),
    series: [
      {
        name,
        type: kind,
        data: values.map((v) => (v == null ? null : Number(v))),
        smooth: false,
        symbol: labels.length <= 1 ? "circle" : "none",
        symbolSize: 8,
        lineStyle: { width: 2 },
        areaStyle:
          kind === "line" ? { color: "rgba(89,221,188,.07)" } : undefined,
        itemStyle: {
          color:
            kind === "bar"
              ? (p) => (Number(p.value) < 0 ? "#ed7e8c" : "#59ddbc")
              : "#59ddbc",
        },
      },
    ],
    dataZoom: [{ type: "inside" }],
  };
}
export function DataChart({
  labels,
  values,
  kind = "line",
  name = "USD",
}: {
  labels: string[];
  values: Value[];
  kind?: "line" | "bar";
  name?: string;
}) {
  return values.some((v) => v !== null) ? (
    <Chart
      label={`${name} chart`}
      option={seriesChart(labels, values, kind, name)}
    />
  ) : (
    <Empty />
  );
}
export function Radar({ data }: { data: Analysis }) {
  const scores = data.scores.filter((s) => s.value !== null);
  return scores.length >= 3 ? (
    <Chart
      label="Heuristic profile radar"
      option={{
        tooltip: { trigger: "item" },
        radar: {
          indicator: scores.map((s) => ({ name: s.name, max: 100 })),
          axisName: { color: "#acbfbd" },
          splitArea: { areaStyle: { color: ["#0f2026", "#14272b"] } },
          splitLine: { lineStyle: { color: "#2c4449" } },
        },
        series: [
          {
            type: "radar",
            data: [
              {
                name: "Observed sample",
                value: scores.map((s) => Number(s.value)),
              },
            ],
            areaStyle: { opacity: 0.18 },
          },
        ],
      }}
    />
  ) : (
    <Empty text="Radar requires at least three eligible scoring dimensions." />
  );
}
