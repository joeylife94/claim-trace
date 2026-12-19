import Link from "next/link";
import { PocCtaCard } from "@/components/PocCtaCard";
import { RetryDocumentForm } from "@/components/RetryDocumentForm";
import { UploadForm } from "@/components/UploadForm";
import { IS_DEMO_MODE, loadDemoPresets } from "@/lib/demo";
import {
  formatBytes,
  formatDocumentOptionLabel,
  formatTimestamp,
  listDocuments,
  type DocumentRecord,
} from "@/lib/documents";

export const dynamic = "force-dynamic";

const UPLOAD_MAX_BYTES = Number(process.env.NEXT_PUBLIC_UPLOAD_MAX_BYTES ?? 20 * 1024 * 1024);

export default async function DocumentsPage() {
  const [rawDocuments, presets] = await Promise.all([
    listDocuments(100).catch(() => null),
    loadDemoPresets(),
  ]);
  const demoMode = IS_DEMO_MODE || Boolean(presets?.demo_mode);
  const demoDocIds = new Set(
    (presets?.documents ?? []).map((item) => item.document_id).filter(Boolean) as string[],
  );
  const documents =
    rawDocuments && demoMode && demoDocIds.size > 0
      ? {
          ...rawDocuments,
          items: rawDocuments.items.filter((item) => demoDocIds.has(item.id)),
          total: rawDocuments.items.filter((item) => demoDocIds.has(item.id)).length,
        }
      : rawDocuments;

  return (
    <>
      <main className={demoMode ? "main-wide" : undefined}>
        <p className="eyebrow">
          <Link href="/">ClaimTrace</Link> · {demoMode ? "사전 탑재 문서" : "Documents"}
        </p>
        <h1>{demoMode ? "사전 탑재 문서 라이브러리" : "Documents"}</h1>
        <p className="tagline">
          {demoMode
            ? "라이브 데모에 사전 탑재되어 구조 파싱과 검색 색인이 완료된 한국어 특허 샘플입니다. 문서를 클릭해 페이지별 원문과 청구항 구조를 확인할 수 있습니다."
            : "Upload a text-based patent PDF. Text is extracted page by page and kept with its page coordinates, so later analysis can cite it."}
        </p>

        {demoMode ? (
          <PocCtaCard
            compact
            title="공개 데모에서는 임의 PDF 업로드가 잠겨 있습니다"
            description="보안 및 서버 안정성 보호를 위해 공개 데모는 읽기 전용으로 운영됩니다. 귀사의 실제 특허·계약서·사내 규정 문서를 사내 서버에서 직접 테스트하는 비공개 온프레미스 PoC를 신청해 주세요."
          />
        ) : (
          <UploadForm maxBytes={UPLOAD_MAX_BYTES} />
        )}

        <section className="panel" aria-labelledby="documents-heading">
          <div className="panel-header">
            <h2 id="documents-heading">{demoMode ? "탑재된 문서 목록" : "Ingested documents"}</h2>
            {documents && (
              <span className="status-value">
                {demoMode ? `총 ${documents.total}건` : `${documents.total} total`}
              </span>
            )}
          </div>

          {documents === null ? (
            <p className="meta">API에 연결할 수 없어 문서 목록을 불러오지 못했습니다.</p>
          ) : documents.items.length === 0 ? (
            <p className="meta">
              {demoMode
                ? "탑재된 데모 문서가 없습니다. make seed-demo를 실행해 주세요."
                : "No documents yet. Upload a PDF to get started."}
            </p>
          ) : (
            <div className="table-scroll">
              <table>
                <thead>
                  <tr>
                    <th scope="col">{demoMode ? "문서명" : "File"}</th>
                    <th scope="col">{demoMode ? "상태" : "Status"}</th>
                    <th scope="col">{demoMode ? "페이지" : "Pages"}</th>
                    <th scope="col">{demoMode ? "문자 수" : "Characters"}</th>
                    <th scope="col">{demoMode ? "크기" : "Size"}</th>
                    <th scope="col">{demoMode ? "등록 시각" : "Uploaded"}</th>
                  </tr>
                </thead>
                <tbody>
                  {documents.items.map((document) => (
                    <DocumentRow
                      key={document.id}
                      document={document}
                      allDocuments={documents.items}
                      demoMode={demoMode}
                    />
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </main>
      <footer className={demoMode ? "footer-wide" : undefined}>
        {demoMode
          ? "ClaimTrace 라이브 데모 · 사전 탑재된 문서는 텍스트 근거 추적 시연용 샘플이며 법률 자문을 제공하지 않습니다."
          : "MVP portfolio project. ClaimTrace does not provide legal advice and does not determine patent infringement, validity, or patentability."}
      </footer>
    </>
  );
}

function DocumentRow({
  document,
  allDocuments,
  demoMode,
}: {
  document: DocumentRecord;
  allDocuments: readonly DocumentRecord[];
  demoMode: boolean;
}) {
  const failed = document.status === "failed";
  return (
    <tr>
      <td>
        <Link href={`/documents/${document.id}`}>
          {formatDocumentOptionLabel(document, allDocuments)}
        </Link>
        {failed && document.error_message && (
          <span className="row-note">{document.error_message}</span>
        )}
        {failed && !demoMode && <RetryDocumentForm documentId={document.id} />}
      </td>
      <td>
        <span className="badge" data-status={document.status}>
          {document.status}
        </span>
      </td>
      <td className="numeric">{document.page_count ?? "—"}</td>
      <td className="numeric">
        {document.extracted_character_count?.toLocaleString() ?? "—"}
      </td>
      <td className="numeric">{formatBytes(document.size_bytes)}</td>
      <td>{formatTimestamp(document.created_at)}</td>
    </tr>
  );
}
