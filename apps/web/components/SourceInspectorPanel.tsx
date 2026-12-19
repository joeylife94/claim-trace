"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import type { DocumentPage, DocumentPageListResponse } from "@/lib/documents";
import { spanHref } from "@/lib/search";

const FETCH_TIMEOUT_MS = 10_000;

export type SourceSelection = {
  documentId: string;
  documentName: string;
  pageNumber: number;
  startChar: number;
  endChar: number;
  badgeLabel?: string;
  /** Server-verified quote fallback shown immediately if full-page fetch lags or fails. */
  fallbackQuote?: string;
  /** Monotonic click counter so clicking the same citation re-centers scroll. */
  requestKey?: number;
};

/**
 * Sticky split-pane original document viewer with exact Unicode code-point
 * character-range highlighting.
 *
 * Accepts SSR-preloaded `initialPagesByDoc` so the first highlighted source
 * renders immediately with zero loading flash. Subsequent documents are fetched
 * through the same-origin read-only proxy with an explicit timeout, retry
 * control, and verified quote fallback.
 */
export function SourceInspectorPanel({
  selection,
  initialPagesByDoc = {},
  emptyHint,
}: {
  selection: SourceSelection | null;
  initialPagesByDoc?: Record<string, DocumentPage[]>;
  emptyHint?: string;
}) {
  const panelRef = useRef<HTMLElement | null>(null);
  const markRef = useRef<HTMLElement | null>(null);
  const lastScrolledKeyRef = useRef<number>(0);

  const [pagesByDoc, setPagesByDoc] =
    useState<Record<string, DocumentPage[]>>(initialPagesByDoc);
  const [fetchError, setFetchError] = useState<{ docId: string; message: string } | null>(null);
  const [retrySeq, setRetrySeq] = useState(0);
  const [pageOverride, setPageOverride] = useState<{
    selectionKey: string;
    pageNumber: number;
  } | null>(null);

  const selectionKey = selection
    ? `${selection.documentId}:${selection.pageNumber}:${selection.startChar}:${selection.endChar}:${selection.requestKey ?? 0}`
    : "";

  const docId = selection?.documentId ?? null;
  const cachedPages = docId ? (pagesByDoc[docId] ?? initialPagesByDoc[docId]) : undefined;

  useEffect(() => {
    if (!docId || cachedPages !== undefined) {
      return;
    }

    const controller = new AbortController();
    const timer = window.setTimeout(() => controller.abort(), FETCH_TIMEOUT_MS);
    let cancelled = false;

    fetch(`/api/documents/${docId}/pages`, {
      headers: { Accept: "application/json" },
      cache: "no-store",
      signal: controller.signal,
    })
      .then(async (res) => {
        if (!res.ok) {
          throw new Error(`HTTP ${res.status}`);
        }
        return (await res.json()) as DocumentPageListResponse;
      })
      .then((data) => {
        if (cancelled) return;
        setPagesByDoc((prev) => ({ ...prev, [docId]: data.items }));
        setFetchError((prev) => (prev?.docId === docId ? null : prev));
      })
      .catch((err: unknown) => {
        if (cancelled) return;
        const timedOut = err instanceof Error && err.name === "AbortError";
        setFetchError({
          docId,
          message: timedOut
            ? "원문 페이지 응답이 지연되었습니다. 다시 불러오기를 누르거나 아래 인용문·문서 상세에서 확인하세요."
            : "원문 텍스트를 불러오는 중 오류가 발생했습니다. 다시 불러오기를 시도해 주세요.",
        });
      })
      .finally(() => {
        window.clearTimeout(timer);
      });

    return () => {
      cancelled = true;
      window.clearTimeout(timer);
      controller.abort();
    };
  }, [docId, cachedPages, retrySeq]);

  const pages = cachedPages ?? [];
  const activePageNumber =
    pageOverride?.selectionKey === selectionKey
      ? pageOverride.pageNumber
      : (selection?.pageNumber ?? 1);
  const error = docId && fetchError?.docId === docId ? fetchError.message : null;
  const loading = Boolean(docId && cachedPages === undefined && error === null);

  useEffect(() => {
    if (!selection || loading) return;
    if (selection.pageNumber !== activePageNumber) return;
    const node = markRef.current;
    if (node) {
      node.scrollIntoView({ behavior: "smooth", block: "center" });
    }
  }, [selection, selectionKey, activePageNumber, loading, pages.length]);

  // On narrow/mobile viewports where the inspector stacks below the main column,
  // scroll the viewer into view when the user explicitly clicks a citation tag.
  useEffect(() => {
    const reqKey = selection?.requestKey ?? 0;
    if (!selection || reqKey <= 1 || reqKey === lastScrolledKeyRef.current) return;
    lastScrolledKeyRef.current = reqKey;
    if (typeof window !== "undefined" && window.innerWidth <= 980) {
      panelRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }, [selection]);

  // Never silently substitute pages[0] when the requested page number is absent
  // from the loaded slice (e.g. long documents beyond page 200).
  const currentPage = pages.find((page) => page.page_number === activePageNumber) ?? null;

  const isHighlightedPage =
    selection !== null && currentPage !== null && currentPage.page_number === selection.pageNumber;
  const isManualDifferentPage =
    selection !== null && currentPage !== null && currentPage.page_number !== selection.pageNumber;

  function handleRetry() {
    if (!docId) return;
    setFetchError(null);
    setRetrySeq((seq) => seq + 1);
  }

  return (
    <aside
      ref={panelRef}
      className="panel source-inspector"
      aria-labelledby="source-inspector-heading"
    >
      <div className="panel-header">
        <h2 id="source-inspector-heading">원문 검증 뷰어</h2>
        {selection && (
          <span className="badge" data-tone="ok">
            {selection.badgeLabel ?? `${selection.pageNumber}p`}
          </span>
        )}
      </div>

      {!selection ? (
        <div className="inspector-empty">
          <p className="inspector-empty-title">원클릭 원문 위치 하이라이트</p>
          <p className="meta">
            {emptyHint ??
              "답변의 [EV-xxx] 근거 태그나 매칭 구간 버튼을 클릭하면, 해당 특허 원문 페이지가 열리고 정확한 문장 구간이 하이라이트됩니다."}
          </p>
        </div>
      ) : (
        <>
          <p className="inspector-doc-name" title={selection.documentName}>
            {selection.documentName}
          </p>

          <div className="inspector-meta-row">
            <span className="meta">
              {isManualDifferentPage ? (
                <>
                  열람 중: <strong>{currentPage.page_number}페이지</strong> · 선택 인용:{" "}
                  {selection.pageNumber}페이지{" "}
                  <code>{`${selection.startChar}–${selection.endChar}`}</code>
                </>
              ) : (
                <>
                  {selection.pageNumber}페이지 · 문자 구간{" "}
                  <code>{`${selection.startChar}–${selection.endChar}`}</code>
                </>
              )}
            </span>
            <Link
              href={spanHref({
                document_id: selection.documentId,
                page_number: selection.pageNumber,
                start_char: selection.startChar,
                end_char: selection.endChar,
              })}
              className="inspector-open-link"
            >
              문서 상세에서 열기 →
            </Link>
          </div>

          {isManualDifferentPage && (
            <div className="inspector-viewing-banner" role="status">
              <span className="meta" style={{ margin: 0 }}>
                선택된 인용 구간은 {selection.pageNumber}페이지에 있습니다.
              </span>
              <button
                type="button"
                onClick={() => setPageOverride(null)}
              >
                인용 페이지({selection.pageNumber}p)로 돌아가기
              </button>
            </div>
          )}

          {pages.length > 1 && (
            <nav className="page-tabs" aria-label="원문 페이지 선택">
              {pages.map((page) => (
                <button
                  key={page.id}
                  type="button"
                  onClick={() =>
                    setPageOverride({ selectionKey, pageNumber: page.page_number })
                  }
                  data-active={page.page_number === currentPage?.page_number}
                >
                  {page.page_number}p
                </button>
              ))}
            </nav>
          )}

          {loading ? (
            <div className="inspector-fallback-box">
              <p className="notice" role="status" style={{ marginTop: 0 }}>
                원문 전체 페이지를 불러오는 중입니다…
              </p>
              {selection.fallbackQuote && (
                <>
                  <p className="meta" style={{ marginTop: "0.75rem" }}>
                    먼저 확인 가능한 서버 검증 인용문:
                  </p>
                  <blockquote className="evidence-quote">{selection.fallbackQuote}</blockquote>
                </>
              )}
            </div>
          ) : error ? (
            <div className="inspector-fallback-box">
              <p className="notice" data-tone="error" style={{ marginTop: 0 }}>
                {error}
              </p>
              <div className="actions">
                <button type="button" onClick={handleRetry}>
                  원문 다시 불러오기
                </button>
              </div>
              {selection.fallbackQuote && (
                <>
                  <p className="meta" style={{ marginTop: "0.75rem" }}>
                    서버에 저장된 해당 구간 인용문:
                  </p>
                  <blockquote className="evidence-quote">{selection.fallbackQuote}</blockquote>
                </>
              )}
            </div>
          ) : currentPage ? (
            <pre className="page-text inspector-page-text">
              <InspectorHighlightedText
                text={currentPage.text}
                startChar={isHighlightedPage ? selection.startChar : null}
                endChar={isHighlightedPage ? selection.endChar : null}
                markRef={markRef}
              />
            </pre>
          ) : (
            <div className="inspector-fallback-box">
              <p className="notice" data-tone="warn" style={{ marginTop: 0 }}>
                요청한 {activePageNumber}페이지 텍스트를 현재 뷰어에서 찾을 수 없습니다. 문서 상세
                페이지에서 확인해 주세요.
              </p>
              {selection.fallbackQuote && (
                <blockquote className="evidence-quote">{selection.fallbackQuote}</blockquote>
              )}
            </div>
          )}
        </>
      )}
    </aside>
  );
}

/**
 * Slices using Unicode code points (`Array.from`) so offsets match Python
 * `str[start_char:end_char]` coordinates even when supplementary-plane
 * characters precede the cited span.
 */
function InspectorHighlightedText({
  text,
  startChar,
  endChar,
  markRef,
}: {
  text: string;
  startChar: number | null;
  endChar: number | null;
  markRef: React.RefObject<HTMLElement | null>;
}) {
  if (startChar === null || endChar === null || startChar < 0 || startChar >= endChar) {
    return <>{text}</>;
  }

  const codePoints = Array.from(text);
  if (endChar > codePoints.length) {
    return <>{text}</>;
  }

  return (
    <>
      {codePoints.slice(0, startChar).join("")}
      <mark ref={markRef} className="span-highlight span-highlight-strong">
        {codePoints.slice(startChar, endChar).join("")}
      </mark>
      {codePoints.slice(endChar).join("")}
    </>
  );
}
