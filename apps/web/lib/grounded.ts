/**
 * Evidence-grounded answering client.
 *
 * Requests are made by the Next.js server runtime, matching the rest of the app:
 * the API needs no browser exposure, and a question about unpublished patent
 * work never leaves the server it was typed into.
 *
 * Note what this module does *not* export: anything that would let a caller
 * choose a model, a provider, a temperature, or a prompt. The API rejects those
 * fields outright, and offering them here would only produce a 422.
 */

import { API_BASE_URL } from "@/lib/api";
import type { ClaimType } from "@/lib/claims";
import type { SourceLocator } from "@/lib/documents";
import type { RetrievalMode, RetrievalProfile } from "@/lib/search";

/** Mirrors the API's bounds. The server enforces them; these keep the UI honest. */
export const MAX_QUESTION_LENGTH = 512;
export const GROUNDED_TOP_K_CHOICES = [3, 5, 6, 10] as const;

export type InsufficientReason =
  | "no_retrieved_evidence"
  | "evidence_not_specific_enough"
  | "conflicting_evidence"
  | "question_outside_available_documents";

export type AnswerStatus =
  | "verified"
  | "partially_verified"
  | "insufficient_evidence"
  | "conflicting_evidence"
  | "evidence_only_fallback";

export type FallbackReason =
  | "cross_document_attribution_conflict"
  | "numeric_or_operator_mismatch"
  | "role_attribution_conflict"
  | "question_echo_detected"
  | "refusal_state_contradiction"
  | "unsupported_entity_or_subject";

export type PartialReason =
  | "missing_requested_numeric_detail"
  | "missing_boundary_operator"
  | "incomplete_multi_document_coverage"
  | "partial_evidence_with_limitation";

/** One canonical span, with the text the server read at those exact offsets. */
export type GroundedSourceSpan = {
  locator: SourceLocator;
  /**
   * Resolved from stored page text by the server, never reproduced by the
   * model. Render it as text.
   */
  quote: string;
};

export type GroundedEvidence = {
  /** Issued for this request only. Meaningless in any other. */
  evidence_id: string;
  document_id: string;
  document_name: string;
  claim_number: number;
  claim_type: ClaimType;
  depends_on: number[];
  source_spans: GroundedSourceSpan[];
  crosses_pages: boolean;
  fused_rank: number;
  fused_score: number;
  /** Null means the dense channel did not retrieve this claim. Never render 0. */
  dense_rank: number | null;
  dense_score: number | null;
  lexical_rank: number | null;
  lexical_score: number | null;
};

export type GroundedStatement = {
  text: string;
  /** Never empty, and every entry appears in `evidence`. */
  evidence_ids: string[];
};

export type GroundedRetrieval = {
  mode: RetrievalMode;
  profile: RetrievalProfile;
  searched_index_run_count: number;
  retrieved_candidate_count: number;
  included_evidence_count: number;
  omitted_evidence_count: number;
};

/**
 * Token counts, each independently nullable.
 *
 * "Not reported" and "zero" are different facts. A UI that renders a fabricated
 * 0 as a measurement is worse than one that renders a dash.
 */
export type GroundedUsage = {
  input_tokens: number | null;
  output_tokens: number | null;
  total_tokens: number | null;
};

export type GroundedGenerationMetadata = {
  provider: string;
  model: string;
  model_version: string | null;
  finish_reason: string;
  usage: GroundedUsage;
  duration_seconds: number;
  attempts: number;
  structured_output_mode: string | null;
  warnings: string[];
};

export type GroundedAnswer = {
  /** Composed by the server from validated statements. Plain text, never HTML. */
  answer: string;
  statements: GroundedStatement[];
  evidence: GroundedEvidence[];
  /** True is a normal result, not an error. */
  insufficient_evidence: boolean;
  insufficient_reason: InsufficientReason | null;
  answer_status?: AnswerStatus;
  partial_reasons?: PartialReason[];
  fallback_reason?: FallbackReason | null;
  fallback_evidence?: GroundedEvidence[];
  retrieval: GroundedRetrieval;
  /** Null when retrieval returned nothing and no provider was contacted. */
  generation: GroundedGenerationMetadata | null;
  warnings: string[];
};

