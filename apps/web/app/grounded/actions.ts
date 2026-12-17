"use server";

import type { GroundedAnswerState } from "@/lib/action-state";
import {
  GROUNDED_TOP_K_CHOICES,
  MAX_QUESTION_LENGTH,
  askGrounded,
} from "@/lib/grounded";
import { RETRIEVAL_MODES, type RetrievalMode } from "@/lib/search";

export async function askGroundedAction(
  _previous: GroundedAnswerState,
  formData: FormData,
): Promise<GroundedAnswerState> {
  const question = String(formData.get("question") ?? "");
  const documentId = String(formData.get("documentId") ?? "");
  const mode = readMode(formData.get("mode"));
  const topK = readTopK(formData.get("topK"));

  const echo = { question, mode, documentId, topK };

  if (question.trim().length === 0) {
    return { status: "error", message: "질문을 입력해 주세요.", answer: null, ...echo };
  }
  if (question.length > MAX_QUESTION_LENGTH) {
    return {
      status: "error",
      message: `질문은 최대 ${MAX_QUESTION_LENGTH}자까지 입력할 수 있습니다.`,
      answer: null,
      ...echo,
    };
  }

  const outcome = await askGrounded({
    query: question,
    mode,
    top_k: topK,
    document_ids: documentId ? [documentId] : undefined,
  });

  if (!outcome.ok) {
    return { status: "error", message: outcome.detail, answer: null, ...echo };
  }

  const { answer } = outcome;

  const message = answer.insufficient_evidence
    ? "문서 근거 부족으로 답변을 보류했습니다. (환각 차단 작동)"
    : `검증된 문장 ${answer.statements.length}건, 원문 근거 청구항 ${answer.evidence.length}건을 연결했습니다.`;

  return { status: "answered", message, answer, ...echo };
}

function readMode(value: FormDataEntryValue | null): RetrievalMode {
  const candidate = String(value ?? "");
  return (RETRIEVAL_MODES as string[]).includes(candidate)
    ? (candidate as RetrievalMode)
    : "hybrid";
}

function readTopK(value: FormDataEntryValue | null): number {
  const candidate = Number(value);
  return (GROUNDED_TOP_K_CHOICES as readonly number[]).includes(candidate) ? candidate : 6;
}
