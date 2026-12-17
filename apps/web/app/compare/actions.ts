"use server";

import type { CompareClaimsState } from "@/lib/action-state";
import { COMPARE_TOP_K_CHOICES, compareClaims } from "@/lib/compare";
import { RETRIEVAL_MODES, type RetrievalMode } from "@/lib/search";

export async function compareClaimsAction(
  _previous: CompareClaimsState,
  formData: FormData,
): Promise<CompareClaimsState> {
  const targetDocumentId = String(formData.get("targetDocumentId") ?? "").trim();
  const referenceDocumentId = String(formData.get("referenceDocumentId") ?? "").trim();
  const targetClaimNumber = Number(formData.get("targetClaimNumber") ?? 1);
  const mode = readMode(formData.get("mode"));
  const topK = readTopK(formData.get("topK"));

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

  const outcome = await compareClaims({
    target_document_id: targetDocumentId,
    target_claim_number: targetClaimNumber,
    reference_document_id: referenceDocumentId,
    mode,
    top_k: topK,
  });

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

function readTopK(value: FormDataEntryValue | null): number {
  const candidate = Number(value);
  return (COMPARE_TOP_K_CHOICES as readonly number[]).includes(candidate) ? candidate : 5;
}