export type GroundedAnswerRequest = {
  query: string;
  document_ids?: string[];
  mode?: RetrievalMode;
  top_k?: number;
};

export type GroundedOutcome =
  | { ok: true; answer: GroundedAnswer }
  | { ok: false; detail: string; errorCode: string };

/**
 * Ask a grounded question.
 *
 * Rejections are returned rather than thrown: an unreachable model server and a
 * fabricated citation are both expected outcomes the page has to render, not
 * crashes.
 */
export async function askGrounded(
  request: GroundedAnswerRequest,
  forwardedHeaders: Record<string, string> = {},
): Promise<GroundedOutcome> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}/api/v1/grounded/answers`, {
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
      detail: "Could not reach the API. Check that the backend is running.",
      errorCode: "api_unreachable",
    };
  }

  const payload: unknown = await response.json().catch(() => null);

  if (response.ok) {
    return { ok: true, answer: payload as GroundedAnswer };
  }

  const error = (payload ?? {}) as { detail?: string; error_code?: string };
  return {
    ok: false,
    detail: error.detail ?? "The question could not be answered.",
    errorCode: error.error_code ?? String(response.status),
  };
}

/** Operator-facing wording for the closed set of limitation reasons. */
export function insufficientReasonLabel(reason: InsufficientReason | null): string {
  switch (reason) {
    case "no_retrieved_evidence":
      return "Nothing retrieved";
    case "evidence_not_specific_enough":
      return "Evidence not specific enough";
    case "conflicting_evidence":
      return "Conflicting evidence";
    case "question_outside_available_documents":
      return "Outside the indexed documents";
    default:
      return "Insufficient evidence";
  }
}

/**
 * Look one evidence entry up by the id a statement cited.
 *
 * Returns undefined rather than throwing. The API guarantees every cited id is
 * present, but a UI that crashes when a guarantee is broken is worse at telling
 * you the guarantee was broken.
 */
export function findEvidence(
  evidence: GroundedEvidence[],
  evidenceId: string,
): GroundedEvidence | undefined {
  return evidence.find((entry) => entry.evidence_id === evidenceId);
}

/** "3 of 7 retrieved claims were used as evidence" — what the reader is looking at. */
export function evidenceSummary(retrieval: GroundedRetrieval): string {
  const parts = [
    `${retrieval.included_evidence_count} of ${retrieval.retrieved_candidate_count} retrieved claim(s) given to the model`,
  ];
  if (retrieval.omitted_evidence_count > 0) {
    parts.push(`${retrieval.omitted_evidence_count} omitted for context budget`);
  }
  return parts.join(" · ");
}

/** Korean summary consistent with the retrieval counts shown to demo evaluators. */
export function evidenceSummaryKo(retrieval: GroundedRetrieval): string {
  const base = `검색된 청구항 ${retrieval.retrieved_candidate_count}건 중 ${retrieval.included_evidence_count}건 검토`;
  if (retrieval.omitted_evidence_count > 0) {
    return `${base} (컨텍스트 한도로 ${retrieval.omitted_evidence_count}건 제외)`;
  }
  return base;
}

/** Korean label for each closed refusal reason enum. */
export function insufficientReasonLabelKo(reason: InsufficientReason | null): string {
  switch (reason) {
    case "no_retrieved_evidence":
      return "검색된 관련 청구항 없음";
    case "evidence_not_specific_enough":
      return "검색된 청구항에 직접 근거 없음";
    case "conflicting_evidence":
      return "청구항 간 내용 상충";
    case "question_outside_available_documents":
      return "탑재 문서 범위 밖의 질의";
    default:
      return "근거 부족으로 답변 보류";
  }
}

/**
 * Plain Korean refusal explanation that stays strictly consistent with the
 * actual retrieval count so the UI never contradicts itself.
 */
export function insufficientExplanationKo(
  reason: InsufficientReason | null,
  retrieval: GroundedRetrieval,
): string {
  if (retrieval.retrieved_candidate_count === 0 || reason === "no_retrieved_evidence") {
    return "색인된 문서에서 질문과 관련된 청구항이 검색되지 않아 답변을 보류했습니다.";
  }
  switch (reason) {
    case "conflicting_evidence":
      return `검색된 청구항 ${retrieval.included_evidence_count}건을 검토했으나 서로 상충되는 내용이 있어 임의 판단 대신 답변을 보류했습니다.`;
    case "question_outside_available_documents":
      return `검색된 청구항 ${retrieval.included_evidence_count}건을 검토했으나 현재 탑재된 문서 범위 밖의 질문으로 판단해 답변을 보류했습니다.`;
    case "evidence_not_specific_enough":
    default:
      return `검색된 청구항 ${retrieval.included_evidence_count}건을 검토했으나 질문에 직접 답할 구체적 근거가 확인되지 않아 추측 대신 답변을 보류했습니다.`;
  }
}

export function resolveAnswerStatus(answer: GroundedAnswer): AnswerStatus {
  if (answer.answer_status) {
    return answer.answer_status;
  }
  if (answer.insufficient_evidence && answer.statements.length === 0) {
    return answer.insufficient_reason === "conflicting_evidence"
      ? "conflicting_evidence"
      : "insufficient_evidence";
  }
  if (answer.insufficient_evidence && answer.statements.length > 0) {
    return "partially_verified";
  }
  return "verified";
}

/** Shared status-line builder used by both SSR grounded/page.tsx and GroundedAnswerPanel. */
export function buildAnswerStatusMessage(answer: GroundedAnswer): string {
  const answerStatus = resolveAnswerStatus(answer);
  if (answerStatus === "conflicting_evidence") {
    return "검색된 청구항 간 내용이 상충하여 임의 판단 대신 답변을 보류했습니다.";
  }
  if (answerStatus === "insufficient_evidence") {
    return "문서 근거 부족으로 답변을 보류했습니다.";
  }
  if (answerStatus === "evidence_only_fallback") {
    return `자동 요약이 검증 기준을 통과하지 못해 요약을 중단하고 검색된 원문 근거 ${answer.fallback_evidence?.length ?? 0}건을 직접 표시했습니다.`;
  }
  if (answerStatus === "partially_verified") {
    return `부분 요약 (원문 대조 필수): 문장 ${answer.statements.length}건에 원문 근거 ${answer.evidence.length}건을 연결했습니다. 누락·생략 가능 항목은 원문에서 직접 확인하세요.`;
  }
  return `인용 위치 확인됨 (AI 요약 원문 대조 필요): 문장 ${answer.statements.length}건에 원문 근거 청구항 ${answer.evidence.length}건을 연결했습니다.`;
}

export function classifyGroundedErrorKo(
  status: number | null,
  errorCode: string | null | undefined,
  detail: string | null | undefined,
): {
  kind: "network" | "model" | "rate_limit" | "qa_disabled" | "validation";
  label: string;
  message: string;
} {
  const code = (errorCode ?? "").toLowerCase();
  if (code === "grounded_generation_unavailable") {
    return {
      kind: "qa_disabled",
      label: "생성 Q&A 일시 비활성화",
      message:
        "현재 운영 정책상 생성형 Q&A 기능이 일시 비활성화되어 있습니다. 검색(/search), 청구항 비교(/compare), 원문 뷰어(/documents)는 정상 이용할 수 있습니다.",
    };
  }
  if (status === 429 || code === "rate_limit_exceeded" || code === "demo_rate_limited") {
    return {
      kind: "rate_limit",
      label: "요청 한도 초과",
      message: detail?.trim() || "단시간 요청 한도를 초과했습니다. 잠시 후 다시 시도해 주세요.",
    };
  }
  if (
    status === 504 ||
    code === "upstream_timeout" ||
    code.startsWith("llm_") ||
    code.startsWith("grounded_")
  ) {
    return {
      kind: "model",
      label: "로컬 모델 응답 오류",
      message:
        detail?.trim() ||
        "로컬 모델 응답 처리 중 오류가 발생했습니다. 문서 근거 부족이 아니라 모델 추론 오류이므로 잠시 후 다시 시도해 주세요.",
    };
  }
  if (status === 502 || status === 503 || code === "upstream_unreachable" || code === "api_unreachable") {
    return {
      kind: "network",
      label: "네트워크 연결 오류",
      message:
        detail?.trim() ||
        "서버와의 연결이 일시적으로 중단되었습니다. 문서 근거 부족이 아니라 네트워크 오류이므로 잠시 후 다시 시도해 주세요.",
    };
  }
  return {
    kind: "validation",
    label: "요청 처리 오류",
    message: detail?.trim() || `질의 요청이 실패했습니다${status ? ` (HTTP ${status})` : ""}.`,
  };
}

export function fallbackReasonLabelKo(reason: FallbackReason | null | undefined): string {
  switch (reason) {
    case "cross_document_attribution_conflict":
      return "문서 간 조건 귀속 충돌 감지";
    case "numeric_or_operator_mismatch":
      return "수치·비교 조건 불일치 감지";
    case "role_attribution_conflict":
      return "구성요소 동작 주체 충돌 감지";
    case "question_echo_detected":
      return "질문 반복 응답 차단";
    case "refusal_state_contradiction":
      return "보류·결론 상태 충돌 차단";
    case "unsupported_entity_or_subject":
      return "원문에 없는 구성요소·개념 감지";
    default:
      return "생성 답변 검증 실패 — 원문 직접 확인";
  }
}

export function partialReasonLabelKo(reason: PartialReason): string {
  switch (reason) {
    case "missing_requested_numeric_detail":
      return "질문에서 요구한 기준 수치 또는 경계 조건 일부가 요약에서 생략되었을 수 있습니다. 인용 원문을 함께 확인하세요.";
    case "missing_boundary_operator":
      return "원문 청구항의 경계 비교 표현(이상/초과/이하/미만 등)이 요약에서 생략되었을 수 있습니다. 인용 원문의 정확한 조건을 확인하세요.";
    case "incomplete_multi_document_coverage":
      return "복수 문서 비교 질문에서 일부 문서만 요약되었습니다. 아래 추가 검색된 원문 근거를 함께 대조해 주세요.";
    case "partial_evidence_with_limitation":
      return "검색된 청구항에서 확인된 일부 내용만 반영되었습니다. 제한 사유와 원문을 함께 확인하세요.";
  }
}

/** Translate well-known server English warnings into clear Korean for demoMode. */
export function localizeGroundedWarningKo(warning: string): string {
  if (warning.includes("not a proof that the cited text entails")) {
    return "인용 검증 안내: 각 근거 태그([EV-xxx])는 문장이 실제 저장된 원문 구간을 가리킴을 서버가 확인한 결과입니다. 문장의 의미 일치 여부와 기술·법률 판단은 연결된 원문을 직접 대조해 확인하세요.";
  }
  if (warning.includes("No claim index matching the active retrieval profile")) {
    return "현재 검색 프로필과 일치하는 청구항 색인이 없어 검색을 수행하지 못했습니다.";
  }
  if (warning.includes("left out of the evidence to stay within the context budget")) {
    return "컨텍스트 길이 제한을 지키기 위해 하위 순위 청구항 일부는 검토 대상에서 제외되었습니다.";
  }
  if (warning.includes("broke a grounding rule and was regenerated once")) {
    return "초기 생성 결과가 근거 규칙을 위반해 서버가 허용된 근거 ID 목록으로 1회 재생성·재검증했습니다.";
  }
  if (warning.includes("carrying no assertion about the evidence were removed")) {
    return "근거 내용이 없는 형식적 문구는 서버 검증 단계에서 제거되었습니다.";
  }
  return warning;
}
