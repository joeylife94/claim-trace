"use client";

import { useActionState, useRef, useState } from "react";
import { useFormStatus } from "react-dom";
import { compareWorkspaceAction } from "@/app/compare/actions";
import { EnterpriseAddonBadges } from "@/components/EnterpriseAddonBadges";
import { SourceInspectorPanel, type SourceSelection } from "@/components/SourceInspectorPanel";
import type { CompareClaimsState } from "@/lib/action-state";
import { claimTypeLabel, dependencyLabel, type Claim, type ClaimSet } from "@/lib/claims";
import {
  COMPARE_TOP_K_CHOICES,
  type ClaimComparisonResponse,
  type ComparisonMatch,
} from "@/lib/compare";
import {
  formatDocumentOptionLabel,
  type DocumentPage,
  type DocumentRecord,
  type SourceLocator,
} from "@/lib/documents";
import { RETRIEVAL_MODES, formatRank, formatScore, modeLabel } from "@/lib/search";

function CompareSubmitButton() {
  const { pending } = useFormStatus();
  return (
    <button type="submit" className="primary-button" disabled={pending}>
      {pending ? "비교 분석 중…" : "청구항 교차 비교 실행"}
    </button>
  );
}

function firstSelectionFromResult(
  result: ClaimComparisonResponse | null,
  documentNames: Map<string, string>,
): SourceSelection | null {
  if (!result) return null;
  const firstMatch = result.matches[0];
  if (firstMatch && firstMatch.source_spans[0]) {
    const span = firstMatch.source_spans[0];
    return {
      documentId: span.document_id,
      documentName: documentNames.get(span.document_id) ?? "참조 특허 문서",
      pageNumber: span.page_number,
      startChar: span.start_char,
      endChar: span.end_char,
      badgeLabel: `참조 청구항 ${firstMatch.claim_number} · ${span.page_number}p`,
      fallbackQuote: firstMatch.text,
      requestKey: 1,
    };
  }
  const targetSpan = result.target.source_spans[0];
  if (targetSpan) {
    return {
      documentId: targetSpan.document_id,
      documentName: documentNames.get(targetSpan.document_id) ?? "기준 특허 문서",
      pageNumber: targetSpan.page_number,
      startChar: targetSpan.start_char,
      endChar: targetSpan.end_char,
      badgeLabel: `기준 청구항 ${result.target.claim_number} · ${targetSpan.page_number}p`,
      fallbackQuote: result.target.text,
      requestKey: 1,
    };
  }
  return null;
}

