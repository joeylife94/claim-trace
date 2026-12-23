"use server";

import type { ClaimComparisonState, CompareClaimsState } from "@/lib/action-state";
import { COMPARE_TOP_K_CHOICES, compareClaims as compareDemoClaims } from "@/lib/compare";
import { COMPARISON_TOP_K_CHOICES, compareClaims } from "@/lib/comparison";
import { forwardedClientHeaders } from "@/lib/proxy-headers";
import { RETRIEVAL_MODES, type RetrievalMode } from "@/lib/search";

/**
 * Standard on-premise pilot comparison action (used by ComparisonPanel).
 */
export async function compareClaimsAction(
  _previous: ClaimComparisonState,
  formData: FormData,
): Promise<ClaimComparisonState> {
  const targetDocumentId = String(formData.get("targetDocumentId") ?? "");
  const referenceDocumentId = String(formData.get("referenceDocumentId") ?? "");
  const targetClaimNumber = readPositiveInteger(formData.get("targetClaimNumber"), 1);
  const mode = readMode(formData.get("mode"));
  const topK = readTopK(formData.get("topK"), COMPARISON_TOP_K_CHOICES);

  const echo = {
    targetDocumentId,
    targetClaimNumber,
    referenceDocumentId,
    mode,
    topK,
  };

  if (!targetDocumentId || !referenceDocumentId) {
    return {
      status: "error",
      message: "Choose both a target document and a reference document.",
      response: null,
      ...echo,
    };
  }

  if (targetDocumentId === referenceDocumentId) {
    return {
      status: "error",
      message: "Target and reference documents must be different.",
      response: null,
      ...echo,
    };
  }

  const outcome = await compareClaims(
    {
      target_document_id: targetDocumentId,
      target_claim_number: targetClaimNumber,
      reference_document_id: referenceDocumentId,
      mode,
      top_k: topK,
    },
    await forwardedClientHeaders(),
  );

  if (!outcome.ok) {
    return {
      status: "error",
      message: outcome.detail,
      response: null,
      ...echo,
    };
  }

  const response = outcome.response;
  const message = response.no_correspondence_found
    ? "No corresponding claim was retrieved."
    : `${response.match_count} corresponding claim(s) retrieved.`;

  return { status: "results", message, response, ...echo };
}

/**
 * V1-DEMO split-pane comparison workspace action (used by CompareWorkspace).
 */
export async function compareWorkspaceAction(
  _previous: CompareClaimsState,
  formData: FormData,
): Promise<CompareClaimsState> {
  const targetDocumentId = String(formData.get("targetDocumentId") ?? "").trim();
  const referenceDocumentId = String(formData.get("referenceDocumentId") ?? "").trim();
  const targetClaimNumber = Number(formData.get("targetClaimNumber") ?? 1);
  const mode = readMode(formData.get("mode"));
  const topK = readTopK(formData.get("topK"), COMPARE_TOP_K_CHOICES);

  const echo = { targetDocumentId, targetClaimNumber, referenceDocumentId, mode, topK };

  if (!targetDocumentId || !referenceDocumentId) {
    return {
      status: "error",
      message: "기준 특허 문서와 비교 참조 문서를 모두 선택해 주세요.",
      result: null,
      ...echo,
    };
  }
  if (targetDocumentId === referenceDocumentId) {
    return {
      status: "error",
      message: "기준 문서와 참조 문서는 서로 다른 문서여야 합니다.",
      result: null,
      ...echo,
    };
  }
  if (!Number.isInteger(targetClaimNumber) || targetClaimNumber < 1) {
    return {
      status: "error",
      message: "유효한 기준 청구항 번호를 선택해 주세요.",
      result: null,
      ...echo,
    };
  }

  const outcome = await compareDemoClaims(
    {
      target_document_id: targetDocumentId,
      target_claim_number: targetClaimNumber,
      reference_document_id: referenceDocumentId,
      mode,
      top_k: topK,
    },
    await forwardedClientHeaders(),
  );

  if (!outcome.ok) {
    return {
      status: "error",
      message: outcome.detail,
      result: null,
      ...echo,
    };
  }

  const { result } = outcome;
  const message = result.no_correspondence_found
    ? result.no_correspondence_reason === "reference_not_indexed"
      ? "선택한 참조 문서의 검색 인덱스가 아직 생성되지 않았습니다."
      : "선택한 참조 문서 내에서 대응되는 청구항을 찾지 못했습니다."
    : `참조 문서 내에서 ${result.match_count}건의 텍스트 대응 청구항을 찾았습니다.`;

  return { status: "compared", message, result, ...echo };
}

function readMode(value: FormDataEntryValue | null): RetrievalMode {
  const candidate = String(value ?? "");
  return (RETRIEVAL_MODES as string[]).includes(candidate)
    ? (candidate as RetrievalMode)
    : "hybrid";
}

function readTopK(value: FormDataEntryValue | null, choices: readonly number[]): number {
  const candidate = Number(value);
  return choices.includes(candidate) ? candidate : 5;
}

function readPositiveInteger(value: FormDataEntryValue | null, fallback: number): number {
  const candidate = Number(value);
  return Number.isInteger(candidate) && candidate > 0 ? candidate : fallback;
}
