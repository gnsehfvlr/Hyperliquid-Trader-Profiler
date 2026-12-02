import type { Metadata } from "next";
import "./globals.css";
export const metadata: Metadata = {
  title: "Hyperliquid Trader Profiler — Beyond the trades",
  description:
    "Evidence-led Hyperliquid wallet intelligence. Explore observed performance, position lifecycles, and trader behavior.",
};
export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