export function CompareWorkspace({
  documents,
  initialState,
  initialTargetClaims,
  initialPagesByDoc = {},
  demoMode,
}: {
  documents: DocumentRecord[];
  initialState: CompareClaimsState;
  initialTargetClaims: Claim[];
  initialPagesByDoc?: Record<string, DocumentPage[]>;
  demoMode: boolean;
}) {
  const [state, formAction] = useActionState<CompareClaimsState, FormData>(
    compareWorkspaceAction,
    initialState,
  );

  const documentNames = new Map(documents.map((doc) => [doc.id, doc.original_filename]));

  const [selectedTargetDoc, setSelectedTargetDoc] = useState(state.targetDocumentId);
  const [selectedRefDoc, setSelectedRefDoc] = useState(state.referenceDocumentId);
  const [selectedClaimNum, setSelectedClaimNum] = useState(state.targetClaimNumber);
  const [targetClaims, setTargetClaims] = useState<Claim[]>(initialTargetClaims);
  const [claimsLoading, setClaimsLoading] = useState(false);

  const [manualSelection, setManualSelection] = useState<{
    resultRef: ClaimComparisonResponse | null;
    selection: SourceSelection;
  } | null>(null);
  const [clickSeq, setClickSeq] = useState(1);
  const claimsRequestRef = useRef(0);

  const selection =
    manualSelection?.resultRef === state.result
      ? manualSelection.selection
      : firstSelectionFromResult(state.result, documentNames);

  function handleTargetDocumentChange(nextDocId: string) {
    setSelectedTargetDoc(nextDocId);
    const reqId = claimsRequestRef.current + 1;
    claimsRequestRef.current = reqId;

    if (!nextDocId) {
      setTargetClaims([]);
      setClaimsLoading(false);
      return;
    }

    setClaimsLoading(true);
    fetch(`/api/documents/${nextDocId}/claims`, {
      headers: { Accept: "application/json" },
      cache: "no-store",
    })
      .then(async (res) => {
        if (!res.ok) return null;
        return (await res.json()) as ClaimSet;
      })
      .then((data) => {
        if (claimsRequestRef.current !== reqId) return;
        const nextClaims = data?.claims ?? [];
        setTargetClaims(nextClaims);
        if (nextClaims.length > 0) {
          setSelectedClaimNum(nextClaims[0].claim_number);
        }
        setClaimsLoading(false);
      })
      .catch(() => {
        if (claimsRequestRef.current !== reqId) return;
        setTargetClaims([]);
        setClaimsLoading(false);
      });
  }

  function openSpan(locator: SourceLocator, badgeLabel: string, fallbackQuote?: string) {
    const nextKey = clickSeq + 1;
    setClickSeq(nextKey);
    setManualSelection({
      resultRef: state.result,
      selection: {
        documentId: locator.document_id,
        documentName: documentNames.get(locator.document_id) ?? "특허 문서",
        pageNumber: locator.page_number,
        startChar: locator.start_char,
        endChar: locator.end_char,
        badgeLabel,
        fallbackQuote,
        requestKey: nextKey,
      },
    });
  }

  return (
    <div className="workspace-split">
      <div className="workspace-main">
        <section className="panel" aria-labelledby="compare-form-heading">
          <div className="panel-header">
            <h2 id="compare-form-heading">비교 대상 설정</h2>
            <span className="badge" data-tone="ok">
              단일 참조 문서 스코프 강제
            </span>
          </div>

          <form action={formAction} className="search-form">
            <div className="search-controls">
              <label className="search-field">
                <span>기준 특허 (Target)</span>
                <select
                  name="targetDocumentId"
                  value={selectedTargetDoc}
                  onChange={(event) => handleTargetDocumentChange(event.target.value)}
                  required
                >
                  <option value="">기준 문서를 선택하세요</option>
                  {documents.map((doc) => (
                    <option key={doc.id} value={doc.id}>
                      {formatDocumentOptionLabel(doc, documents)}
                    </option>
                  ))}
                </select>
              </label>

              <label className="search-field">
                <span>비교 참조 특허 (Reference)</span>
                <select
                  name="referenceDocumentId"
                  value={selectedRefDoc}
                  onChange={(event) => setSelectedRefDoc(event.target.value)}
                  required
                >
                  <option value="">참조 문서를 선택하세요</option>
                  {documents.map((doc) => (
                    <option key={doc.id} value={doc.id} disabled={doc.id === selectedTargetDoc}>
                      {formatDocumentOptionLabel(doc, documents)}
                    </option>
                  ))}
                </select>
              </label>
            </div>

            <div className="search-controls">
              <label className="search-field">
                <span>기준 청구항</span>
                <select
                  name="targetClaimNumber"
                  value={String(selectedClaimNum)}
                  onChange={(event) => setSelectedClaimNum(Number(event.target.value))}
                  disabled={claimsLoading}
                >
                  {targetClaims.length > 0 ? (
                    targetClaims.map((claim) => (
                      <option key={claim.claim_number} value={claim.claim_number}>
                        {`청구항 ${claim.claim_number} (${claimTypeLabel(claim.claim_type)}) — ${claim.text.slice(0, 36)}…`}
                      </option>
                    ))
                  ) : (
                    <option value={selectedClaimNum}>{`청구항 ${selectedClaimNum}`}</option>
                  )}
                </select>
              </label>

              <label className="search-field field-compact">
                <span>검색 채널</span>
                <select name="mode" defaultValue={state.mode}>
                  {RETRIEVAL_MODES.map((mode) => (
                    <option key={mode} value={mode}>
                      {mode}
                    </option>
                  ))}
                </select>
              </label>

              <label className="search-field field-compact">
                <span>상위 결과</span>
                <select name="topK" defaultValue={String(state.topK)}>
                  {COMPARE_TOP_K_CHOICES.map((choice) => (
                    <option key={choice} value={choice}>
                      {choice}건
                    </option>
                  ))}
                </select>
              </label>

              <CompareSubmitButton />
            </div>
          </form>

          {state.status !== "idle" && (
            <p
              className="notice"
              data-tone={
                state.status === "error"
                  ? "error"
                  : state.result?.no_correspondence_found
                    ? "warn"
                    : "success"
              }
              role="status"
            >
              {state.message}
            </p>
          )}
        </section>

        {state.result && (
          <ComparisonResultGrid
            result={state.result}
            documentNames={documentNames}
            selection={selection}
            onOpenSpan={openSpan}
          />
        )}

        {demoMode && (
          <section className="panel" aria-label="확장 기능 안내">
            <div className="panel-header">
              <h2>엔터프라이즈 확장 기능</h2>
            </div>
            <p className="meta" style={{ marginTop: 0 }}>
              비공개 온프레미스 구축 프로젝트에서 청구항 구성요소 단위 분해 비교 및 검토자 승인 이력
              영속 저장 기능을 함께 제공합니다.
            </p>
            <EnterpriseAddonBadges compact />
          </section>
        )}
      </div>

      <SourceInspectorPanel
        selection={selection}
        initialPagesByDoc={initialPagesByDoc}
        emptyHint="기준 청구항 또는 참조 문서 매칭 결과의 [원문 하이라이트] 버튼을 클릭하면, 해당 특허 원문 페이지와 정확한 문자 구간이 즉시 하이라이트됩니다."
      />
    </div>
  );
}

