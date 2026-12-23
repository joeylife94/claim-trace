"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { EnterpriseAddonBadges } from "@/components/EnterpriseAddonBadges";
import { SourceInspectorPanel, type SourceSelection } from "@/components/SourceInspectorPanel";
import type { GroundedAnswerState } from "@/lib/action-state";
import { claimTypeLabel, dependencyLabel } from "@/lib/claims";
import { scenarioHref, type DemoScenario } from "@/lib/demo";
import {
  formatDocumentOptionLabel,
  type DocumentPage,
  type DocumentRecord,
} from "@/lib/documents";
import {
  GROUNDED_TOP_K_CHOICES,
  MAX_QUESTION_LENGTH,
  buildAnswerStatusMessage,
  classifyGroundedErrorKo,
  evidenceSummary,
  evidenceSummaryKo,
  fallbackReasonLabelKo,
  findEvidence,
  insufficientExplanationKo,
  insufficientReasonLabel,
  insufficientReasonLabelKo,
  localizeGroundedWarningKo,
  partialReasonLabelKo,
  resolveAnswerStatus,
  type GroundedAnswer,
  type GroundedEvidence,
  type GroundedStatement,
} from "@/lib/grounded";
import {
  RETRIEVAL_MODES,
  formatRank,
  formatScore,
  modeLabel,
  spanHref,
  type RetrievalMode,
} from "@/lib/search";

function firstSelectionFromAnswer(answer: GroundedAnswer | null): SourceSelection | null {
  if (!answer) return null;
  const pool =
    answer.evidence.length > 0 ? answer.evidence : (answer.fallback_evidence ?? []);
  if (pool.length === 0) return null;
  const first = pool[0];
  const span = first.source_spans[0];
  if (!span) return null;
  return {
    documentId: span.locator.document_id,
    documentName: first.document_name,
    pageNumber: span.locator.page_number,
    startChar: span.locator.start_char,
    endChar: span.locator.end_char,
    badgeLabel: `${first.evidence_id} · 청구항 ${first.claim_number} · ${span.locator.page_number}p`,
    fallbackQuote: span.quote,
    requestKey: 1,
  };
}

function generationSourceBadge(answer: GroundedAnswer): {
  label: string;
  tone: "info" | "warn";
} {
  if (!answer.generation) {
    return { label: "검색 근거 없음 (모델 호출 생략)", tone: "warn" };
  }
  if (answer.generation.provider === "demo_preset_verified") {
    return { label: "사전 검증 예시 (즉시 응답)", tone: "warn" };
  }
  if (answer.generation.provider === "fake") {
    return { label: "테스트 응답 (fake provider)", tone: "warn" };
  }
  return { label: "실시간 로컬 AI 요약", tone: "info" };
}

/**
 * Evidence-grounded Q&A workspace with live split-pane source highlighting.
 *
 * State is explicitly synchronised to `routeKey` / `initialState` and every
 * async live query is guarded by an AbortController + monotonic request id so
 * scenario transitions, rapid clicks, back/forward navigation, and out-of-order
 * slow responses never overwrite the active scenario with stale state.
 */
