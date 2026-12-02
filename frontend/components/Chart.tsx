"use client";
import { useEffect, useRef } from "react";
import type { EChartsOption } from "echarts";
export default function Chart({
  option,
  label,
  height = 300,
}: {
  option: EChartsOption;
  label: string;
  height?: number;
}) {
  const node = useRef<HTMLDivElement>(null);
  useEffect(() => {
    let stopped = false;
    let cleanup = () => {};
    import("echarts").then((e) => {
      if (stopped || !node.current) return;
      const chart = e.init(node.current, undefined, { renderer: "svg" });
      chart.setOption({
        backgroundColor: "transparent",
        color: ["#59ddbc", "#7d9ffa", "#edb768", "#ed7e8c", "#9990df"],
        textStyle: { color: "#9aadb1", fontFamily: "Arial" },
        tooltip: {
          trigger: "axis",
          renderMode: "richText",
          backgroundColor: "#14232a",
          borderColor: "#354850",
          textStyle: { color: "#e4f2ef" },
        },
        grid: { left: 60, right: 22, top: 36, bottom: 48 },
        animationDuration: 300,
        ...option,
      });
      const ro = new ResizeObserver(() => chart.resize());
      ro.observe(node.current);
      cleanup = () => {
        ro.disconnect();
        chart.dispose();
      };
    });
    return () => {
      stopped = true;
      cleanup();
    };
  }, [option]);
  return (
    <div
      className="chart"
      ref={node}
      role="img"
      aria-label={label}
      style={{ height }}
    />
  );
}
export function axis(type: "category" | "value" = "value", data?: string[]) {
  return {
    type,
    data,
    axisLine: { lineStyle: { color: "#26383e" } },
    axisLabel: { color: "#82979e", hideOverlap: true },
    splitLine: { lineStyle: { color: "#1a2b32" } },
    axisTick: { show: false },
  };
}
