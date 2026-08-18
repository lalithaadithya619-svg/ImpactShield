"use client";

import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
} from "recharts";
import type { RiskTrendPoint } from "@/lib/types";

export function RiskTrendChart({ data }: { data: RiskTrendPoint[] }) {
  const formatted = data.map((d) => ({
    ...d,
    label: new Date(d.timestamp).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
  }));

  return (
    <ResponsiveContainer width="100%" height={220}>
      <AreaChart data={formatted} margin={{ top: 8, right: 12, bottom: 0, left: -12 }}>
        <defs>
          <linearGradient id="riskFill" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#FF4F64" stopOpacity={0.35} />
            <stop offset="100%" stopColor="#FF4F64" stopOpacity={0} />
          </linearGradient>
          <linearGradient id="trustFill" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#33C7F0" stopOpacity={0.3} />
            <stop offset="100%" stopColor="#33C7F0" stopOpacity={0} />
          </linearGradient>
        </defs>
        <CartesianGrid stroke="#1C2431" vertical={false} />
        <XAxis
          dataKey="label"
          tick={{ fill: "#4B5566", fontSize: 10, fontFamily: "var(--font-mono)" }}
          axisLine={{ stroke: "#1C2431" }}
          tickLine={false}
        />
        <YAxis
          domain={[0, 100]}
          tick={{ fill: "#4B5566", fontSize: 10, fontFamily: "var(--font-mono)" }}
          axisLine={false}
          tickLine={false}
          width={28}
        />
        <Tooltip
          contentStyle={{
            background: "#0D1219",
            border: "1px solid #2A3444",
            borderRadius: 4,
            fontFamily: "var(--font-mono)",
            fontSize: 11,
          }}
          labelStyle={{ color: "#7A8699" }}
        />
        <Area
          type="monotone"
          dataKey="risk_score"
          name="Risk"
          stroke="#FF4F64"
          strokeWidth={1.5}
          fill="url(#riskFill)"
        />
        <Area
          type="monotone"
          dataKey="trust_score"
          name="Trust"
          stroke="#33C7F0"
          strokeWidth={1.5}
          fill="url(#trustFill)"
        />
      </AreaChart>
    </ResponsiveContainer>
  );
}