export function GroundedAnswerPanel({
  routeKey = "",
  rawPresetParam = "",
  activePresetId = null,
  documents,
  initialState,
  initialPagesByDoc = {},
  demoMode = false,
  qaDisabled: initialQaDisabled = false,
  groundedPresets = [],
}: {
  routeKey?: string;
  rawPresetParam?: string;
  activePresetId?: string | null;
  documents: DocumentRecord[];
  initialState: GroundedAnswerState;
  initialPagesByDoc?: Record<string, DocumentPage[]>;
  demoMode?: boolean;
  qaDisabled?: boolean;
  groundedPresets?: DemoScenario[];
}) {
  const searchParams = useSearchParams();
  const urlPreset = searchParams.get("preset") ?? "";
  // Compare raw URL preset against SSR's rawPresetParam so unknown/stale
  // ?preset= values never deadlock on a permanent loading screen.
  const isRouteTransitioning = urlPreset !== rawPresetParam;

  const [state, setState] = useState<GroundedAnswerState>(initialState);
  const [questionInput, setQuestionInput] = useState(initialState.question);
  const [modeInput, setModeInput] = useState<RetrievalMode>(initialState.mode);
  const [documentInput, setDocumentInput] = useState(initialState.documentId);
  const [topKInput, setTopKInput] = useState<number>(initialState.topK);
  const [isPending, setIsPending] = useState(false);
  const [qaDisabled, setQaDisabled] = useState(initialQaDisabled);

  const [manualSelection, setManualSelection] = useState<{
    answerRef: GroundedAnswer | null;
    selection: SourceSelection;
  } | null>(null);
  const [clickSeq, setClickSeq] = useState(1);

  const abortRef = useRef<AbortController | null>(null);
  const activeRequestIdRef = useRef<number>(0);

  // Abort any in-flight query if the component unmounts, routeKey changes, or
  // browser Back/Forward updates URL query params before RSC completes.
  useEffect(() => {
    if (isRouteTransitioning) {
      abortRef.current?.abort();
      abortRef.current = null;
      activeRequestIdRef.current += 1;
    }
  }, [isRouteTransitioning]);

  useEffect(() => {
    const requestCounter = activeRequestIdRef;
    return () => {
      abortRef.current?.abort();
      abortRef.current = null;
      requestCounter.current += 1;
    };
  }, [routeKey]);

  const selection =
    manualSelection?.answerRef === state.answer
      ? manualSelection.selection
      : firstSelectionFromAnswer(state.answer);

  function openEvidenceSpan(evidence: GroundedEvidence, spanIndex = 0) {
    const span = evidence.source_spans[spanIndex] ?? evidence.source_spans[0];
    if (!span) return;
    const nextKey = clickSeq + 1;
    setClickSeq(nextKey);
    setManualSelection({
      answerRef: state.answer,
      selection: {
        documentId: span.locator.document_id,
        documentName: evidence.document_name,
        pageNumber: span.locator.page_number,
        startChar: span.locator.start_char,
        endChar: span.locator.end_char,
        badgeLabel: `${evidence.evidence_id} · 청구항 ${evidence.claim_number} · ${span.locator.page_number}p`,
        fallbackQuote: span.quote,
        requestKey: nextKey,
      },
    });
  }

  function handlePresetNavigate(scenarioId: string) {
    // Cancel any live in-flight request immediately before Next.js route transition.
    abortRef.current?.abort();
    abortRef.current = null;
    activeRequestIdRef.current += 1;
    setIsPending(false);
    // If clicking the already-selected preset after typing/submitting a custom
    // query, restore the preset's SSR initial state cleanly.
    if (scenarioId === activePresetId && state.question !== initialState.question) {
      setState(initialState);
      setQuestionInput(initialState.question);
      setModeInput(initialState.mode);
      setDocumentInput(initialState.documentId);
      setTopKInput(initialState.topK);
      setManualSelection(null);
    }
  }

  async function submitQuestion() {
    const trimmed = questionInput.trim();
    const echo = {
      question: questionInput,
      mode: modeInput,
      documentId: documentInput,
      topK: topKInput,
    };

    if (trimmed.length === 0) {
      setState({ status: "error", message: "질문을 입력해 주세요.", answer: null, ...echo });
      return;
    }
    if (questionInput.length > MAX_QUESTION_LENGTH) {
      setState({
        status: "error",
        message: `질문은 최대 ${MAX_QUESTION_LENGTH}자까지 입력할 수 있습니다.`,
        answer: null,
        ...echo,
      });
      return;
    }

    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;
    const requestId = activeRequestIdRef.current + 1;
    activeRequestIdRef.current = requestId;

    setIsPending(true);
    setManualSelection(null);

    try {
      const response = await fetch("/api/grounded/answers", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Accept: "application/json",
        },
        body: JSON.stringify({
          query: questionInput,
          mode: modeInput,
          top_k: topKInput,
          ...(documentInput ? { document_ids: [documentInput] } : {}),
        }),
        cache: "no-store",
        signal: controller.signal,
      });

      if (controller.signal.aborted || requestId !== activeRequestIdRef.current) {
        return;
      }

      if (!response.ok) {
        let errorCode: string | null = null;
        let detail: string | null = null;
        try {
          const errorBody = (await response.json()) as {
            detail?: string;
            error_code?: string;
          };
          if (typeof errorBody.error_code === "string") {
            errorCode = errorBody.error_code;
          }
          if (typeof errorBody.detail === "string" && errorBody.detail.trim()) {
            detail = errorBody.detail;
          }
        } catch {
          // Keep status-based message when response body is not JSON.
        }
        const classified = classifyGroundedErrorKo(response.status, errorCode, detail);
        if (classified.kind === "qa_disabled") {
          setQaDisabled(true);
        }
        setState({
          status: "error",
          errorKind: classified.kind,
          message: `${classified.label}: ${classified.message}`,
          answer: null,
          ...echo,
        });
        return;
      }

      const answer = (await response.json()) as GroundedAnswer;
      if (controller.signal.aborted || requestId !== activeRequestIdRef.current) {
        return;
      }

      const message = buildAnswerStatusMessage(answer);

      setState({ status: "answered", message, answer, ...echo });
    } catch (err: unknown) {
      if (controller.signal.aborted || requestId !== activeRequestIdRef.current) {
        return;
      }
      if (err instanceof Error && err.name === "AbortError") {
        return;
      }
      setState({
        status: "error",
        errorKind: "network",
        message:
          "네트워크 연결 오류: 질의 처리 중 서버 연결이 일시적으로 중단되었습니다. 문서 근거 부족이 아니라 네트워크 오류이므로 잠시 후 다시 시도해 주세요.",
        answer: null,
        ...echo,
      });
    } finally {
      if (requestId === activeRequestIdRef.current) {
        setIsPending(false);
        if (abortRef.current === controller) {
          abortRef.current = null;
        }
      }
    }
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void submitQuestion();
  }

  // Nothing on this page can select a citation when answers are off, so the
  // empty source viewer is left out.
  const showInspector = !(demoMode && qaDisabled);

  return (
    <div className={showInspector ? "workspace-split" : undefined}>
      <div className="workspace-main">
        {demoMode && groundedPresets.length > 0 && !qaDisabled && (
          <section className="panel" aria-labelledby="preset-strip-heading">
            <div className="panel-header">
              <h2 id="preset-strip-heading">사전 검증 예시 (즉시 체험)</h2>
              <span className="badge" data-tone="info">
                예시 응답 · 실 DB 원문 대조
              </span>
            </div>
            <div className="preset-pill-row">
              {groundedPresets.map((scenario) => {
                const isActive =
                  activePresetId !== null
                    ? activePresetId === scenario.id && state.question === scenario.query
                    : scenario.query === state.question;
                return (
                  <Link
                    key={scenario.id}
                    href={scenarioHref(scenario)}
                    prefetch={false}
                    onClick={() => handlePresetNavigate(scenario.id)}
                    className="preset-pill"
                    data-active={isActive}
                  >
                    <strong>{scenario.badge}</strong>
                    <span>{scenario.title}</span>
                  </Link>
                );
              })}
            </div>
          </section>
        )}

        {isRouteTransitioning ? (
          <section className="panel" aria-live="polite">
            <p className="notice" role="status" style={{ marginTop: 0 }}>
              선택한 시나리오 상태를 불러오는 중입니다…
            </p>
          </section>
        ) : (
          <>
            <section className="panel" aria-labelledby="ask-heading">
          <div className="panel-header">
            <h2 id="ask-heading">
              {demoMode
                ? qaDisabled
                  ? "AI 답변 기능 안내"
                  : "직접 질의 (로컬 온프레미스 AI 실시간 추론)"
                : "Ask a question"}
            </h2>
            {demoMode && (
              <span className="badge" data-tone={qaDisabled ? "warn" : "info"}>
                {qaDisabled ? "AI 답변 미제공" : "근거 태그 강제 연결"}
              </span>
            )}
          </div>

          {qaDisabled ? (
            <div className="hallucination-guard-box" role="status" data-qa-disabled="true">
              <p className="hallucination-guard-title">
                이 데모에서는 AI 답변 기능을 제공하지 않습니다
              </p>
              <p className="grounded-limitation">
                청구항 검색, 청구항 교차 비교, 원문 보기는 모두 이용할 수 있습니다.
              </p>
              <div className="badge-row" style={{ marginTop: "0.75rem" }}>
                <Link href="/search" className="secondary-button">
                  청구항 검색 열기
                </Link>
                <Link href="/compare" className="secondary-button">
                  청구항 교차 비교 열기
                </Link>
                <Link href="/documents" className="secondary-button">
                  탑재 문서 목록 보기
                </Link>
              </div>
            </div>
          ) : (
            <form onSubmit={handleSubmit} className="search-form">
            <label className="search-field">
              <span>{demoMode ? "질문 내용" : "Question"}</span>
              <input
                type="text"
                name="question"
                value={questionInput}
                onChange={(event) => setQuestionInput(event.target.value)}
                maxLength={MAX_QUESTION_LENGTH}
                placeholder="예: 배터리 모듈 간 온도 편차 임계치는 몇 도인가요?"
                autoComplete="off"
                required
              />
            </label>

            <div className="search-controls">
              <label className="search-field field-compact">
                <span>{demoMode ? "검색 방식" : "Mode"}</span>
                <select
                  name="mode"
                  value={modeInput}
                  onChange={(event) => setModeInput(event.target.value as RetrievalMode)}
                >
                  {RETRIEVAL_MODES.map((mode) => (
                    <option key={mode} value={mode}>
                      {mode}
                    </option>
                  ))}
                </select>
              </label>

              <label className="search-field">
                <span>{demoMode ? "대상 문서" : "Document"}</span>
                <select
                  name="documentId"
                  value={documentInput}
                  onChange={(event) => setDocumentInput(event.target.value)}
                >
                  <option value="">{demoMode ? "전체 탑재 문서" : "All documents"}</option>
                  {documents.map((document) => (
                    <option key={document.id} value={document.id}>
                      {formatDocumentOptionLabel(document, documents)}
                    </option>
                  ))}
                </select>
              </label>

              <label className="search-field field-compact">
                <span>{demoMode ? "참고 근거 수" : "Evidence"}</span>
                <select
                  name="topK"
                  value={String(topKInput)}
                  onChange={(event) => setTopKInput(Number(event.target.value))}
                >
                  {GROUNDED_TOP_K_CHOICES.map((choice) => (
                    <option key={choice} value={choice}>
                      {choice}
                    </option>
                  ))}
                </select>
              </label>

              <button type="submit" className="primary-button" disabled={isPending}>
                {isPending
                  ? demoMode
                    ? "로컬 AI 근거 검증 중…"
                    : "Answering…"
                  : demoMode
                    ? "직접 질의 실행"
                    : "Ask"}
              </button>
            </div>
          </form>
          )}

          {state.status !== "idle" && !qaDisabled && (
            <div
              className="notice"
              data-tone={
                state.status === "error"
                  ? "error"
                  : state.answer && resolveAnswerStatus(state.answer) !== "verified"
                    ? "warn"
                    : "info"
              }
              data-error-kind={state.errorKind ?? undefined}
              role="status"
            >
              <p style={{ margin: 0 }}>{state.message}</p>
              {state.status === "error" &&
                state.errorKind !== "qa_disabled" &&
                questionInput.trim().length > 0 && (
                  <button
                    type="button"
                    className="secondary-button"
                    style={{ marginTop: "0.5rem" }}
                    disabled={isPending}
                    onClick={() => void submitQuestion()}
                  >
                    {isPending ? "재시도 중..." : "같은 질문 다시 시도"}
                  </button>
                )}
            </div>
          )}
        </section>

            {state.answer && (
              <AnswerPanels
                answer={state.answer}
                demoMode={demoMode}
                selection={selection}
                onSelectEvidence={openEvidenceSpan}
              />
            )}
          </>
        )}

        {demoMode && (
          <section className="panel" aria-label="확장 기능 안내">
            <div className="panel-header">
              <h2>엔터프라이즈 확장 기능</h2>
            </div>
            <EnterpriseAddonBadges compact />
          </section>
        )}
      </div>

      {showInspector && (
        <SourceInspectorPanel
          selection={isRouteTransitioning ? null : selection}
          initialPagesByDoc={initialPagesByDoc}
          emptyHint="답변 문장의 [EV-xxx] 근거 태그를 클릭하면 해당 특허 원문 페이지가 열리고 정확한 문장 구간이 하이라이트됩니다."
        />
      )}
    </div>
  );
}

