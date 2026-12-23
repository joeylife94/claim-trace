"use client";

import Link from "next/link";
import { useActionState } from "react";
import { useFormStatus } from "react-dom";
import { searchClaimsAction } from "@/app/search/actions";
import { INITIAL_SEARCH_STATE, type SearchClaimsState } from "@/lib/action-state";
import { claimTypeLabel, dependencyLabel } from "@/lib/claims";
import { formatDocumentOptionLabel, type DocumentRecord } from "@/lib/documents";
import {
  MAX_QUERY_LENGTH,
  RETRIEVAL_MODES,
  TOP_K_CHOICES,
  formatRank,
  formatScore,
  modeLabel,
  spanHref,
  type ClaimSearchResponse,
  type ClaimSearchResult,
} from "@/lib/search";

function SearchButton({ demoMode }: { demoMode: boolean }) {
  const { pending } = useFormStatus();
  return (
    <button type="submit" className={demoMode ? "primary-button" : undefined} disabled={pending}>
      {pending ? (demoMode ? "검색 중…" : "Searching…") : demoMode ? "청구항 검색" : "Search"}
    </button>
  );
}

/**
 * Claim search over the indexed corpus.
 *
 * Ranking metadata is shown per channel rather than reduced to one number,
 * because "why did this come back?" is the question a reviewer actually asks.
 */
export function SearchPanel({
  documents,
  initialDocumentId,
  demoMode = false,
}: {
  documents: DocumentRecord[];
  initialDocumentId: string;
  demoMode?: boolean;
}) {
  const [state, formAction] = useActionState<SearchClaimsState, FormData>(searchClaimsAction, {
    ...INITIAL_SEARCH_STATE,
    documentId: initialDocumentId,
  });

  return (
    <>
      <section className="panel" aria-labelledby="search-heading">
        <div className="panel-header">
          <h2 id="search-heading">{demoMode ? "검색 조건" : "Search claims"}</h2>
        </div>

        <form action={formAction} className="search-form">
          <label className="search-field">
            <span>{demoMode ? "검색어" : "Query"}</span>
            <input
              type="text"
              name="query"
              defaultValue={state.query}
              maxLength={MAX_QUERY_LENGTH}
              placeholder={demoMode ? "예: 배터리 냉각, 복합 가스 센서, 격리 차단 릴레이" : "센서 데이터를 수집하는 통신 장치"}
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
              <span>{demoMode ? "결과 수" : "Results"}</span>
              <select name="topK" defaultValue={String(state.topK)}>
                {TOP_K_CHOICES.map((choice) => (
                  <option key={choice} value={choice}>
                    {choice}
                  </option>
                ))}
              </select>
            </label>

            <SearchButton demoMode={demoMode} />
          </div>
        </form>

        {state.status !== "idle" && (
          <p
            className="notice"
            data-tone={state.status === "error" ? "error" : "success"}
            role="status"
          >
            {state.message}
          </p>
        )}

        {state.response && <ProfileSummary response={state.response} demoMode={demoMode} />}
      </section>

      {state.response && state.response.results.length > 0 && (
        <section className="panel" aria-labelledby="results-heading">
          <div className="panel-header">
            <h2 id="results-heading">{demoMode ? "검색 결과" : "Results"}</h2>
            <span className="status-value">
              {demoMode
                ? `총 ${state.response.result_count}건`
                : `${state.response.result_count} claim${state.response.result_count === 1 ? "" : "s"}`}
            </span>
          </div>

          <ol className="claim-list">
            {state.response.results.map((result) => (
              <ResultItem
                key={`${result.document_id}-${result.claim_number}`}
                result={result}
                demoMode={demoMode}
              />
            ))}
          </ol>
        </section>
      )}

      {state.status === "results" &&
        state.response &&
        state.response.results.length === 0 &&
        state.response.searched_index_run_count > 0 && (
          <section className="panel">
            <p className="meta">
              {demoMode
                ? "일치하는 청구항을 찾지 못했습니다. 검색 방식을 hybrid로 두거나 다른 기술 용어로 시도해 보세요."
                : "Nothing matched. Lexical search finds wording; dense search finds meaning. Try `hybrid`, or different terminology."}
            </p>
          </section>
        )}
    </>
  );
}

function ProfileSummary({
  response,
  demoMode,
}: {
  response: ClaimSearchResponse;
  demoMode: boolean;
}) {
  const { profile } = response;
  if (demoMode) {
    return (
      <p className="meta">
        {modeLabel(response.mode, profile.rrf_k)} · 색인 문서 {response.searched_index_run_count}건
        검색 · 의미 후보 {response.dense_candidate_count}건 / 어휘 후보{" "}
        {response.lexical_candidate_count}건 ({profile.embedding_model})
      </p>
    );
  }
  return (
    <p className="meta">
      {modeLabel(response.mode, profile.rrf_k)} · {profile.embedding_model} ·{" "}
      {profile.embedding_dimension}d · {profile.lexical_strategy} ·{" "}
      {response.searched_index_run_count} indexed document
      {response.searched_index_run_count === 1 ? "" : "s"} · {response.dense_candidate_count} dense
      / {response.lexical_candidate_count} lexical candidates
    </p>
  );
}

function ResultItem({
  result,
  demoMode,
}: {
  result: ClaimSearchResult;
  demoMode: boolean;
}) {
  const dependencies = dependencyLabel(result.depends_on);

  return (
    <li className="claim">
      <div className="claim-header">
        <h3>
          #{result.fused_rank} · {demoMode ? `청구항 ${result.claim_number}` : `Claim ${result.claim_number}`}
        </h3>
        <span className="badge" data-claim-type={result.claim_type}>
          {claimTypeLabel(result.claim_type)}
        </span>
        <span className="meta">{result.document_filename}</span>
      </div>

      <p className="claim-dependencies">
        {dependencies ?? (demoMode ? "독립항 (명시적 종속 참조 없음)" : "No explicit dependency")}
      </p>
      <p className="claim-text">{result.text}</p>

      <dl className="rank-facts">
        <RankFact
          label={demoMode ? "의미 검색" : "Dense"}
          rank={formatRank(result.dense_rank)}
          score={formatScore(result.dense_score)}
        />
        <RankFact
          label={demoMode ? "어휘 검색" : "Lexical"}
          rank={formatRank(result.lexical_rank)}
          score={formatScore(result.lexical_score)}
        />
        <RankFact
          label={demoMode ? "통합 점수" : "Fused"}
          rank={formatRank(result.fused_rank)}
          score={result.fused_score.toFixed(5)}
        />
      </dl>

      <div className="claim-spans">
        {result.source_spans.map((span) => (
          <Link
            key={`${span.page_number}-${span.start_char}-${span.end_char}`}
            href={spanHref(span)}
            title={demoMode ? "문서 상세에서 이 원문 구간 열기" : "Open this span in the document's page text"}
          >
            {demoMode
              ? `원문 구간 보기 p${span.page_number}:${span.start_char}-${span.end_char}`
              : `p${span.page_number}:${span.start_char}-${span.end_char}`}
          </Link>
        ))}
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
