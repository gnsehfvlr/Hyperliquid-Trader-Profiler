import { describe, it, expect } from "vitest";
import { validWallet, number, money, duration, aggregate } from "./format";
describe("financial display and filters", () => {
  it("validates exact address syntax", () => {
    expect(validWallet("0x" + "A".repeat(40))).toBe(true);
    expect(validWallet("0x123")).toBe(false);
  });
  it("does not render missing metrics as zero", () => {
    expect(money(null)).toBe("N/A");
    expect(number(undefined)).toBe("N/A");
    expect(number("NaN")).toBe("N/A");
  });
  it("formats signed USD", () => {
    expect(money("-1200.25")).toBe("−$1,200.25");
    expect(money("0")).toBe("$0.00");
  });
  it("uses actual holding duration units", () => {
    expect(duration("60000")).toBe("1.0m");
    expect(duration(3600000)).toBe("1.0h");
    expect(duration(null)).toBe("N/A");
  });
  it("aggregates monthly arithmetic without invented days", () => {
    expect(
      aggregate(
        [
          { date: "2026-01-01", net: "10" },
          { date: "2026-01-03", net: "-3" },
          { date: "2026-02-01", net: "2" },
        ],
        "Monthly",
      ),
    ).toEqual([
      { date: "2026-01", net: 7 },
      { date: "2026-02", net: 2 },
    ]);
  });
  it("uses Monday UTC week boundaries", () => {
    expect(
      aggregate(
        [
          { date: "2026-01-04", net: "10" },
          { date: "2026-01-05", net: "2" },
        ],
        "Weekly",
      ),
    ).toEqual([
      { date: "2025-12-29", net: 10 },
      { date: "2026-01-05", net: 2 },
    ]);
  });
  it("preserves unavailable daily PnL across aggregation", () => {
    expect(
      aggregate(
        [
          { date: "2026-01-01", net: null },
          { date: "2026-01-02", net: "3" },
        ],
        "Monthly",
      )[0].net,
    ).toBeNull();
  });
});