function AnswerPanels({
  answer,
  demoMode,
  selection,
  onSelectEvidence,
}: {
  answer: GroundedAnswer;
  demoMode: boolean;
  selection: SourceSelection | null;
  onSelectEvidence: (evidence: GroundedEvidence, spanIndex?: number) => void;
}) {
  const sourceBadge = generationSourceBadge(answer);
  const answerStatus = resolveAnswerStatus(answer);
  const fallbackEvidence = answer.fallback_evidence ?? [];
  const partialReasons = answer.partial_reasons ?? [];

  const statusBadge =
    answerStatus === "conflicting_evidence"
      ? {
          tone: "warn" as const,
          label: demoMode ? "청구항 간 내용 상충 · 답변 보류" : "Conflicting evidence",
        }
      : answerStatus === "insufficient_evidence"
        ? {
            tone: "warn" as const,
            label: demoMode
              ? insufficientReasonLabelKo(answer.insufficient_reason)
              : insufficientReasonLabel(answer.insufficient_reason),
          }
        : answerStatus === "evidence_only_fallback"
          ? {
              tone: "warn" as const,
              label: demoMode
                ? `자동 요약 보류 · ${fallbackReasonLabelKo(answer.fallback_reason)}`
                : "Evidence-only fallback",
            }
          : answerStatus === "partially_verified"
            ? {
                tone: "warn" as const,
                label: demoMode
                  ? "부분 요약 · 누락 항목 원문 대조 필수"
                  : "Partially verified",
              }
            : {
                tone: "info" as const,
                label: demoMode
                  ? "인용 위치 확인됨 · AI 요약 원문 대조 필요"
                  : "Citation coordinates verified · verify summary against source",
              };

  return (
    <>
      <section className="panel" aria-labelledby="answer-heading" data-answer-status={answerStatus}>
        <div className="panel-header">
          <h2 id="answer-heading">{demoMode ? "답변 및 근거 연결 결과" : "Answer"}</h2>
          <div className="badge-row">
            {demoMode && (
              <span className="badge" data-tone={sourceBadge.tone}>
                {sourceBadge.label}
              </span>
            )}
            <span className="badge" data-tone={statusBadge.tone} data-verification-badge="true">
              {statusBadge.label}
            </span>
          </div>
        </div>

        {(answerStatus === "verified" || answerStatus === "partially_verified") && demoMode && (
          <p className="verification-scope-note" data-verification-scope="true">
            <strong>검증 범위 안내:</strong> 서버는 각 <code>[EV-xxx]</code> 태그가 실제 저장된
            원문 페이지·문자 구간을 가리킴과 기본 수치·문서 경계 일관성을 확인했습니다. 다만 AI
            요약 문장의 최종 기술적·법률적 정확성은 자동 보증되지 않으므로 연결된 원문 청구항을
            직접 대조해 확인하세요.
          </p>
        )}

        {answerStatus === "conflicting_evidence" && (
          <div className="hallucination-guard-box" role="region" aria-label="근거 상충 보류 안내">
            <p className="hallucination-guard-title">
              {demoMode
                ? "검색된 청구항 간 내용 상충 — 단정적 결론 대신 답변을 보류했습니다"
                : "Conflicting evidence — answer withheld"}
            </p>
            <p className="grounded-limitation">
              {demoMode
                ? insufficientExplanationKo("conflicting_evidence", answer.retrieval)
                : limitationSentence(answer)}
            </p>
            {demoMode && (
              <p className="meta" style={{ marginTop: "0.4rem" }}>
                서로 상충되는 근거가 존재하는 경우 ClaimTrace는 임의로 한쪽 결론을 선택하지 않고
                단정적 문장을 출력하지 않습니다.
              </p>
            )}
          </div>
        )}

        {answerStatus === "insufficient_evidence" && (
          <div className="hallucination-guard-box" role="region" aria-label="근거 부족 보류 안내">
            <p className="hallucination-guard-title">
              {demoMode
                ? "근거 부족으로 답변 보류 — 문서에 없는 내용은 추측하지 않습니다"
                : "Insufficient evidence"}
            </p>
            <p className="grounded-limitation">
              {demoMode
                ? insufficientExplanationKo(answer.insufficient_reason, answer.retrieval)
                : limitationSentence(answer)}
            </p>
            {demoMode && (
              <p className="meta" style={{ marginTop: "0.4rem" }}>
                ClaimTrace는 서버가 발급한 원문 근거(<code>EV-xxx</code>)에 연결되지 않는 문장은
                출력 단계에서 차단합니다. 근거가 불충분하면 수치를 추측하는 대신 보류 사유(
                <strong>{insufficientReasonLabelKo(answer.insufficient_reason)}</strong>)를
                명시합니다.
              </p>
            )}
          </div>
        )}

        {answerStatus === "evidence_only_fallback" && (
          <div
            className="hallucination-guard-box"
            role="region"
            aria-label="생성 답변 검증 실패 및 원문 직접 확인 안내"
          >
            <p className="hallucination-guard-title">
              {demoMode
                ? "자동 요약 보류 — 검색된 원문 근거를 직접 확인하세요"
                : "Generated summary withheld — review retrieved evidence directly"}
            </p>
            <p className="grounded-limitation">{answer.answer}</p>
            <p className="meta" style={{ marginTop: "0.4rem" }}>
              차단 사유: <strong>{fallbackReasonLabelKo(answer.fallback_reason)}</strong> ·
              신뢰성이 확인되지 않은 AI 설명을 정상 답변으로 표시하지 않기 위해 자동 요약을
              제거하고, 아래 검색된 원문 청구항을 문서별로 구분해 제공합니다.
            </p>
          </div>
        )}

        {answerStatus === "partially_verified" && (
          <div
            className="hallucination-guard-box"
            role="region"
            aria-label="부분 검증 답변 안내"
          >
            <p className="hallucination-guard-title">
              {demoMode
                ? "부분 검증 답변 — 질문의 일부 항목이 요약에서 생략되었을 수 있습니다"
                : "Partial answer — check cited claims for omitted details"}
            </p>
            {answer.insufficient_evidence && (
              <p className="grounded-limitation">
                {demoMode
                  ? insufficientExplanationKo(answer.insufficient_reason, answer.retrieval)
                  : limitationSentence(answer)}
              </p>
            )}
            {partialReasons.length > 0 && (
              <ul className="grounded-warnings" style={{ marginTop: "0.35rem" }}>
                {partialReasons.map((reason) => (
                  <li key={reason}>{partialReasonLabelKo(reason)}</li>
                ))}
              </ul>
            )}
          </div>
        )}

        {(answerStatus === "verified" || answerStatus === "partially_verified") &&
          (answer.statements.length > 0 ? (
            <>
              <ol className="grounded-statements">
                {answer.statements.map((statement, index) => (
                  <StatementItem
                    key={`${index}-${statement.evidence_ids.join(",")}`}
                    statement={statement}
                    evidence={answer.evidence}
                    selection={selection}
                    onSelectEvidence={onSelectEvidence}
                  />
                ))}
              </ol>
              {demoMode && (
                <p className="meta" style={{ marginTop: "0.75rem" }}>
                  ※ <code>EV-xxx</code>는 이번 질의에만 부여되는 임시 번호입니다. 동료와 공유할 때는
                  함께 표시된 <strong>문서명 · 청구항 번호 · 페이지 구간</strong>을 기준으로 참조하세요.
                </p>
              )}
            </>
          ) : (
            <p className="meta">인용 근거에 연결된 문장이 반환되지 않았습니다.</p>
          ))}

        {answer.warnings.length > 0 && (
          <ul className="grounded-warnings">
            {answer.warnings.map((warning) => (
              <li key={warning}>{demoMode ? localizeGroundedWarningKo(warning) : warning}</li>
            ))}
          </ul>
        )}

        <RunSummary answer={answer} demoMode={demoMode} />
      </section>

      {answer.evidence.length > 0 &&
        answerStatus !== "insufficient_evidence" &&
        answerStatus !== "conflicting_evidence" && (
        <section className="panel" aria-labelledby="evidence-heading">
          <div className="panel-header">
            <h2 id="evidence-heading">
              {demoMode ? "인용된 원문 근거 목록" : "Cited evidence"}
            </h2>
            <span className="status-value">
              {demoMode
                ? `총 ${answer.evidence.length}개 청구항`
                : `${answer.evidence.length} claim${answer.evidence.length === 1 ? "" : "s"}`}
            </span>
          </div>
          <ol className="claim-list">
            {answer.evidence.map((evidence) => (
              <EvidenceItem
                key={evidence.evidence_id}
                evidence={evidence}
                demoMode={demoMode}
                selection={selection}
                onSelectEvidence={onSelectEvidence}
              />
            ))}
          </ol>
        </section>
      )}

      {fallbackEvidence.length > 0 && (
        <FallbackEvidencePanel
          items={fallbackEvidence}
          isPrimaryFallback={answerStatus === "evidence_only_fallback"}
          demoMode={demoMode}
          selection={selection}
          onSelectEvidence={onSelectEvidence}
        />
      )}
    </>
  );
}

