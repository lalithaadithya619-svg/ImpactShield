// ---------------------------------------------------------------------------
// Thin REST client for the RansomShield backend (Layers 1 & 2).
// This file performs NO security logic, NO scoring, NO decisioning.
// It only fetches JSON from the backend and returns it typed.
// Base URL comes from NEXT_PUBLIC_API_URL — never hardcode a host here.
// ---------------------------------------------------------------------------

import type {
  OverviewMetrics,
  Asset,
  NetworkTopology,
  Incident,
  RiskSnapshot,
  RecoveryReadiness,
  SecurityAssessment,
  AuditLogEntry,
  AIAnalysis,
  ExecutiveSummary,
  DemoScenario,
} from "./types";

function apiBase(): string {
  const base = process.env.NEXT_PUBLIC_API_URL;
  if (!base) {
    throw new Error(
      "NEXT_PUBLIC_API_URL is not set. Configure it in .env.local — see README.md."
    );
  }
  return base.replace(/\/$/, "");
}

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const url = `${apiBase()}${path}`;
  const res = await fetch(url, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
    cache: "no-store",
  });
  if (!res.ok) {
    const body = await res.text().catch(() => "");
    throw new ApiError(`${res.status} ${res.statusText} — ${path}${body ? `: ${body}` : ""}`, res.status);
  }
  return res.json() as Promise<T>;
}

export const api = {
  getOverview: () => request<OverviewMetrics>("/api/overview"),
  getAssets: () => request<Asset[]>("/api/assets"),
  getAsset: (id: string) => request<Asset>(`/api/assets/${id}`),
  getNetworkTopology: () => request<NetworkTopology>("/api/network"),

  getIncidents: () => request<Incident[]>("/api/incidents"),
  getIncident: (id: string) => request<Incident>(`/api/incidents/${id}`),

  getRisk: () => request<RiskSnapshot>("/api/risk"),
  getRecoveryReadiness: () => request<RecoveryReadiness>("/api/recovery"),
  getAssessment: () => request<SecurityAssessment>("/api/assessment"),
  getAuditLog: () => request<AuditLogEntry[]>("/api/audit"),
  getExecutiveSummary: () => request<ExecutiveSummary>("/api/executive-summary"),

  analyzeIncident: (incidentId: string) =>
    request<AIAnalysis>("/api/ai/analyze", {
      method: "POST",
      body: JSON.stringify({ incident_id: incidentId }),
    }),

  runDemoScenario: (scenario: DemoScenario) =>
    request<{ ok: boolean; scenario: DemoScenario }>("/api/demo/scenario", {
      method: "POST",
      body: JSON.stringify({ scenario }),
    }),
};

export function wsUrl(path: string): string {
  const base = process.env.NEXT_PUBLIC_WS_URL;
  if (!base) {
    throw new Error(
      "NEXT_PUBLIC_WS_URL is not set. Configure it in .env.local — see README.md."
    );
  }
  return `${base.replace(/\/$/, "")}${path}`;
}
