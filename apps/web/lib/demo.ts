/**
 * Commercial live demo configuration and preset discovery client (V1-DEMO).
 *
 * When NEXT_PUBLIC_DEMO_MODE=true, the web app presents a frictionless
 * read-only showcase tailored for enterprise B2B decision-makers. When false
 * (default), the standard single-user on-premise pilot UI stays active.
 */

import { API_BASE_URL } from "@/lib/api";

export const IS_DEMO_MODE = process.env.NEXT_PUBLIC_DEMO_MODE === "true";

export const CONTACT_URL =
  process.env.NEXT_PUBLIC_CONTACT_URL?.trim() || "https://problemsolver-jeon.com";

export type DemoDocumentItem = {
  key: string;
  role: string;
  title: string;
  summary: string;
  filename: string;
  document_id: string | null;
  available: boolean;
};

export type DemoScenario = {
  id: string;
  kind: "grounded" | "compare";
  badge: string;
  title: string;
  subtitle: string;
  query: string | null;
  target_document_id: string | null;
  reference_document_id: string | null;
  target_claim_number: number | null;
  ready: boolean;
};

export type DemoPresetsResponse = {
  demo_mode: boolean;
  documents: DemoDocumentItem[];
  scenarios: DemoScenario[];
};

export async function loadDemoPresets(): Promise<DemoPresetsResponse | null> {
  try {
    const response = await fetch(`${API_BASE_URL}/api/v1/demo/presets`, {
      headers: { Accept: "application/json" },
      cache: "no-store",
    });
    if (!response.ok) {
      return null;
    }
    return (await response.json()) as DemoPresetsResponse;
  } catch {
    return null;
  }
}

export function scenarioHref(scenario: DemoScenario): string {
  if (scenario.kind === "compare") {
    const params = new URLSearchParams();
    params.set("preset", scenario.id);
    if (scenario.target_document_id) params.set("target", scenario.target_document_id);
    if (scenario.reference_document_id) params.set("ref", scenario.reference_document_id);
    if (scenario.target_claim_number) params.set("claim", String(scenario.target_claim_number));
    return `/compare?${params.toString()}`;
  }
  const params = new URLSearchParams();
  params.set("preset", scenario.id);
  if (scenario.target_document_id) params.set("document", scenario.target_document_id);
  return `/grounded?${params.toString()}`;
}