function FallbackEvidencePanel({
  items,
  isPrimaryFallback,
  demoMode,
  selection,
  onSelectEvidence,
}: {
  items: GroundedEvidence[];
  isPrimaryFallback: boolean;
  demoMode: boolean;
  selection: SourceSelection | null;
  onSelectEvidence: (evidence: GroundedEvidence, spanIndex?: number) => void;
}) {
  const grouped = new Map<string, { documentName: string; entries: GroundedEvidence[] }>();
  for (const item of items) {
    const existing = grouped.get(item.document_id);
    if (existing) {
      existing.entries.push(item);
    } else {
      grouped.set(item.document_id, { documentName: item.document_name, entries: [item] });
    }
  }

  return (
    <section
      className="panel"
      aria-labelledby="fallback-evidence-heading"
      data-fallback-evidence="true"
    >
      <div className="panel-header">
        <h2 id="fallback-evidence-heading">
          {isPrimaryFallback
            ? demoMode
              ? "문서별 검색 원문 근거 (직접 확인용)"
              : "Retrieved source evidence by document"
            : demoMode
              ? "추가 검색된 문서 원문 근거 (비교 확인용)"
              : "Additional retrieved document evidence"}
        </h2>
        <span className="status-value">
          {grouped.size}개 문서 · {items.length}개 청구항
        </span>
      </div>
      <p className="meta" style={{ marginBottom: "0.75rem" }}>
        AI 생성 문장이 아니라 실제 DB에 저장된 원문 청구항입니다. 각 원문 보기 버튼을 누르면
        우측 뷰어에서 해당 페이지와 문자 구간이 즉시 강조됩니다.
      </p>
      {Array.from(grouped.entries()).map(([docId, group]) => (
        <div key={docId} style={{ marginBottom: "1rem" }}>
          <h3 style={{ fontSize: "0.95rem", margin: "0 0 0.5rem" }}>{group.documentName}</h3>
          <ol className="claim-list">
            {group.entries.map((evidence) => (
              <EvidenceItem
                key={`${docId}-${evidence.evidence_id}`}
                evidence={evidence}
                demoMode={demoMode}
                selection={selection}
                onSelectEvidence={onSelectEvidence}
              />
            ))}
          </ol>
        </div>
      ))}
    </section>
  );
}

