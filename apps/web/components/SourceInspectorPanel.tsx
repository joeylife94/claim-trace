"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import type { DocumentPage, DocumentPageListResponse } from "@/lib/documents";
import { spanHref } from "@/lib/search";

export type SourceSelection = {
  documentId: string;
  documentName: string;
  pageNumber: number;
  startChar: number;
  endChar: number;
  badgeLabel?: string;
  /** Monotonic click counter so clicking the same citation re-centers scroll. */
  requestKey?: number;
};

/**
 * Sticky split-pane original document viewer with exact character-range
 * highlighting. Fetches stored page text through the read-only same-origin
 * proxy and highlights the exact half-open `[startChar, endChar)` interval.
 */
export function SourceInspectorPanel({
  selection,
  emptyHint,
}: {
  selection: SourceSelection | null;
  emptyHint?: string;
}) {
  const markRef = useRef<HTMLElement | null>(null);
  const [pagesByDoc, setPagesByDoc] = useState<Record<string, DocumentPage[]>>({});
  const [fetchError, setFetchError] = useState<{ docId: string; message: string } | null>(null);
  const [pageOverride, setPageOverride] = useState<{
    selectionKey: string;
    pageNumber: number;
  } | null>(null);

  const selectionKey = selection
    ? `${selection.documentId}:${selection.pageNumber}:${selection.startChar}:${selection.endChar}:${selection.requestKey ?? 0}`
    : "";

  const docId = selection?.documentId ?? null;
  const cachedPages = docId ? pagesByDoc[docId] : undefined;

  useEffect(() => {
    if (!docId || cachedPages !== undefined) {
      return;
    }

    let cancelled = false;
    fetch(`/api/documents/${docId}/pages`, {
      headers: { Accept: "application/json" },
      cache: "no-store",
    })
      .then(async (res) => {
        if (!res.ok) {
          throw new Error("원문 페이지를 불러오지 못했습니다.");
        }
        return (await res.json()) as DocumentPageListResponse;
      })
      .then((data) => {
        if (cancelled) return;
        setPagesByDoc((prev) => ({ ...prev, [docId]: data.items }));
        setFetchError((prev) => (prev?.docId === docId ? null : prev));
      })
      .catch(() => {
        if (cancelled) return;
        setFetchError({ docId, message: "원문 텍스트를 불러오는 중 오류가 발생했습니다." });
      });

    return () => {
      cancelled = true;
    };
  }, [docId, cachedPages]);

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

  const currentPage =
    pages.find((page) => page.page_number === activePageNumber) ?? pages[0] ?? null;

  const isHighlightedPage =
    selection !== null && currentPage !== null && currentPage.page_number === selection.pageNumber;

  return (
    <aside className="panel source-inspector" aria-labelledby="source-inspector-heading">
      <div className="panel-header">
        <h2 id="source-inspector-heading">원문 검증 뷰어</h2>
        {selection && (
          <span className="badge" data-tone="ok">
            {selection.badgeLabel ?? `p${selection.pageNumber}`}
          </span>
        )}
      </div>

      {!selection ? (
        <div className="inspector-empty">
          <p className="inspector-empty-title">원클릭 원문 위치 하이라이트</p>
          <p className="meta">
            {emptyHint ??
              "좌측 답변의 [EV-xxx] 근거 태그나 매칭 구간을 클릭하면, 해당 특허 원문 페이지로 즉시 이동해 정확한 문장을 하이라이트합니다."}
          </p>
        </div>
      ) : (
        <>
          <p className="inspector-doc-name" title={selection.documentName}>
            {selection.documentName}
          </p>

          <div className="inspector-meta-row">
            <span className="meta">
              {selection.pageNumber}페이지 · 문자 구간{" "}
              <code>{`${selection.startChar}–${selection.endChar}`}</code>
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
            <p className="notice" role="status">
              원문 페이지를 불러오는 중입니다…
            </p>
          ) : error ? (
            <p className="notice" data-tone="error">
              {error}
            </p>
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
            <p className="meta">표시할 페이지 텍스트가 없습니다.</p>
          )}
        </>
      )}
    </aside>
  );
}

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
  if (
    startChar === null ||
    endChar === null ||
    startChar < 0 ||
    startChar >= endChar ||
    endChar > text.length
  ) {
    return <>{text}</>;
  }

  return (
    <>
      {text.slice(0, startChar)}
      <mark ref={markRef} className="span-highlight span-highlight-strong">
        {text.slice(startChar, endChar)}
      </mark>
      {text.slice(endChar)}
    </>
  );
}
