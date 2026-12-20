/**
 * Bounded claim-to-claim comparison client (V1-02 / V1-03).
 *
 * Calls POST /api/v1/compare/claims from the Next.js server runtime.
 * The server uses the stored target claim text as the query and strictly
 * restricts retrieval to the single selected reference document.
 */

import { API_BASE_URL } from "@/lib/api";
import type { ClaimType } from "@/lib/claims";
import type { SourceLocator } from "@/lib/documents";
import type { RetrievalMode, RetrievalProfile } from "@/lib/search";

export const COMPARE_TOP_K_CHOICES = [3, 5, 10] as const;

export type ComparisonClaim = {
  document_id: string;
  claim_number: number;
  claim_type: ClaimType;
  text: string;
  depends_on: number[];
  source_spans: SourceLocator[];
};

export type ComparisonMatch = ComparisonClaim & {
  dense_rank: number | null;
  dense_score: number | null;
  lexical_rank: number | null;
  lexical_score: number | null;
  fused_rank: number;
  fused_score: number;
};

export type NoCorrespondenceReason = "reference_not_indexed" | "no_matches";

export type ClaimComparisonResponse = {
  target: ComparisonClaim;
  reference_document_id: string;
  mode: RetrievalMode;
  profile: RetrievalProfile;
  searched_index_run_count: number;
  no_correspondence_found: boolean;
  no_correspondence_reason: NoCorrespondenceReason | null;
  match_count: number;
  matches: ComparisonMatch[];
};

export type ClaimComparisonRequest = {
  target_document_id: string;
  target_claim_number: number;
  reference_document_id: string;
  mode?: RetrievalMode;
  top_k?: number;
};

export type CompareOutcome =
  | { ok: true; result: ClaimComparisonResponse }
  | { ok: false; detail: string; errorCode: string };

export async function compareClaims(
  request: ClaimComparisonRequest,
  forwardedHeaders: Record<string, string> = {},
): Promise<CompareOutcome> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}/api/v1/compare/claims`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Accept: "application/json",
        ...forwardedHeaders,
      },
      body: JSON.stringify(request),
      cache: "no-store",
    });
  } catch {
    return {
      ok: false,
      detail: "백엔드 API에 연결할 수 없습니다. 서버 상태를 확인해 주세요.",
      errorCode: "api_unreachable",
    };
  }

  const payload: unknown = await response.json().catch(() => null);
  if (response.ok) {
    return { ok: true, result: payload as ClaimComparisonResponse };
  }

  const error = (payload ?? {}) as { detail?: string; error_code?: string };
  return {
    ok: false,
    detail: error.detail ?? "청구항 비교 요청을 처리하지 못했습니다.",
    errorCode: error.error_code ?? String(response.status),
  };
}