function limitationSentence(answer: GroundedAnswer): string {
  return answer.answer.split("\n")[0] ?? "";
}

function StatementItem({
  statement,
  evidence,
  selection,
  onSelectEvidence,
}: {
  statement: GroundedStatement;
  evidence: GroundedEvidence[];
  selection: SourceSelection | null;
  onSelectEvidence: (evidence: GroundedEvidence, spanIndex?: number) => void;
}) {
  return (
    <li className="grounded-statement">
      <p className="grounded-statement-text">{statement.text}</p>
      <div className="evidence-badges">
        {statement.evidence_ids.map((evidenceId) => {
          const entry = findEvidence(evidence, evidenceId);
          const firstSpan = entry?.source_spans[0]?.locator;
          const isActive =
            firstSpan !== undefined &&
            selection?.documentId === firstSpan.document_id &&
            selection?.pageNumber === firstSpan.page_number &&
            selection?.startChar === firstSpan.start_char &&
            selection?.endChar === firstSpan.end_char;
          return (
            <button
              key={evidenceId}
              type="button"
              className="evidence-badge evidence-badge-button"
              data-active={isActive}
              onClick={() => entry && onSelectEvidence(entry, 0)}
              title={
                entry
                  ? `${entry.document_name} · 청구항 ${entry.claim_number} 원문 하이라이트`
                  : "원문 근거 보기"
              }
            >
              <span>[{evidenceId}]</span>
              {entry && firstSpan && (
                <span className="meta">
                  {" "}
                  청구항 {entry.claim_number} · {firstSpan.page_number}p · 원문 보기
                </span>
              )}
            </button>
          );
        })}
      </div>
    </li>
  );
}