function ComparisonResultGrid({
  result,
  documentNames,
  selection,
  onOpenSpan,
}: {
  result: ClaimComparisonResponse;
  documentNames: Map<string, string>;
  selection: SourceSelection | null;
  onOpenSpan: (locator: SourceLocator, badgeLabel: string, fallbackQuote?: string) => void;
}) {
  const targetDocName = documentNames.get(result.target.document_id) ?? "기준 특허";
  const refDocName = documentNames.get(result.reference_document_id) ?? "참조 특허";
  const targetDeps = dependencyLabel(result.target.depends_on);

  return (
    <section className="panel" aria-labelledby="compare-results-heading">
      <div className="panel-header">
        <h2 id="compare-results-heading">청구항 나란히 대조 (Side-by-Side)</h2>
        <span className="status-value">
          {modeLabel(result.mode, result.profile.rrf_k)} · 대응 {result.match_count}건
        </span>
      </div>

      <div className="compare-grid">
        <article className="compare-card compare-card-target">
          <div className="claim-header">
            <span className="badge" data-claim-type="independent">
              기준 청구항 {result.target.claim_number}
            </span>
            <span className="badge">{claimTypeLabel(result.target.claim_type)}</span>
          </div>
          <p className="compare-doc-label">{targetDocName}</p>
          <p className="claim-dependencies">{targetDeps ?? "독립항 (명시적 종속 참조 없음)"}</p>
          <p className="claim-text">{result.target.text}</p>
          <div className="claim-spans">
            {result.target.source_spans.map((span) => {
              const isActive =
                selection?.documentId === span.document_id &&
                selection?.pageNumber === span.page_number &&
                selection?.startChar === span.start_char &&
                selection?.endChar === span.end_char;
              return (
                <button
                  key={`${span.page_number}-${span.start_char}-${span.end_char}`}
                  type="button"
                  data-active={isActive}
                  onClick={() =>
                    onOpenSpan(
                      span,
                      `기준 청구항 ${result.target.claim_number} · ${span.page_number}p`,
                      result.target.text,
                    )
                  }
                >
                  {`원문 하이라이트 p${span.page_number}:${span.start_char}-${span.end_char}`}
                </button>
              );
            })}
          </div>
        </article>

        <div className="compare-matches-column">
          <p className="compare-column-title">참조 특허 대응 청구항 ({refDocName})</p>

          {result.no_correspondence_found ? (
            <div className="grounded-limitation">
              <strong>
                {result.no_correspondence_reason === "reference_not_indexed"
                  ? "참조 문서 인덱스 미생성"
                  : "대응 청구항 없음"}
              </strong>
              <p className="meta" style={{ marginTop: "0.35rem" }}>
                {result.no_correspondence_reason === "reference_not_indexed"
                  ? "선택한 참조 문서가 아직 색인되지 않아 비교 검색을 수행할 수 없습니다."
                  : "지정한 참조 문서 내부에서 기준 청구항과 텍스트적으로 대응되는 청구항을 찾지 못했습니다. (법률적 비침해·신규성 판단이 아닌 텍스트 대응 부재 표시입니다.)"}
              </p>
            </div>
          ) : (
            <ol className="compare-match-list">
              {result.matches.map((match) => (
                <MatchCard
                  key={`${match.document_id}-${match.claim_number}`}
                  match={match}
                  selection={selection}
                  onOpenSpan={onOpenSpan}
                />
              ))}
            </ol>
          )}
        </div>
      </div>

      <p className="meta grounded-run-summary">
        점수 안내: 의미·어휘 유사도와 통합 점수(RRF)는 검토 우선순위를 좁히기 위한 후보 정렬 지표입니다.
        동일 점수·순위라도 구성요소 차이(예: 임계 온도, 밸브 방식 등)가 있을 수 있으므로, 양측 원문을 직접
        대조해 확인하세요. 침해·균등·무효·특허성 등 법률적 판단을 대체하지 않습니다.
      </p>
    </section>
  );
}

