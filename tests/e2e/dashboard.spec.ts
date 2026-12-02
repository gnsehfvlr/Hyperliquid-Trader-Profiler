import { test, expect } from "../../frontend/node_modules/@playwright/test";
import fixture from "./fixtures/synthetic-analysis.json";
const wallet = "0x" + "1".repeat(40);
async function analyze(
  page: import("../../frontend/node_modules/@playwright/test").Page,
) {
  await page.route("**/api/analyze", (route) =>
    route.fulfill({ json: fixture }),
  );
  await page.goto("/");
  await page.getByLabel("START WITH A WALLET").fill(wallet);
  await page.getByRole("button", { name: "Analyze wallet" }).click();
  await expect(
    page.getByRole("heading", { name: "The wallet. The whole picture." }),
  ).toBeVisible();
}
async function tab(
  page: import("../../frontend/node_modules/@playwright/test").Page,
  name: string,
) {
  if (await page.getByLabel("Toggle navigation").isVisible())
    await page.getByLabel("Toggle navigation").click();
  await page
    .getByRole("navigation", { name: "Dashboard" })
    .getByRole("button", { name, exact: true })
    .click();
}
test("landing, analysis, charts, all research tabs, no horizontal overflow", async ({
  page,
}) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await analyze(page);
  await expect(
    page.getByText("Observed net PnL", { exact: true }),
  ).toBeVisible();
  await expect(page.locator(".chart svg").first()).toBeVisible();
  for (const name of [
    "Performance",
    "Risk Analysis",
    "Behavior Analysis",
    "Asset Analysis",
    "Positions",
    "Methodology",
    "Reports",
  ]) {
    await tab(page, name);
    await expect(
      page.getByRole("heading", { name, exact: true }),
    ).toBeVisible();
  }
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= window.innerWidth,
    ),
  ).toBe(true);
  expect(errors).toEqual([]);
});
test("invalid wallet and upstream error are actionable", async ({ page }) => {
  await page.goto("/");
  await page.getByLabel("START WITH A WALLET").fill("bad-wallet");
  await page.getByRole("button", { name: "Analyze wallet" }).click();
  await expect(page.locator(".error-toast[role=alert]")).toContainText(
    "valid wallet",
  );
  await page.getByLabel("Dismiss error").click();
  await page.route("**/api/analyze", (r) =>
    r.fulfill({
      status: 503,
      json: { detail: "Mainnet temporarily unavailable" },
    }),
  );
  await page.getByLabel("START WITH A WALLET").fill(wallet);
  await page.getByRole("button", { name: "Analyze wallet" }).click();
  await expect(page.locator(".error-toast[role=alert]")).toContainText(
    "temporarily unavailable",
  );
  await expect(
    page.getByRole("button", { name: "Retry", exact: true }),
  ).toBeVisible();
});
test("time range changes API request and cohort", async ({ page }) => {
  await analyze(page);
  await page.route("**/api/analyze", (r) => {
    const body = r.request().postDataJSON();
    expect(body.start).toBeGreaterThan(0);
    return r.fulfill({
      json: {
        ...fixture,
        period: { start: body.start, end: body.end },
        metrics: {
          ...fixture.metrics,
          total_fills: 0,
          total_trades: 0,
          win_rate: null,
        },
        coverage: { ...fixture.coverage, selected_fills: 0 },
        trades: [],
        fills: [],
        daily: [],
      },
    });
  });
  await page.getByRole("button", { name: "24H", exact: true }).click();
  await expect(
    page.getByText("No trading history was returned", { exact: false }),
  ).toBeVisible();
});
test("trade search, raw fills, sorting, detail and export", async ({
  page,
}) => {
  await analyze(page);
  await tab(page, "Trade History");
  await page.getByLabel("Search trades").fill("BTC");
  await expect(page.getByRole("table")).not.toContainText("ETH");
  await page.getByLabel("Trade sort").selectOption("PnL");
  await page.getByRole("button", { name: "BTC", exact: true }).first().click();
  await expect(page.getByRole("dialog")).toBeVisible();
  await page.getByLabel("Close trade details").click();
  await page.getByRole("button", { name: "Raw fills", exact: true }).click();
  await expect(page.getByRole("table")).toContainText("Gross closed PnL");
  await page.route("**/api/report/**", (r) =>
    r.fulfill({
      body: "coin,pnl\nBTC,10",
      contentType: "text/csv",
      headers: { "content-disposition": 'attachment; filename="test.csv"' },
    }),
  );
  const download = page.waitForEvent("download");
  await page.getByRole("link", { name: "CSV", exact: true }).click();
  expect((await download).suggestedFilename()).toBe("test.csv");
});
test("wallet comparison keeps exact timestamps", async ({ page }) => {
  await analyze(page);
  await tab(page, "Compare");
  await page.route("**/api/analyze", (r) => {
    const body = r.request().postDataJSON();
    expect(body.start).toBe(fixture.period.start);
    expect(body.end).toBe(fixture.period.end);
    return r.fulfill({ json: { ...fixture, wallet: "0x" + "2".repeat(40) } });
  });
  await page.getByLabel("Comparison wallet").fill("0x" + "2".repeat(40));
  await page.getByRole("button", { name: "Compare wallets" }).click();
  await expect(
    page.getByRole("heading", { name: "Side-by-side evidence" }),
  ).toBeVisible();
});
test("intelligence fallback renders verified facts", async ({ page }) => {
  await analyze(page);
  await tab(page, "AI Insights");
  await page.route("**/api/insights", (r) =>
    r.fulfill({
      json: {
        mode: "Evidence-based analysis",
        assessment: "mixed",
        findings: fixture.behaviors,
        notice: "No model key configured.",
      },
    }),
  );
  await page
    .getByRole("button", { name: "Generate intelligence brief" })
    .click();
  await expect(page.getByText("No model key configured.")).toBeVisible();
  await expect(
    page.getByRole("heading", { name: "Where conviction concentrates" }),
  ).toBeVisible();
});