function EvidenceItem({
  evidence,
  demoMode,
  selection,
  onSelectEvidence,
}: {
  evidence: GroundedEvidence;
  demoMode: boolean;
  selection: SourceSelection | null;
  onSelectEvidence: (evidence: GroundedEvidence, spanIndex?: number) => void;
}) {
  const dependencies = dependencyLabel(evidence.depends_on);

  return (
    <li className="claim" id={evidence.evidence_id}>
      <div className="claim-header">
        <h3>
          {evidence.evidence_id} · 청구항 {evidence.claim_number}
        </h3>
        <span className="badge" data-claim-type={evidence.claim_type}>
          {claimTypeLabel(evidence.claim_type)}
        </span>
        <span className="meta">{evidence.document_name}</span>
      </div>

      <p className="claim-dependencies">{dependencies ?? "독립항 (명시적 종속 참조 없음)"}</p>

      {evidence.source_spans.map((span) => (
        <blockquote
          key={`${span.locator.page_number}-${span.locator.start_char}`}
          className="evidence-quote"
        >
          {span.quote}
        </blockquote>
      ))}

      <dl className="rank-facts">
        <RankFact
          label="의미 검색"
          rank={formatRank(evidence.dense_rank)}
          score={formatScore(evidence.dense_score)}
        />
        <RankFact
          label="어휘 검색"
          rank={formatRank(evidence.lexical_rank)}
          score={formatScore(evidence.lexical_score)}
        />
        <RankFact
          label="통합 점수"
          rank={formatRank(evidence.fused_rank)}
          score={evidence.fused_score.toFixed(5)}
        />
      </dl>

      <div className="claim-spans">
        {evidence.source_spans.map((span, index) => {
          const isActive =
            selection?.documentId === span.locator.document_id &&
            selection?.pageNumber === span.locator.page_number &&
            selection?.startChar === span.locator.start_char &&
            selection?.endChar === span.locator.end_char;
          return (
            <button
              key={`${span.locator.page_number}-${span.locator.start_char}-${span.locator.end_char}`}
              type="button"
              data-active={isActive}
              onClick={() => onSelectEvidence(evidence, index)}
              title="원문 검증 뷰어에서 정확한 구간 하이라이트"
            >
              {`원문 하이라이트 p${span.locator.page_number}:${span.locator.start_char}-${span.locator.end_char}`}
            </button>
          );
        })}
        {evidence.source_spans[0] && (
          <Link
            href={spanHref(evidence.source_spans[0].locator)}
            title={
              demoMode
                ? "문서 상세에서 이 원문 구간 열기"
                : "Open this span in the document's page text"
            }
          >
            {demoMode ? "문서 상세로 이동 →" : "Open source span →"}
          </Link>
        )}
        {evidence.crosses_pages && <span className="meta">페이지 경계 걸침</span>}
      </div>
    </li>
  );
}

