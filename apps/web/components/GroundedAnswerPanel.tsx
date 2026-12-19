"use client";

import Link from "next/link";
import { useActionState, useState } from "react";
import { useFormStatus } from "react-dom";
import { askGroundedAction } from "@/app/grounded/actions";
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
  evidenceSummary,
  evidenceSummaryKo,
  findEvidence,
  insufficientExplanationKo,
  insufficientReasonLabel,
  insufficientReasonLabelKo,
  localizeGroundedWarningKo,
  type GroundedAnswer,
  type GroundedEvidence,
  type GroundedStatement,
} from "@/lib/grounded";
import { RETRIEVAL_MODES, formatRank, formatScore, modeLabel, spanHref } from "@/lib/search";

function AskButton({ demoMode }: { demoMode: boolean }) {
  const { pending } = useFormStatus();
  return (
    <button type="submit" className="primary-button" disabled={pending}>
      {pending
        ? demoMode
          ? "로컬 AI 근거 검증 중…"
          : "Answering…"
        : demoMode
          ? "직접 질의 실행"
          : "Ask"}
    </button>
  );
}

function firstSelectionFromAnswer(answer: GroundedAnswer | null): SourceSelection | null {
  if (!answer || answer.evidence.length === 0) return null;
  const first = answer.evidence[0];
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

/**
 * Evidence-grounded Q&A workspace with live split-pane source highlighting.
 *
 * Every statement carries server-issued opaque `[EV-xxx]` tags. Clicking any
 * tag immediately loads the exact document page in the source inspector and
 * highlights `[start_char, end_char)`. Plain text only — never HTML.
 */
export function GroundedAnswerPanel({
  documents,
  initialState,
  initialPagesByDoc = {},
  demoMode = false,
  groundedPresets = [],
}: {
  documents: DocumentRecord[];
  initialState: GroundedAnswerState;
  initialPagesByDoc?: Record<string, DocumentPage[]>;
  demoMode?: boolean;
  groundedPresets?: DemoScenario[];
}) {
  const [state, formAction] = useActionState<GroundedAnswerState, FormData>(
    askGroundedAction,
    initialState,
  );

  const [manualSelection, setManualSelection] = useState<{
    answerRef: GroundedAnswer | null;
    selection: SourceSelection;
  } | null>(null);
  const [clickSeq, setClickSeq] = useState(1);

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

  return (
    <div className="workspace-split">
      <div className="workspace-main">
        {demoMode && groundedPresets.length > 0 && (
          <section className="panel" aria-labelledby="preset-strip-heading">
            <div className="panel-header">
              <h2 id="preset-strip-heading">사전 검증 예시 (즉시 체험)</h2>
              <span className="badge" data-tone="ok">
                예시 응답 · 실 DB 원문 대조
              </span>
            </div>
            <div className="preset-pill-row">
              {groundedPresets.map((scenario) => (
                <Link
                  key={scenario.id}
                  href={scenarioHref(scenario)}
                  className="preset-pill"
                  data-active={scenario.query === state.question}
                >
                  <strong>{scenario.badge}</strong>
                  <span>{scenario.title}</span>
                </Link>
              ))}
            </div>
          </section>
        )}

        <section className="panel" aria-labelledby="ask-heading">
          <div className="panel-header">
            <h2 id="ask-heading">
              {demoMode ? "직접 질의 (로컬 온프레미스 AI 실시간 추론)" : "Ask a question"}
            </h2>
            {demoMode && (
              <span className="badge" data-tone="ok">
                미인용 문장 차단
              </span>
            )}
          </div>

          <form action={formAction} className="search-form">
            <label className="search-field">
              <span>{demoMode ? "질문 내용" : "Question"}</span>
              <input
                type="text"
                name="question"
                key={state.question}
                defaultValue={state.question}
                maxLength={MAX_QUESTION_LENGTH}
                placeholder="예: 배터리 모듈 간 온도 편차 임계치는 몇 도인가요?"
                autoComplete="off"
                required
              />
            </label>

            <div className="search-controls">
              <label className="search-field field-compact">
                <span>{demoMode ? "검색 방식" : "Mode"}</span>
                <select name="mode" defaultValue={state.mode}>
                  {RETRIEVAL_MODES.map((mode) => (
                    <option key={mode} value={mode}>
                      {mode}
                    </option>
                  ))}
                </select>
              </label>

              <label className="search-field">
                <span>{demoMode ? "대상 문서" : "Document"}</span>
                <select name="documentId" defaultValue={state.documentId}>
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
                <select name="topK" defaultValue={String(state.topK)}>
                  {GROUNDED_TOP_K_CHOICES.map((choice) => (
                    <option key={choice} value={choice}>
                      {choice}
                    </option>
                  ))}
                </select>
              </label>

              <AskButton demoMode={demoMode} />
            </div>
          </form>

          {state.status !== "idle" && (
            <p
              className="notice"
              data-tone={
                state.status === "error"
                  ? "error"
                  : state.answer?.insufficient_evidence
                    ? "warn"
                    : "success"
              }
              role="status"
            >
              {state.message}
            </p>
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

        {demoMode && (
          <section className="panel" aria-label="확장 기능 안내">
            <div className="panel-header">
              <h2>엔터프라이즈 확장 기능</h2>
            </div>
            <EnterpriseAddonBadges compact />
          </section>
        )}
      </div>

      <SourceInspectorPanel
        selection={selection}
        initialPagesByDoc={initialPagesByDoc}
        emptyHint="답변 문장의 [EV-xxx] 근거 태그를 클릭하면 해당 특허 원문 페이지가 열리고 정확한 문장 구간이 하이라이트됩니다."
      />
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
  const isPresetCache = answer.generation?.provider === "demo_preset_verified";

  return (
    <>
      <section className="panel" aria-labelledby="answer-heading">
        <div className="panel-header">
          <h2 id="answer-heading">{demoMode ? "답변 및 근거 연결 결과" : "Answer"}</h2>
          <div className="badge-row">
            {demoMode && (
              <span className="badge" data-tone={isPresetCache ? "warn" : "ok"}>
                {isPresetCache ? "사전 검증 예시 (즉시 응답)" : "실시간 로컬 AI 생성"}
              </span>
            )}
            {answer.insufficient_evidence ? (
              <span className="badge" data-tone="warn">
                {demoMode
                  ? insufficientReasonLabelKo(answer.insufficient_reason)
                  : insufficientReasonLabel(answer.insufficient_reason)}
              </span>
            ) : (
              <span className="badge" data-tone="ok">
                {demoMode ? "인용 위치 연결 완료 · 원문 직접 확인 권장" : "Citations resolved"}
              </span>
            )}
          </div>
        </div>

        {answer.insufficient_evidence && (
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
                출력 단계에서 차단합니다. 근거가 불충분하면 그럴듯한 수치를 지어내는 대신 보류
                상태(<code>{answer.insufficient_reason ?? "insufficient_evidence"}</code>)를 명시합니다.
              </p>
            )}
          </div>
        )}

        {answer.statements.length > 0 ? (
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
          !answer.insufficient_evidence && (
            <p className="meta">검증된 근거 문장이 반환되지 않았습니다.</p>
          )
        )}

        {answer.warnings.length > 0 && (
          <ul className="grounded-warnings">
            {answer.warnings.map((warning) => (
              <li key={warning}>{demoMode ? localizeGroundedWarningKo(warning) : warning}</li>
            ))}
          </ul>
        )}

        <RunSummary answer={answer} demoMode={demoMode} />
      </section>

      {answer.evidence.length > 0 && (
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
                selection={selection}
                onSelectEvidence={onSelectEvidence}
              />
            ))}
          </ol>
        </section>
      )}
    </>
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
  selection,
  onSelectEvidence,
}: {
  evidence: GroundedEvidence;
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
          <Link href={spanHref(evidence.source_spans[0].locator)}>문서 상세로 이동 →</Link>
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
  const engineLabel = !generation
    ? "모델 호출 생략 (검색 근거 0건)"
    : isPreset
      ? `사전 검증 예시 캐시 (실 DB 원문 검증 · ${generation.duration_seconds.toFixed(2)}s)`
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