function MatchCard({
  match,
  selection,
  onOpenSpan,
}: {
  match: ComparisonMatch;
  selection: SourceSelection | null;
  onOpenSpan: (locator: SourceLocator, badgeLabel: string, fallbackQuote?: string) => void;
}) {
  const deps = dependencyLabel(match.depends_on);
  return (
    <li className="compare-card">
      <div className="claim-header">
        <h3>
          #{match.fused_rank} · 참조 청구항 {match.claim_number}
        </h3>
        <span className="badge" data-claim-type={match.claim_type}>
          {claimTypeLabel(match.claim_type)}
        </span>
      </div>
      <p className="claim-dependencies">{deps ?? "독립항 (명시적 종속 참조 없음)"}</p>
      <p className="claim-text">{match.text}</p>

      <dl className="rank-facts">
        <div className="fact">
          <dt>의미 검색</dt>
          <dd>
            {formatRank(match.dense_rank)} <span className="meta">{formatScore(match.dense_score)}</span>
          </dd>
        </div>
        <div className="fact">
          <dt>어휘 검색</dt>
          <dd>
            {formatRank(match.lexical_rank)}{" "}
            <span className="meta">{formatScore(match.lexical_score)}</span>
          </dd>
        </div>
        <div className="fact">
          <dt>통합 점수</dt>
          <dd>{match.fused_score.toFixed(5)}</dd>
        </div>
      </dl>

      <div className="claim-spans">
        {match.source_spans.map((span) => {
          const isActive =
            selection?.documentId === span.document_id &&
            selection?.pageNumber === span.page_number &&
            selection?.startChar === span.start_char &&
            selection?.endChar === span.end_char;
          return (
            <button
              key={`${span.page_number}-${span.start_char}-${span.end_char}`}
              type="button"
              data-active={isActive}
              onClick={() =>
                onOpenSpan(
                  span,
                  `참조 청구항 ${match.claim_number} · ${span.page_number}p`,
                  match.text,
                )
              }
            >
              {`원문 하이라이트 p${span.page_number}:${span.start_char}-${span.end_char}`}
            </button>
          );
        })}
      </div>
    </li>
  );
}