function RankFact({ label, rank, score }: { label: string; rank: string; score: string }) {
  return (
    <div className="fact">
      <dt>{label}</dt>
      <dd>
        {rank} <span className="meta">{score}</span>
      </dd>
    </div>
  );
}

function RunSummary({ answer, demoMode }: { answer: GroundedAnswer; demoMode: boolean }) {
  const { retrieval, generation } = answer;
  const isPreset = generation?.provider === "demo_preset_verified";
  const isFake = generation?.provider === "fake";
  const engineLabel = !generation
    ? "모델 호출 생략 (검색 근거 0건)"
    : isPreset
      ? `사전 검증 예시 캐시 (실 DB 원문 검증 · ${generation.duration_seconds.toFixed(2)}s)`
      : isFake
        ? `테스트 응답 (${generation.provider}/${generation.model} · ${generation.duration_seconds.toFixed(2)}s)`
        : `로컬 AI ${generation.provider}/${generation.model} · ${generation.duration_seconds.toFixed(2)}s`;

  return (
    <p className="meta grounded-run-summary">
      {modeLabel(retrieval.mode, retrieval.profile.rrf_k)} ·{" "}
      {demoMode ? evidenceSummaryKo(retrieval) : evidenceSummary(retrieval)} · {engineLabel}
      {generation && !isPreset && generation.usage.total_tokens !== null && (
        <> · {generation.usage.total_tokens} tokens</>
      )}
      {generation && generation.attempts > 1 && ` · 재검증 ${generation.attempts}회`}
    </p>
  );
}
