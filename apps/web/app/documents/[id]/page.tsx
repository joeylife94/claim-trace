import Link from "next/link";
import { notFound } from "next/navigation";
import { ClaimIndexPanel } from "@/components/ClaimIndexPanel";
import { ClaimWorkspace } from "@/components/ClaimWorkspace";
import { EnterpriseAddonBadges } from "@/components/EnterpriseAddonBadges";
import type { PageHighlight } from "@/components/PageViewer";
import { PocCtaCard } from "@/components/PocCtaCard";
import { getClaims } from "@/lib/claims";
import { IS_DEMO_MODE, loadDemoPresets } from "@/lib/demo";
import { isQaDisabled } from "@/lib/qa";
import {
  formatBytes,
  formatTimestamp,
  getDocument,
  getDocumentPages,
} from "@/lib/documents";
import { getClaimIndex } from "@/lib/search";

export const dynamic = "force-dynamic";

export default async function DocumentDetailPage({
  params,
  searchParams,
}: {
  params: Promise<{ id: string }>;
  searchParams: Promise<{
    page?: string;
    start?: string;
    end?: string;
    review_error?: string;
  }>;
}) {
  const { id } = await params;
  const query = await searchParams;
  const [document, presets] = await Promise.all([getDocument(id), loadDemoPresets()]);

  if (document === null) {
    notFound();
  }

  const demoMode = IS_DEMO_MODE || Boolean(presets?.demo_mode);
  const qaDisabled = isQaDisabled();
  const completed = document.status === "completed";
  const [pages, claimSet, indexRun] = completed
    ? await Promise.all([
        getDocumentPages(id).then((response) => response.items),
        getClaims(id).catch(() => null),
        getClaimIndex(id).catch(() => null),
      ])
    : [[], null, null];

  const highlight = parseHighlight(query);
  const indexed = indexRun?.status === "completed";

  return (
    <>
      <main className={demoMode ? "main-wide" : undefined}>
        <p className="eyebrow">
          <Link href="/documents">{demoMode ? "사전 탑재 문서" : "Documents"}</Link> ·{" "}
          {demoMode ? "상세 및 원문 검증" : "Detail"}
        </p>
        <h1 className="document-title">{document.original_filename}</h1>

        {completed && (
          <nav className="context-links" aria-label="이 문서로 바로 실행">
            {!qaDisabled && (
              <Link href={`/grounded?document=${id}`} className="context-link-pill">
                이 문서로 근거 Q&A →
              </Link>
            )}
            <Link href={`/compare?target=${id}`} className="context-link-pill">
              다른 특허와 청구항 비교 →
            </Link>
            <Link href={`/search?document=${id}`} className="context-link-pill">
              이 문서 청구항 검색 →
            </Link>
          </nav>
        )}

        {query.review_error && (
          <p className="notice" data-tone="error" role="status">
            {query.review_error}
          </p>
        )}

        <section className="panel" aria-labelledby="ingestion-heading">
          <div className="panel-header">
            <h2 id="ingestion-heading">{demoMode ? "문서 요약 정보" : "Ingestion"}</h2>
            <span className="badge" data-status={document.status}>
              {document.status}
            </span>
          </div>

          <dl className="facts">
            <Fact label={demoMode ? "페이지" : "Pages"} value={document.page_count?.toString() ?? "—"} />
            <Fact
              label={demoMode ? "추출 문자 수" : "Characters"}
              value={document.extracted_character_count?.toLocaleString() ?? "—"}
            />
            <Fact label={demoMode ? "파일 크기" : "Size"} value={formatBytes(document.size_bytes)} />
            <Fact label={demoMode ? "등록 시각" : "Uploaded"} value={formatTimestamp(document.created_at)} />
            <Fact
              label={demoMode ? "텍스트 파서" : "Parser"}
              value={
                document.parser_name
                  ? `${document.parser_name} ${document.parser_version ?? ""}`.trim()
                  : "—"
              }
            />
            <Fact label="SHA-256" value={`${document.sha256.slice(0, 16)}…`} />
          </dl>

          {document.status === "failed" && (
            <p className="notice" data-tone="error">
              <strong>{document.error_code}</strong> — {document.error_message}
            </p>
          )}
        </section>

        <ClaimIndexPanel
          documentId={id}
          canIndex={claimSet?.result.status === "completed"}
          indexRun={indexRun}
          readOnly={demoMode}
        />

        {indexed && !demoMode && (
          <section className="panel" aria-labelledby="analysis-actions-heading">
            <div className="panel-header">
              <h2 id="analysis-actions-heading">Analyze this document</h2>
            </div>
            <div className="search-controls">
              <Link href={`/search?document=${id}`}>Search claims →</Link>
              <Link href={`/grounded?document=${id}`}>Ask grounded question →</Link>
              <Link href={`/compare?target=${id}`}>Compare against another document →</Link>
            </div>
          </section>
        )}

        <ClaimWorkspace
          documentId={id}
          documentCompleted={completed}
          pages={pages}
          claimSet={claimSet}
          initialHighlight={highlight}
          readOnly={demoMode}
        />

        {demoMode && (
          <>
            <section className="panel" aria-label="엔터프라이즈 확장 기능">
              <div className="panel-header">
                <h2>엔터프라이즈 확장 기능</h2>
              </div>
              <EnterpriseAddonBadges compact />
            </section>
            <div style={{ marginTop: "1.5rem" }}>
              <PocCtaCard compact />
            </div>
          </>
        )}
      </main>
      <footer className={demoMode ? "footer-wide" : undefined}>
        {demoMode
          ? "ClaimTrace 라이브 데모 · 추출 원문과 청구항 구조는 저장된 텍스트 그대로 표시되며 법률 자문을 제공하지 않습니다."
          : "MVP portfolio project. Extracted text and claim structure are shown as stored, without interpretation. ClaimTrace does not provide legal advice and does not determine infringement, validity, or patentability."}
      </footer>
    </>
  );
}

function parseHighlight(query: {
  page?: string;
  start?: string;
  end?: string;
}): PageHighlight | null {
  const page = Number(query.page);
  const start = Number(query.start);
  const end = Number(query.end);

  const valid =
    Number.isInteger(page) &&
    page >= 1 &&
    Number.isInteger(start) &&
    start >= 0 &&
    Number.isInteger(end) &&
    end > start;

  return valid ? { page_number: page, start_char: start, end_char: end } : null;
}

function Fact({ label, value }: { label: string; value: string }) {
  return (
    <div className="fact">
      <dt>{label}</dt>
      <dd>{value}</dd>
    </div>
  );
}
